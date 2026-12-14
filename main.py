"""Point d'entrée de DJ Cam et vérification autonome du paquet."""

import logging
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, QStandardPaths, QTimer, QTranslator
from PySide6.QtWidgets import QApplication, QMessageBox

from djcam import __version__
from djcam.controller import Controller
from djcam.process import Tools
from djcam.window import Window


def configure(directory):
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        directory / "djcam.log", maxBytes=2_000_000, backupCount=4, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log = logging.getLogger("djcam")
    log.setLevel(logging.INFO)
    log.addHandler(handler)
    log.info("DJ Cam %s", __version__)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DJ Cam")
    app.setStyle("Fusion")
    QLocale.setDefault(QLocale("fr_FR"))
    translator = QTranslator(app)
    if translator.load("qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
    smoke = "--self-test" in sys.argv
    tools = Tools.locate()
    if smoke and tools.missing():
        return 2
    user_data = Path(
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    )
    portable_windows = sys.platform == "win32" and getattr(sys, "frozen", False)
    base = Path(sys.executable).parent if portable_windows else user_data
    if smoke:
        temp = tempfile.TemporaryDirectory()
        base = Path(temp.name)
    try:
        try:
            configure(base / "journaux")
            directory = base / "journaux"
        except OSError:
            directory = user_data / "journaux"
            configure(directory)
        controller = Controller(tools, directory)
    except OSError as exc:
        if not smoke:
            QMessageBox.critical(None, "DJ Cam", f"Impossible de créer les journaux locaux.\n{exc}")
        return 3
    window = Window(controller, directory)

    def report(kind, error, trace):
        logging.getLogger("djcam").error("Erreur inattendue", exc_info=(kind, error, trace))
        if smoke:
            app.exit(4)
        else:
            window._append("Erreur inattendue · consultez le journal local")

    sys.excepthook = report
    window.show()
    if smoke:
        QTimer.singleShot(200, window.close)
        QTimer.singleShot(6000, lambda: app.exit(5))
    else:
        QTimer.singleShot(0, controller.run)
    result = app.exec()
    logging.shutdown()
    if smoke:
        temp.cleanup()
    return result


if __name__ == "__main__":
    sys.exit(main())
