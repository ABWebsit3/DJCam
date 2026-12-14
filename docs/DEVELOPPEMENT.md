# Développer et compiler DJ Cam

## Lancer sur macOS

Utiliser Python 3.14 standard et un environnement isolé. Le paquet officiel PySide6 Essentials contient les modules Qt nécessaires. Les modules supplémentaires de PySide6 ne sont pas requis.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
```

Télécharger la [distribution macOS de scrcpy 5.1](https://github.com/Genymobile/scrcpy/releases/tag/v5.1) adaptée au processeur du Mac. Vérifier le SHA-256 avec `shasum -a 256` puis extraire sous `.tools/`. Sur Intel, le répertoire attendu est `.tools/scrcpy-macos-x86_64-v5.1`. Sur Apple Silicon, indiquer explicitement le dossier extrait, par exemple `export DJCAM_TOOLS="$PWD/.tools/scrcpy-macos-aarch64-v5.1"`. La variable pointe sur le répertoire réunissant `adb`, `scrcpy` et `scrcpy-server`. En son absence et sans distribution locale, DJ Cam cherche les deux exécutables dans le PATH. Dans le paquet portable, seuls les exécutables du dossier `tools` sont utilisés.

```sh
.venv/bin/python -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen .venv/bin/python main.py --self-test
.venv/bin/python main.py
```

Le test des options natives requiert scrcpy 5.1 et ADB 37.0.4. Il est ignoré sans les deux outils. Les tests d’intégration remplacent les commandes par des sous-processus de test. Ils utilisent la boucle Qt réelle pour tester les sorties partielles, les délais, la surveillance et la reprise avec les mêmes arguments. `--self-test` vérifie la présence des outils, initialise l’interface et la ferme. Il n’ouvre pas la caméra.

## Application universelle pour macOS

Le [workflow macOS](../.github/workflows/macos.yml) et la construction locale utilisent un Python 3.14 Universal 2 de python.org, les outils de ligne de commande Apple, PySide6 et PyInstaller. [Qt fixe la cible minimale à macOS 14.4](https://doc.qt.io/qt-6/macos.html). Lancer depuis la racine du projet après l’installation des dépendances.

```sh
.venv/bin/python scripts/macos.py prepare
DJCAM_TOOLS="$PWD/build/mac/tools" .venv/bin/python -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/macos.py build
```

Le script vérifie les empreintes des [deux archives scrcpy](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/macos.md) et de [Google ADB](https://github.com/Genymobile/scrcpy/blob/v5.1/app/deps/adb_macos.sh). Il compare le serveur Android, réunit les exécutables natifs scrcpy avec lipo et utilise la distribution universelle d’ADB. PyInstaller crée directement l’app en mode [universal2](https://pyinstaller.org/en/stable/feature-notes.html#macos-multi-arch-support). L’app se trouve sous `dist/DJ Cam.app`. Les exécutables enfants sont dans Contents/Helpers, les licences et le serveur Android dans Contents/Resources. La signature locale conserve la signature de Google sur ADB. Le script extrait `DJCam-macOS-Universal.zip` avec ditto, vérifie la signature et les deux architectures, puis lance chaque binaire dans l’architecture native du Mac de compilation.

## Paquet Windows portable

Le [workflow](../.github/workflows/windows.yml) s’exécute sur un runner Windows 2025 x64 pour les envois sur main et les branches codex, les tags commençant par v, les demandes de fusion ou le lancement manuel. Il ne demande aucun secret de projet. Sous Windows, exécuter les mêmes étapes dans PowerShell depuis la racine du dépôt.

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r windows.lock
.venv\Scripts\python.exe scripts\windows.py prepare
$env:DJCAM_TOOLS = (Resolve-Path build\vendor\tools).Path
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe scripts\windows.py build
```

La préparation télécharge [scrcpy 5.1 win64](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/windows.md) et les [Platform Tools 37.0.4](https://github.com/Genymobile/scrcpy/blob/v5.1/app/deps/adb_windows.sh). Elle refuse toute empreinte différente et compare ADB et ses deux DLL octet par octet. Les archives restent en cache sous `.tools`. Si le cache est endommagé, déplacer l’archive signalée avant de recommencer. Lors d’une mise à jour, contrôler les sommes officielles, les options, les bibliothèques et licences, puis actualiser le verrou Windows et les exigences de développement ensemble.

PyInstaller utilise le mode dossier sans console. Le script ajoute les outils, les notices et la documentation. Il teste la copie extraite dans un chemin avec espaces et avec un PATH réduit au système. L’artefact `DJCam-Windows-x64.zip` contient un seul répertoire `DJCam`. Le journal de compilation indique son SHA-256. Un démarrage réussi sur le runner ne qualifie pas Windows 10, un PC vierge ni un téléphone.

## Organisation

- `djcam/model.py` construit les arguments et interprète les réponses ADB, la liste des caméras et les cadences.
- `djcam/process.py` lance des QProcess asynchrones. Le volume conservé en mémoire est borné. À l’arrêt, le processus reçoit une demande de fermeture puis un arrêt forcé après 1,8 seconde si nécessaire.
- `djcam/controller.py` pilote la détection, les délais, les mesures et la reprise. Un changement de génération écarte les mesures périmées après une déconnexion.
- `djcam/window.py` et `djcam/visuals.py` dessinent la régie. Le processus scrcpy rend directement la vidéo sans traitement d’image en Python.
- `main.py` initialise Qt en français et la rotation des journaux.

## Références techniques

[Caméras et limites des formats](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/camera.md) · [Vidéo, orientation, tampon et cadence](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/video.md) · [Fenêtre](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/window.md) · [Sélection USB](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/connection.md) · [Compteur de rendu](https://github.com/Genymobile/scrcpy/blob/v5.1/app/src/fps_counter.c) · [ADB](https://developer.android.com/tools/adb) · [Batterie Android](https://developer.android.com/reference/android/os/BatteryManager) · [Plateformes Qt](https://doc.qt.io/qt-6/supported-platforms.html) · [PyInstaller](https://pyinstaller.org/en/stable/).
