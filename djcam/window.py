"""Fenêtre de régie en français."""

from datetime import datetime

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .controller import Controller
from .model import FACING, PRESETS, SIZES, Settings, elapsed
from .visuals import AMBER, GREEN, LILAC, MUTED, RED, STYLE, Choice, History, icon

CENTER = Qt.AlignmentFlag.AlignCenter
AUTO = {"back": "Arrière · automatique", "front": "Avant · automatique"}


def label(text="", style="caption"):
    widget = QLabel(text, objectName=style)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def row(*items):
    layout = QHBoxLayout()
    layout.setSpacing(10)
    for item in items:
        if item is None:
            layout.addStretch()
        elif isinstance(item, QWidget):
            layout.addWidget(item)
        else:
            layout.addLayout(item)
    return layout


def glyph(name, size=20, color=LILAC):
    widget = QLabel()
    widget.setPixmap(icon(name, color, size).pixmap(QSize(size, size)))
    return widget


def panel():
    widget = QFrame(objectName="panel")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(21, 19, 21, 19)
    layout.setSpacing(13)
    return widget, layout


def button(name, text="", color=MUTED):
    widget = QPushButton(icon(name, color), text)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    return widget


def field(title, control):
    control.setAccessibleName(title)
    control.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    layout = QVBoxLayout()
    layout.setSpacing(6)
    layout.addWidget(label(title))
    layout.addWidget(control)
    return layout


class Profile(QPushButton):
    def __init__(self, name):
        super().__init__(objectName="profile")
        self.setCheckable(True)
        self.setAccessibleName(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(204, 72)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        size, fps, mbps = PRESETS[name]
        title = label(name, "metric")
        self.mark = glyph("check", 16)
        self.mark.setVisible(False)
        header = row(title)
        if name == "Ultra HD":
            tag = label("Expérimental")
            tag.setStyleSheet(f"color:{AMBER};font-size:11px;")
            header.addWidget(tag)
        header.addStretch()
        header.addWidget(self.mark)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 9, 12, 9)
        layout.setSpacing(3)
        layout.addLayout(header)
        layout.addWidget(label(f"{SIZES[size]}  ·  {fps} i/s  ·  {mbps} Mbit/s"))
        self.toggled.connect(self.mark.setVisible)


