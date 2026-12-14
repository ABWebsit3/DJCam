"""Préparation contrôlée des outils, puis construction portable sous Windows."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".tools"
STAGE = ROOT / "build" / "vendor"
PORTABLE = ROOT / "dist" / "DJCam"
SCRCPY = "https://github.com/Genymobile/scrcpy/releases/download/v5.1/scrcpy-win64-v5.1.zip"
SCRCPY_HASH = "c605b06a5875f54dcceecc499dcee0eca0e3102ecfacf738660c12dbcbdc78d4"
GOOGLE = "https://dl.google.com/android/repository/platform-tools_r37.0.4-win.zip"
GOOGLE_HASH = "03970b47fa3fa4115287c1ed1a47226bbee4d7af467abf42b31ddcdbac02722a"
ADB = {"adb.exe", "AdbWinApi.dll", "AdbWinUsbApi.dll"}
TOOLS = {
    "scrcpy.exe",
    "scrcpy-server",
    "scrcpy.png",
    "disconnected.png",
    "LICENSE.txt",
    "SDL3.dll",
    "libusb-1.0.dll",
    "avcodec-63.dll",
    "avformat-63.dll",
    "avutil-61.dll",
    "swresample-7.dll",
} | ADB


def download(filename, url, expected):
    CACHE.mkdir(exist_ok=True)
    file = CACHE / filename
    if not file.exists():
        with urlopen(url, timeout=90) as response:
            data = response.read()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Empreinte invalide pour {url}")
        file.write_bytes(data)
    if sha256(file.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Archive locale invalide — {file}")
    print(f"SHA-256 vérifié · {url}")
    return file


def prepare():
    scrcpy = download("win.zip", SCRCPY, SCRCPY_HASH)
    adb = download("google.zip", GOOGLE, GOOGLE_HASH)
    with ZipFile(scrcpy) as client, ZipFile(adb) as google:
        files = {f: client.read("scrcpy-win64-v5.1/" + f) for f in TOOLS}
        for name in ADB:
            if files[name] != google.read("platform-tools/" + name):
                raise ValueError(f"Composant ADB différent de la distribution Google — {name}")
        notice = google.read("platform-tools/NOTICE.txt")
    tools = STAGE / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (tools / name).write_bytes(data)
    licenses = STAGE / "licenses"
    shutil.copytree(ROOT / "licenses", licenses, dirs_exist_ok=True)
    (licenses / "adb-NOTICE.txt").write_bytes(notice)
    (licenses / "scrcpy.txt").write_bytes(files["LICENSE.txt"])


def collect_licenses():
    folder = PORTABLE / "licenses"
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if not python_license.is_file():
        python_license = Path(os.__file__).parent / "LICENSE.txt"
    shutil.copyfile(python_license, folder / "Python.txt")
    for name in ("PyInstaller", "PySide6-Essentials", "shiboken6"):
        package = distribution(name)
        for file in package.files:
            if ".dist-info/licenses/" in str(file):
                shutil.copyfile(file.locate(), folder / f"{name}-{file.name}")
    if not (folder / "PyInstaller-COPYING.txt").is_file():
        raise FileNotFoundError("Licence PyInstaller manquante")


def build():
    if sys.platform != "win32" or sys.maxsize < 2**32:
        raise RuntimeError("La compilation exige Python Windows x64.")
    import PySide6
    from PySide6.QtWidgets import QApplication

    sys.path.insert(0, str(ROOT))
    from djcam.visuals import icon

    app = QApplication([])
    logo = ROOT / "build" / "djcam.ico"
    if not icon("logo", "#8B5CF6", 256).pixmap(256, 256).save(str(logo)):
        raise RuntimeError("Création de l’icône impossible")
    app.quit()
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onedir",
            "--windowed",
            "--noupx",
            "--name",
            "DJCam",
            "--icon",
            str(logo),
            "main.py",
        ],
        cwd=ROOT,
        check=True,
    )
    internal = PORTABLE / "_internal"
    # Inclure le runtime local du même paquet que Qt, même sur un runner déjà équipé.
    for pattern in ("msvcp140*.dll", "vcruntime140*.dll", "concrt140.dll"):
        for dll in Path(PySide6.__file__).parent.glob(pattern):
            if not (internal / dll.name).exists():
                shutil.copyfile(dll, internal / dll.name)
    for name in TOOLS:
        target = PORTABLE / "tools" / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(STAGE / "tools" / name, target)
    shutil.copytree(STAGE / "licenses", PORTABLE / "licenses")
    collect_licenses()
    shutil.copytree(ROOT / "docs", PORTABLE / "docs")
    shutil.copyfile(ROOT / "README.md", PORTABLE / "README.md")
    for name in (
        "msvcp140.dll",
        "vcruntime140.dll",
        "vcruntime140_1.dll",
        "qwindows.dll",
        "Qt6Core.dll",
    ):
        if not any(internal.rglob(name)):
            raise FileNotFoundError(name)
    archive = Path(
        shutil.make_archive(str(ROOT / "DJCam-Windows-x64"), "zip", str(PORTABLE.parent), PORTABLE.name)
    )
    with tempfile.TemporaryDirectory(prefix="DJ Cam ") as tmp:
        with ZipFile(archive) as package:
            package.extractall(tmp)
        folder = Path(tmp) / "DJCam"
        env = dict(os.environ)
        env.pop("DJCAM_TOOLS", None)
        env.pop("PYTHONPATH", None)
        # os.environ ignore la casse sous Windows, contrairement à sa copie dict.
        env["PATH"] = str(Path(os.environ["SYSTEMROOT"]) / "System32")
        for exe, arg in (
            ("tools/adb.exe", "version"),
            ("tools/scrcpy.exe", "--version"),
            ("DJCam.exe", "--self-test"),
        ):
            subprocess.run([str(folder / exe), arg], cwd=tmp, env=env, check=True, timeout=30)
    print(f"{archive.name} · SHA-256 {sha256(archive.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("prepare", "build"))
    args = parser.parse_args()
    try:
        if args.step == "prepare":
            prepare()
        else:
            build()
    except Exception as exc:
        if os.environ.get("GITHUB_ACTIONS"):
            line = traceback.extract_tb(exc.__traceback__)[-1].lineno
            message = str(exc).replace("%", "%25").replace("\n", " ").replace("\r", " ")
            print(f"::error title=Paquet Windows ({args.step})::{type(exc).__name__} ligne {line} — {message}")
        raise
