"""Supervision pilotée par événements Qt, sans attente bloquante."""

import logging
from pathlib import Path
from time import monotonic

from PySide6.QtCore import QObject, QTimer, Signal

from .model import FPS_LINE, Battery, Device, Settings, battery, cameras, devices
from .process import Process, Tools

log = logging.getLogger("djcam")


class Controller(QObject):
    changed = Signal()
    event = Signal(str)
    frame_rate = Signal(int)
    catalog = Signal(list)
    closed = Signal()

    def __init__(self, tools: Tools, directory: Path, clock=monotonic):
        super().__init__()
        self.tools = tools
        self.clock = clock
        env = tools.environment(directory)
        self.probe = Process(self, env)
        self.info = Process(self, env)
        self.scan = Process(self, env)
        self.video = Process(self, env, video=True)
        self.jobs = (self.probe, self.info, self.scan, self.video)
        self.probe.done.connect(self._detected)
        self.info.done.connect(self._battery)
        self.scan.done.connect(self._catalog)
        self.video.line.connect(self._line)
        self.video.done.connect(self._ended)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.closing = False
        self.device: Device | None = None
        self.status = "Recherche du téléphone…"
        self.health = Battery()
        self.target = ""
        self.settings: Settings | None = None
        self.started = None
        self.duration = self.reconnects = self.failures = 0
        self.fps = None
        self.last_frame = None
        self.next_check = self.next_battery = self.retry = 0
        self.reason = ""
        self.checking = None
        self.generation = 0
        self.scanned = False
        self.last_summary = 0

    def run(self):
        missing = self.tools.missing()
        if missing:
            self._status("Outil introuvable — " + ", ".join(missing))
            self.changed.emit()
            return
        self.timer.start()
        self.tick()

    def _note(self, message):
        log.info(message)
        self.event.emit(message)

    def _status(self, message):
        if self.status != message:
            self.status = message
            self._note(message)

    @property
    def ready(self):
        return bool(self.device and self.scanned and not self.scan.busy and not self.video.busy)

    @property
    def streaming(self):
        return self.last_frame is not None and self.video.busy and not self.video.stopping

    def refresh(self):
        self.next_check = self.next_battery = 0
        if not self.settings and not self.video.busy:
            self.scanned = False
        self.tick()

    def tick(self):
        if self.closing:
            if not any(p.busy for p in self.jobs):
                self.timer.stop()
                self.closed.emit()
            return
        now = self.clock()
        if not self.probe.busy and now >= self.next_check:
            self.checking = None
            self.next_check = now + 3
            self.probe.start(self.tools.adb, ["devices", "-l"])
        if self.device:
            if not self.info.busy and now >= self.next_battery:
                self.info_generation = self.generation
                self.next_battery = now + 15
                self.info.start(
                    self.tools.adb, ["-s", self.device.serial, "shell", "dumpsys", "battery"]
                )
            if not (self.settings or self.scanned or self.scan.busy or self.video.busy):
                self.scan_generation = self.generation
                self.scan.start(
                    self.tools.scrcpy, [f"--serial={self.device.serial}", "--list-camera-sizes"], 20000
                )
        if self.settings:
            if self.started is not None:
                self.duration = int(now - self.started)
            if self.video.busy:
                if self.last_frame is None and now - self.launch_time >= 25:
                    self._interrupt("Aucune image confirmée au démarrage")
                elif self.last_frame is not None and now - self.last_frame >= 10:
                    self._interrupt("Flux interrompu depuis 10 s")
            elif self.device and self.device.serial == self.target and now >= self.retry:
                self._launch(now)
        self.changed.emit()

    def _detected(self, code, output):
        if self.closing:
            return
        if code:
            if self.status != "ADB indisponible · nouvel essai automatique":
                log.warning("ADB (%s) %s", code, output.strip()[-600:])
            self._offline("ADB indisponible · nouvel essai automatique")
            return
        if self.checking is not None:
            # Sous Windows la colonne usb: peut manquer dans devices -l.
            # ADB -d confirme le transport avant toute commande sur le numéro de série.
            if self.checking.serial not in output.splitlines():
                self._offline("Impossible de confirmer la liaison USB")
                return
            if self.device != self.checking:
                self._reset_device()
                self.device = self.checking
                self._status("USB connecté")
                self.changed.emit()
            return
        found = devices(output)
        if len(found) > 1:
            self._offline("Branchez un seul téléphone USB")
        elif not found:
            self._offline("En attente du téléphone USB")
        elif self.settings and found[0].serial != self.target:
            self._offline("Reconnectez le téléphone de la session")
        elif found[0].state != "device":
            self._offline(
                "Autorisez le débogage USB sur le téléphone"
                if found[0].state in ("unauthorized", "authorizing")
                else "Téléphone hors ligne · vérifiez le câble USB"
            )
        else:
            self.checking = found[0]
            self.probe.start(self.tools.adb, ["-d", "get-serialno"])

    def _reset_device(self):
        self.generation += 1
        self.device = None
        self.health = Battery()
        self.scanned = False
        self.next_battery = 0
        self.info.stop()
        self.scan.stop()
        if not self.settings:
            self.catalog.emit([])

    def _offline(self, message):
        if self.device:
            self._reset_device()
        self._status(message)
        # Une erreur ADB passagère ne doit pas couper une vidéo encore reçue.
        self.changed.emit()

    def _battery(self, code, output):
        if self.closing or self.info_generation != self.generation:
            return
        old = self.health
        self.health = battery(output) if not code else Battery()
        if self.health == Battery():
            if old != self.health or not getattr(self, "unreadable", False):
                self._note("Mesures de batterie indisponibles")
            self.unreadable = True
        else:
            self.unreadable = False
            if self.settings or old != self.health:
                log.info(
                    "Batterie %s %% · %s °C · %s",
                    self.health.level,
                    self.health.temperature,
                    self.health.charge,
                )
        if old.alerts != self.health.alerts:
            self._note(" · ".join(self.health.alerts) or "Fin de l’alerte batterie")
        self.changed.emit()

    def _catalog(self, code, output):
        if self.closing or self.scan_generation != self.generation:
            return
        self.scanned = True
        lenses = [] if code else cameras(output)
        self.catalog.emit(lenses)
        self._note(
            f"Caméras détectées — {len(lenses)}"
            if lenses
            else "Inventaire indisponible · essayez la sélection automatique"
        )
        if not lenses:
            log.warning("Inventaire (%s) %s", code, output.strip()[-600:])
        self.changed.emit()

    def start(self, settings: Settings):
        if self.settings or self.closing or not self.ready:
            return
        self.target = self.device.serial
        self.settings = settings
        self.started = None
        self.duration = self.reconnects = self.failures = self.retry = 0
        self._note(
            f"Session · {settings.size} · {settings.fps} i/s · {settings.mbps} Mbit/s · "
            f"caméra {settings.camera} · {settings.rotation}°"
        )
        self.tick()

    def _launch(self, now):
        self.launch_time = now
        self.reason = ""
        self.last_frame = self.fps = None
        self._note("Ouverture de la caméra…")
        self.video.start(self.tools.scrcpy, self.settings.arguments(self.target), timeout=0)

    def _line(self, line):
        if not self.settings or self.video.stopping:
            return
        if match := FPS_LINE.fullmatch(line):
            now = self.clock()
            self.fps = int(match[1])
            self.frame_rate.emit(self.fps)
            if self.fps > 0:
                if self.last_frame is None:
                    if self.started is None:
                        self.started = now
                        self._note("Premières images reçues")
                    else:
                        self.reconnects += 1
                        self._note(f"Vidéo rétablie · reconnexion {self.reconnects}")
                self.last_frame = now
                if now - self.launch_time >= 30:
                    self.failures = 0
            if now - self.last_summary >= 15 or not self.fps:
                log.info(
                    "Rendu %s i/s · session %s s · reprises %s", self.fps, self.duration, self.reconnects
                )
                self.last_summary = now
        elif "ERROR:" in line or "WARN:" in line or "Texture:" in line:
            log.info("scrcpy | %s", line[:600])
            if "Device disconnected" in line:
                self._interrupt("Téléphone déconnecté")
            elif "ERROR:" in line:
                self.reason = "Échec vidéo · vérifiez caméra et format"

    def _interrupt(self, reason):
        if not self.video.stopping:
            self.reason = reason
            self.video.stop()

    def _ended(self, code, output):
        self.fps = self.last_frame = None
        if self.settings and not self.closing:
            self.failures += 1
            delay = min(30, 2 ** min(5, self.failures))
            self.retry = self.clock() + delay
            self.next_check = 0
            self.reason = self.reason or (
                "Fenêtre vidéo fermée" if code == 0 else "Processus vidéo interrompu"
            )
            self._note(f"{self.reason} · nouvel essai dans {delay} s")
            log.info("Fin scrcpy (%s) %s", code, output.strip()[-450:])
        self.changed.emit()

    def stop(self):
        if self.settings:
            self._note(f"Session arrêtée · {self.duration} s · {self.reconnects} reconnexion(s)")
        self.settings = None
        self.video.stop()
        self.fps = self.last_frame = None
        self.changed.emit()

    def shutdown(self):
        self.closing = True
        self.stop()
        for job in self.jobs:
            job.stop()
        self.timer.start(100)