class Window(QMainWindow):
    def __init__(self, controller: Controller, directory):
        super().__init__()
        self.c = controller
        self.directory = directory
        self.lenses = []
        self.done = False
        self.setWindowTitle("DJ Cam · Régie vidéo")
        self.setWindowIcon(icon("logo", size=64))
        self.setStyleSheet(STYLE)
        self.setMinimumSize(820, 540)
        self.resize(990, 765)
        self._journal()
        page = QWidget(objectName="page")
        self.setCentralWidget(page)
        root = QVBoxLayout(page)
        root.setContentsMargins(26, 20, 26, 20)
        root.setSpacing(16)
        self.badge = label("", "badge")
        history = button("log", " Journal")
        history.clicked.connect(self.journal.show)
        root.addLayout(row(glyph("logo", 36), label("DJ CAM", "brand"), None, self.badge, history))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        panels = QWidget(objectName="page")
        content = QHBoxLayout(panels)
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(16)
        content.addWidget(self._setup(), 3)
        content.addWidget(self._monitor(), 2)
        scroll.setWidget(panels)
        root.addWidget(scroll, 1)
        self.action = QPushButton()
        self.action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action.setMinimumWidth(222)
        self.action.clicked.connect(self._toggle)
        self.message = label()
        self.message.setWordWrap(True)
        self.message.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        root.addLayout(row(self.message, self.action))
        self.c.changed.connect(self.render)
        self.c.event.connect(self._append)
        self.c.frame_rate.connect(self.chart.add)
        self.c.catalog.connect(self._catalog)
        self.c.closed.connect(self._closed)
        self._preset("Live DJ")
        self.render()

    def _setup(self):
        widget, layout = panel()
        self.reload = button("refresh")
        self.reload.setAccessibleName("Relancer la détection")
        self.reload.setToolTip("Relancer la détection USB et la liste des caméras")
        self.reload.clicked.connect(self.c.refresh)
        self.phone = label("Téléphone USB", "section")
        layout.addLayout(row(glyph("phone"), self.phone, None, self.reload))
        self.camera = Choice(AUTO)
        self.zoom = QDoubleSpinBox()
        self.zoom.setDecimals(2)
        self.zoom.setSingleStep(0.1)
        self.zoom.setSuffix(" ×")
        self.zoom.setRange(1, 1)
        self.zoom.setEnabled(False)
        self.camera.currentIndexChanged.connect(self._lens)
        source = row(field("Caméra / objectif", self.camera), field("Zoom", self.zoom))
        source.setStretch(0, 2)
        source.setStretch(1, 1)
        layout.addLayout(source)
        layout.addSpacing(2)
        layout.addWidget(QFrame(objectName="divider"))
        self.profile_hint = label()
        layout.addLayout(row(glyph("video"), label("Profil vidéo", "section"), None, self.profile_hint))
        presets = QGridLayout()
        presets.setSpacing(10)
        self.profiles = {}
        for i, name in enumerate(PRESETS):
            item = Profile(name)
            item.clicked.connect(lambda _, n=name: self._preset(n))
            self.profiles[name] = item
            presets.addWidget(item, i // 2, i % 2)
        layout.addLayout(presets)
        layout.addSpacing(2)
        layout.addLayout(
            row(glyph("sliders"), label("Réglages", "section"), None, label("H.264  ·  Sans audio"))
        )
        self.size_box = Choice({k: f"{v}  ·  {k.replace('x', ' × ')}" for k, v in SIZES.items()})
        self.rate = Choice({30: "30 i/s", 60: "60 i/s"})
        self.rotation = Choice({angle: f"{angle}°" for angle in range(0, 360, 90)})
        self.bitrate = QSpinBox()
        self.bitrate.setRange(1, 100)
        self.bitrate.setSuffix(" Mbit/s")
        self.size_box.currentIndexChanged.connect(self._sync_profile)
        self.rate.currentIndexChanged.connect(self._sync_profile)
        self.bitrate.valueChanged.connect(self._sync_profile)
        layout.addLayout(row(field("Résolution", self.size_box), field("Fréquence", self.rate)))
        layout.addLayout(row(field("Débit vidéo", self.bitrate), field("Rotation", self.rotation)))
        self.compat = label()
        self.compat.setWordWrap(True)
        self.compat.setMinimumHeight(32)
        layout.addWidget(self.compat)
        self.inputs = [
            *self.profiles.values(),
            self.camera,
            self.size_box,
            self.rate,
            self.rotation,
            self.bitrate,
        ]
        return widget

    def _monitor(self):
        widget, layout = panel()
        layout.addLayout(row(glyph("activity"), label("Suivi du direct", "section"), None))
        layout.addSpacing(8)
        layout.addWidget(label("DURÉE DE SESSION", "overline"))
        self.duration = label("00:00:00", "time")
        self.duration.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        layout.addWidget(self.duration)
        self.resumes = label("0", "metric")
        layout.addLayout(row(label("Reconnexions"), None, self.resumes))
        layout.addWidget(QFrame(objectName="divider"))
        self.fps = label("— i/s", "metric")
        self.fps.setStyleSheet(f"color:{LILAC};")
        layout.addLayout(row(label("Cadence affichée"), None, self.fps))
        self.chart = History()
        layout.addWidget(self.chart, 1)
        layout.addWidget(QFrame(objectName="divider"))
        layout.addWidget(label("TÉLÉPHONE", "overline"))
        self.level, self.temp, self.charge = [label("—", "metric") for _ in range(3)]
        for name, title, value in (
            ("battery", "Batterie", self.level),
            ("temp", "Température", self.temp),
            ("charge", "État de charge", self.charge),
        ):
            layout.addLayout(row(glyph(name, 18, MUTED), label(title), None, value))
        self.alert = label()
        self.alert.setWordWrap(True)
        self.alert.setMinimumHeight(34)
        layout.addWidget(self.alert)
        return widget

    def _journal(self):
        self.journal = QDialog(self)
        self.journal.setWindowTitle("Journal de session")
        self.journal.resize(610, 420)
        layout = QVBoxLayout(self.journal)
        self.lines = QPlainTextEdit(readOnly=True)
        self.lines.setMaximumBlockCount(400)
        layout.addWidget(self.lines)
        folder = QPushButton("Ouvrir le dossier des journaux")
        folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.directory))))
        layout.addWidget(folder)

    def _append(self, text):
        self.lines.appendPlainText(f"{datetime.now():%H:%M:%S}    {text}")

    def _preset(self, name):
        size, fps, mbps = PRESETS[name]
        self.size_box.setCurrentIndex(self.size_box.findData(size))
        self.rate.setCurrentIndex(self.rate.findData(fps))
        self.bitrate.setValue(mbps)
        self._sync_profile()

    def _catalog(self, lenses):
        old = self.camera.currentData()
        self.lenses = lenses
        self.camera.blockSignals(True)
        self.camera.clear()
        for key, text in AUTO.items():
            self.camera.addItem(text, key)
        for cam in lenses:
            self.camera.addItem(f"{FACING.get(cam.facing, 'Caméra')} · ID {cam.id}", cam.id)
        self.camera.setCurrentIndex(max(0, self.camera.findData(old)))
        self.camera.blockSignals(False)
        self._lens()

    def _selected(self):
        key = self.camera.currentData()
        return next((cam for cam in self.lenses if cam.id == key or cam.facing == key), None)

    def _lens(self):
        cam = self._selected()
        self.zoom.setRange(*(cam.zoom if cam and cam.zoom else (1, 1)))
        self.zoom.setValue(1)
        self.zoom.setEnabled(bool(cam and cam.zoom and not self.c.settings))
        self._sync_profile()

    def _sync_profile(self):
        size, rate = self.size_box.currentData(), self.rate.currentData()
        values = (size, rate, self.bitrate.value())
        for name, profile in self.profiles.items():
            profile.setChecked(values == PRESETS[name])
        self.profile_hint.setText("Personnalisé" if values not in PRESETS.values() else "")
        cam = self._selected()
        if not cam:
            hint = "Les formats disponibles dépendent de la caméra."
            warning = bool(self.lenses)
            if warning:
                hint = "Cette caméra n’est pas déclarée par Android."
        else:
            warning = bool((cam.sizes and size not in cam.sizes) or (cam.fps and rate not in cam.fps))
            hint = (
                "Format non déclaré par Android · essai possible."
                if warning
                else (
                    "Résolution et cadence déclarées · à tester ensemble."
                    if cam.sizes and cam.fps
                    else "Informations de compatibilité incomplètes."
                )
            )
        self.compat.setStyleSheet(f"color:{AMBER if warning else MUTED};")
        self.compat.setText(hint)

    def _toggle(self):
        if self.c.settings:
            self.c.stop()
        elif self.c.ready:
            self.chart.samples.clear()
            self.chart.update()
            self.c.start(
                Settings(
                    self.size_box.currentData(),
                    self.rate.currentData(),
                    self.bitrate.value(),
                    self.rotation.currentData(),
                    self.camera.currentData(),
                    self.zoom.value() if self.zoom.isEnabled() else None,
                )
            )

    def render(self):
        c = self.c
        active = c.settings is not None
        self.phone.setText(c.device.model if c.device else "Téléphone USB")
        if c.streaming and c.fps:
            title, color = "En direct", GREEN
        elif active:
            title, color = ("Reconnexion" if c.started is not None else "Démarrage"), AMBER
        elif c.video.busy:
            title, color = "Arrêt en cours", AMBER
        elif c.device:
            title, color = "USB connecté", GREEN
        else:
            title, color = "Hors ligne", MUTED
        self.badge.setText(f"●  {title}")
        self.badge.setStyleSheet(f"color:{color};")
        if not active and c.video.busy:
            message = "Fermeture de la fenêtre vidéo…"
        elif not c.device:
            message = c.status
            if "En attente" in message:
                message = "Branchez le téléphone en USB et autorisez le débogage."
        elif active:
            if c.video.stopping:
                message = c.reason or "Fermeture du flux…"
            elif c.streaming and c.fps:
                message = "Dans OBS, capturez la fenêtre « DJ Cam - Video OBS »."
            elif c.retry > c.clock():
                message = f"{c.reason} · reprise dans {int(c.retry - c.clock()) + 1} s"
            else:
                message = "En attente des images de la caméra…"
        elif not c.scanned:
            message = "Lecture des caractéristiques des caméras…"
        else:
            message = "Prêt à ouvrir la fenêtre vidéo pour OBS."
        self.message.setText(message)
        locked = active or c.video.busy
        for item in self.inputs:
            item.setEnabled(not locked)
        cam = self._selected()
        self.zoom.setEnabled(bool(cam and cam.zoom and not locked))
        self.reload.setEnabled(not locked and not c.scan.busy and not c.tools.missing())
        action = "stop" if active else "start"
        if self.action.objectName() != action:
            self.action.setObjectName(action)
            self.action.setText(" Arrêter la vidéo" if active else " Démarrer la vidéo")
            self.action.setIcon(icon("stop" if active else "play", "#ff9797" if active else "#ffffff"))
            self.action.style().unpolish(self.action)
            self.action.style().polish(self.action)
        self.action.setEnabled((active or c.ready) and not c.closing)
        self.duration.setText(elapsed(c.duration))
        self.resumes.setText(str(c.reconnects))
        self.fps.setText(f"{c.fps if c.fps is not None else '—'} i/s")
        if c.fps is None and self.chart.samples and self.chart.samples[-1] is not None:
            self.chart.add(None)
        b = c.health
        self.level.setText("—" if b.level is None else f"{b.level} %")
        self.temp.setText("—" if b.temperature is None else f"{b.temperature:.1f} °C".replace(".", ","))
        self.charge.setText("—" if b.charge == "Indisponible" else b.charge)
        self.alert.setText(" · ".join(b.alerts) or "Alertes à 20 % et à 42 °C")
        critical = (b.level is not None and b.level <= 10) or (
            b.temperature is not None and b.temperature >= 45
        )
        self.alert.setStyleSheet(f"color:{RED if critical else AMBER if b.alerts else MUTED};")

    def closeEvent(self, event):
        if self.done:
            event.accept()
        else:
            event.ignore()
            self.journal.close()
            self.setEnabled(False)
            self.c.shutdown()

    def _closed(self):
        self.done = True
        self.close()
