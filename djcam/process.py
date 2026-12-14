"""Exécution asynchrone, sorties bornées et arrêt progressif des outils."""

import os
import platform
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal
from PySide6.QtGui import QImage


@dataclass(frozen=True)
class Tools:
    adb: str
    scrcpy: str

    @classmethod
    def locate(cls):
        if getattr(sys, "frozen", False):
            folder = Path(sys.executable).parent / "tools"
            if sys.platform == "darwin":
                folder = Path(sys.executable).parent.parent / "Helpers"
        else:
            local = Path(__file__).resolve().parents[1] / ".tools"
            arch = "aarch64" if platform.machine() == "arm64" else platform.machine()
            folder = Path(
                os.environ.get("DJCAM_TOOLS", local / f"scrcpy-macos-{arch}-v5.1")
            )
            if not folder.is_dir() and "DJCAM_TOOLS" not in os.environ:
                return cls(shutil.which("adb") or "", shutil.which("scrcpy") or "")
        suffix = ".exe" if os.name == "nt" else ""
        return cls(*(str(folder / (name + suffix)) for name in ("adb", "scrcpy")))

    def missing(self):
        return [
            name
            for name, path in (("ADB", self.adb), ("scrcpy", self.scrcpy))
            if not Path(path).is_file()
        ]

    def environment(self, directory: Path):
        env = QProcessEnvironment.systemEnvironment()
        for key in (
            "ANDROID_SERIAL",
            "ADB_SERVER_SOCKET",
            "ANDROID_ADB_SERVER_ADDRESS",
            "ANDROID_ADB_SERVER_PORT",
            "SCRCPY_SERVER_PATH",
        ):
            env.remove(key)
        env.insert("ADB", self.adb)
        if sys.platform == "darwin":
            # La libc d'Apple accepte le mode ligne sur stdout redirigé.
            env.insert("STDBUF1", "L")
        env.insert("ADB_MDNS_AUTO_CONNECT", "0")
        # En cas de coupure, scrcpy 5.1 affiche cette image pendant deux secondes.
        icons = directory / "icons"
        icons.mkdir(exist_ok=True)
        blank = QImage(16, 16, QImage.Format.Format_RGB32)
        blank.fill(0xFF000000)
        if not blank.save(str(icons / "disconnected.png")):
            raise OSError("Impossible de préparer le fond noir.")
        if sys.platform == "darwin" and getattr(sys, "frozen", False):
            resources = Path(sys.executable).parent.parent / "Resources"
            env.insert("SCRCPY_SERVER_PATH", str(resources / "scrcpy-server"))
            source = resources / "scrcpy.png"
        else:
            source = Path(self.scrcpy).with_name("scrcpy.png") if self.scrcpy else None
        if source and source.is_file():
            shutil.copyfile(source, icons / "scrcpy.png")
        env.insert("SCRCPY_ICON_DIR", str(icons))
        return env


class Process(QObject):
    done = Signal(int, str)
    line = Signal(str)

    def __init__(self, parent, env, video=False):
        super().__init__(parent)
        self.child = QProcess(self)
        self.child.setProcessEnvironment(env)
        self.child.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.child.readyReadStandardOutput.connect(self._read)
        self.child.finished.connect(self._finished)
        self.child.errorOccurred.connect(self._error)
        self.deadline = QTimer(self, singleShot=True)
        self.deadline.timeout.connect(self._expire)
        self.force = QTimer(self, singleShot=True)
        self.force.timeout.connect(self.child.kill)
        self.video = video
        self.busy = False
        self.stopping = False

    def start(self, program, args, timeout=8000):
        if self.busy:
            raise RuntimeError("Commande déjà en cours")
        self.busy = True
        self.stopping = False
        self.output = bytearray()
        self.pending = bytearray()
        self.problem = ""
        if timeout:
            self.deadline.start(timeout)
        self.child.start(program, args)

    def _read(self):
        self._consume(bytes(self.child.readAllStandardOutput()))

    def _consume(self, chunk):
        self.output.extend(chunk)
        if len(self.output) > 262144:
            del self.output[:-131072]
        if self.video:
            self.pending.extend(chunk)
            lines = self.pending.split(b"\n")
            self.pending = lines.pop()[-8192:]
            for line in lines:
                self.line.emit(line.decode("utf-8", "replace").strip())

    def _error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.problem = self.child.errorString()
            self._finished(-1)

    def _expire(self):
        self.problem = "Délai dépassé"
        self.stop()

    def stop(self):
        if self.busy and not self.stopping:
            self.stopping = True
            self.deadline.stop()
            self.force.start(1800)
            self.child.terminate()

    def _finished(self, code, status=None):
        if not self.busy:
            return
        self.deadline.stop()
        self.force.stop()
        self._read()
        self.busy = False
        if status == QProcess.ExitStatus.CrashExit or self.problem:
            code = -1
        self.done.emit(code, self.problem or self.output.decode("utf-8", "replace"))
