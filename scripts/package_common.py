"""Téléchargements vérifiés et références de licences pour les paquets portables."""

import os
import shutil
import sys
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".tools"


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


def collect_licenses(folder):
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
