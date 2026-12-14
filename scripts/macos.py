"""Construction d’une application macOS Universal 2, Intel et Apple Silicon."""

import argparse
import os
import plistlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from package_common import ROOT, collect_licenses, download

STAGE = ROOT / "build" / "mac"
TOOLS = STAGE / "tools"
PACKAGE = ROOT / "dist" / "DJ Cam.app"
ZIP = ROOT / "DJCam-macOS-Universal.zip"
SCRCPY = "https://github.com/Genymobile/scrcpy/releases/download/v5.1/"
CLIENTS = {
    "x86_64": ("mac.tar.gz", "54a6b3184c72d6fb1a0dda7cb1f38cc6c83ea76f1d8d5ff221fe1a6870a2af93"),
    "aarch64": ("mac-arm.tar.gz", "7b7a3323ab4936bcfee60b4312c58406a8367339f528f5d3a0b871798a8eaa26"),
}
GOOGLE = "https://dl.google.com/android/repository/platform-tools_r37.0.4-darwin.zip"
GOOGLE_HASH = "afc79bd65189cd57bbd55ee86cecbf5ceac7df986eb44c089fe20b2797112045"


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def universal(path):
    run("lipo", path, "-verify_arch", "arm64", "x86_64")


def prepare():
    TOOLS.mkdir(exist_ok=True, parents=True)
    with ZipFile(download("google-mac.zip", GOOGLE, GOOGLE_HASH)) as platform_tools:
        adb = platform_tools.read("platform-tools/adb")
        (STAGE / "adb-NOTICE.txt").write_bytes(platform_tools.read("platform-tools/NOTICE.txt"))
    server = None
    for arch, (filename, expected) in CLIENTS.items():
        name = f"scrcpy-macos-{arch}-v5.1"
        with tarfile.open(download(filename, SCRCPY + name + ".tar.gz", expected)) as client:
            for file in ("scrcpy", "scrcpy-server", "adb", "scrcpy.png", "LICENSE"):
                data = client.extractfile(name + "/" + file).read()
                if file == "adb" and data != adb:
                    raise ValueError(f"ADB différent de la distribution Google ({arch})")
                if file == "scrcpy-server":
                    if server and data != server:
                        raise ValueError("Versions différentes du serveur Android")
                    server = data
                target = STAGE / arch if file == "scrcpy" else TOOLS / file
                target.write_bytes(data)
    run("lipo", "-create", STAGE / "x86_64", STAGE / "aarch64", "-output", TOOLS / "scrcpy")
    for filename in ("scrcpy", "adb"):
        binary = TOOLS / filename
        binary.chmod(0o755)
        universal(binary)
    run("codesign", "--force", "--sign", "-", TOOLS / "scrcpy")


def create_icon():
    from PySide6.QtWidgets import QApplication

    sys.path.insert(0, str(ROOT))
    from djcam.visuals import icon

    app = QApplication([])
    folder = STAGE / "DJCam.iconset"
    folder.mkdir(exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        for factor, suffix in ((1, ""), (2, "@2x")):
            path = folder / f"icon_{size}x{size}{suffix}.png"
            pixels = size * factor
            if not icon("logo", "#8B5CF6", pixels).pixmap(pixels, pixels).save(str(path)):
                raise RuntimeError(f"Échec de création de {path}")
    app.quit()
    run("iconutil", "-c", "icns", folder)


def validate(app):
    contents = app / "Contents"
    run("codesign", "--verify", "--deep", "--strict", app)
    binaries = [
        (contents / "Helpers" / "adb", "version"),
        (contents / "Helpers" / "scrcpy", "--version"),
        (contents / "MacOS" / "DJ Cam", "--self-test"),
    ]
    env = dict(os.environ, PATH="/usr/bin:/bin:/usr/sbin:/sbin", QT_QPA_PLATFORM="offscreen")
    for key in ("DJCAM_TOOLS", "PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    for exe, arg in binaries:
        universal(exe)
        run(exe, arg, env=env, timeout=60)
    if not (contents / "Resources" / "scrcpy-server").is_file():
        raise FileNotFoundError("Serveur Android absent")
    run("codesign", "--verify", "--deep", "--strict", app)


def build():
    universal(Path(sys.executable).resolve())
    create_icon()
    run(
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--windowed",
        "--onedir",
        "--noupx",
        "--target-arch",
        "universal2",
        "--name",
        "DJ Cam",
        "--osx-bundle-identifier",
        "com.abwebsit3.djcam",
        "--icon",
        STAGE / "DJCam.icns",
        "--log-level",
        "WARN",
        "main.py",
        cwd=ROOT,
    )
    contents = PACKAGE / "Contents"
    resources = contents / "Resources"
    helpers = contents / "Helpers"
    helpers.mkdir(exist_ok=True)
    for file in ("adb", "scrcpy"):
        shutil.copy2(TOOLS / file, helpers / file)
    for file in ("scrcpy-server", "scrcpy.png"):
        shutil.copyfile(TOOLS / file, resources / file)
    licenses = resources / "licenses"
    shutil.copytree(ROOT / "licenses", licenses)
    shutil.copyfile(TOOLS / "LICENSE", licenses / "scrcpy.txt")
    shutil.copyfile(STAGE / "adb-NOTICE.txt", licenses / "adb-NOTICE.txt")
    collect_licenses(licenses)
    info = contents / "Info.plist"
    props = plistlib.loads(info.read_bytes())
    props.update(
        LSMinimumSystemVersion="14.4",
        CFBundleShortVersionString="0.1.0",
        CFBundleVersion="1",
        NSHighResolutionCapable=True,
        CFBundleDevelopmentRegion="fr",
    )
    info.write_bytes(plistlib.dumps(props))
    # Signature locale de l'enveloppe, sans remplacer la signature de Google sur ADB.
    run("codesign", "--force", "--sign", "-", PACKAGE)
    with tempfile.TemporaryDirectory(prefix="DJ Cam ") as tmp:
        folder = Path(tmp) / "DJCam"
        folder.mkdir()
        run("ditto", PACKAGE, folder / PACKAGE.name)
        shutil.copytree(ROOT / "docs", folder / "docs")
        shutil.copyfile(ROOT / "README.md", folder / "README.md")
        run("ditto", "-c", "-k", "--keepParent", "--norsrc", folder, ZIP)
    with tempfile.TemporaryDirectory(prefix="DJ Cam extrait ") as tmp:
        run("ditto", "-x", "-k", ZIP, tmp)
        validate(Path(tmp) / "DJCam" / PACKAGE.name)
    print(f"{ZIP.name} · SHA-256 {sha256(ZIP.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("prepare", "build"))
    args = parser.parse_args()
    if args.step == "prepare":
        prepare()
    else:
        build()
