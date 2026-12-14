"""Sous-processus réservé aux tests d'intégration sans téléphone."""

import sys
import time
from pathlib import Path

folder = Path(sys.argv[1])
args = sys.argv[2:]
if args[0] == "devices":
    print("List of devices attached")
    print((folder / "devices").read_text())
elif args[0] == "-d":
    print((folder / "serial").read_text())
elif "battery" in args:
    print("level: 60\nstatus: 2\ntemperature: 315")
elif "--list-camera-sizes" in args:
    print("--camera-id=2    (back, 4096x3072, fps={30, 60}, zoom-range=[0.6, 8])\n    - 1920x1080")
else:
    with (folder / "launches").open("a") as out:
        print(repr(args), file=out)
    print("INFO: 3", end="", flush=True)
    time.sleep(0.02)
    print("0 fps (+1 frames skipped)", flush=True)
    while not (folder / "crash").is_file():
        time.sleep(0.02)
    sys.exit(2)
