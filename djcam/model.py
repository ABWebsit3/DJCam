"""Réglages immuables d'une session et protocole texte de scrcpy 5.1."""

import re
from dataclasses import dataclass, field

TITLE = "DJ Cam - Video OBS"
SIZES = {"1280x720": "720p", "1920x1080": "1080p", "3840x2160": "4K"}
PRESETS = {
    "Endurance": ("1280x720", 30, 4),
    "Live DJ": ("1920x1080", 30, 8),
    "Performance": ("1920x1080", 60, 16),
    "Ultra HD": ("3840x2160", 30, 24),
}
FACING = {"back": "Arrière", "front": "Avant", "external": "Externe"}
FPS_LINE = re.compile(r"^(?:INFO:\s*)?(\d+) fps(?: \(\+\d+ frames skipped\))?$")


@dataclass(frozen=True)
class Settings:
    size: str = "1920x1080"
    fps: int = 30
    mbps: int = 8
    rotation: int = 0
    camera: str = "back"
    zoom: float | None = None

    def arguments(self, serial: str) -> list[str]:
        if not is_usb_candidate(serial):
            raise ValueError("Un téléphone USB est requis.")
        if self.size not in SIZES or self.fps not in (30, 60) or self.rotation not in (0, 90, 180, 270):
            raise ValueError("Format vidéo invalide.")
        if not 1 <= self.mbps <= 100:
            raise ValueError("Débit vidéo invalide.")
        selector = "camera-facing" if self.camera in FACING else "camera-id"
        args = [
            f"--serial={serial}",
            "--video-source=camera",
            f"--{selector}={self.camera}",
            f"--camera-size={self.size}",
            f"--camera-fps={self.fps}",
            "--video-codec=h264",
            f"--video-bit-rate={self.mbps}M",
            "--video-buffer=0",
            "--no-audio",
            "--no-control",
            "--no-downsize-on-error",
            f"--orientation={self.rotation}",
            "--window-borderless",
            f"--window-title={TITLE}",
            "--print-fps",
        ]
        if self.zoom is not None:
            args.append(f"--camera-zoom={self.zoom:g}")
        return args


def is_usb_candidate(serial: str) -> bool:
    # Même exclusion des émulateurs et transports réseau que scrcpy.
    return bool(
        serial
        and ":" not in serial
        and not serial.startswith(("emulator-", "????"))
        and "adb-tls-connect" not in serial
        and not re.search(r"\s", serial)
    )


@dataclass(frozen=True)
class Device:
    serial: str
    model: str
    state: str


def devices(output: str) -> list[Device]:
    result = []
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[1] not in (
            "device",
            "unauthorized",
            "offline",
            "authorizing",
            "recovery",
            "sideload",
        ):
            continue
        if is_usb_candidate(fields[0]):
            model = next(
                (f[6:].replace("_", " ") for f in fields[2:] if f.startswith("model:")),
                "Téléphone Android",
            )
            result.append(Device(fields[0], model, fields[1]))
    return result


@dataclass
class Camera:
    id: str
    facing: str
    fps: set[int] = field(default_factory=set)
    sizes: list[str] = field(default_factory=list)
    zoom: tuple[float, float] | None = None


def cameras(output: str) -> list[Camera]:
    result = []
    normal = False
    for line in output.splitlines():
        header = re.search(r"--camera-id=(\S+)\s+\((\w+),", line)
        if header:
            camera = Camera(*header.groups())
            rates = re.search(r"fps=\{([\d, ]+)\}", line)
            if rates:
                camera.fps = set(map(int, rates[1].split(",")))
            zoom = re.search(r"zoom-range=\[([\d.,]+), ([\d.,]+)\]", line)
            if zoom:
                try:
                    low, high = (float(n.replace(",", ".")) for n in zoom.groups())
                    if 0 < low < high:
                        camera.zoom = low, high
                except ValueError:
                    pass
            result.append(camera)
            normal = True
        elif "--camera-high-speed" in line:
            normal = False
        elif normal and (size := re.search(r"- (\d+x\d+)\s*$", line)):
            result[-1].sizes.append(size[1])
    return result


@dataclass(frozen=True)
class Battery:
    level: int | None = None
    temperature: float | None = None
    charge: str = "Indisponible"

    @property
    def alerts(self) -> list[str]:
        alerts = []
        if self.level is not None and self.level <= 20:
            alerts.append("Batterie faible")
        if self.temperature is not None and self.temperature >= 42:
            alerts.append("Température élevée")
        return alerts


def battery(output: str) -> Battery:
    data = {k: int(v) for k, v in re.findall(r"^\s*(\w+):\s*(-?\d+)\s*$", output, re.M)}
    scale, level = data.get("scale", 100), data.get("level", -1)
    temp = data.get("temperature")
    return Battery(
        round(100 * level / scale) if 0 <= level <= scale and scale else None,
        temp / 10 if temp is not None else None,
        {2: "En charge", 3: "Décharge", 4: "Sans charge", 5: "Pleine"}.get(
            data.get("status"), "Indisponible"
        ),
    )


def elapsed(seconds: int) -> str:
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"
