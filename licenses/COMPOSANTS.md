# Composants redistribués dans DJ Cam pour Windows et macOS

Sur Mac, les notices sont dans `DJ Cam.app/Contents/Resources/licenses`. Les binaires [scrcpy Intel et Apple Silicon](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/macos.md) sont réunis dans un exécutable universel et les bibliothèques de scrcpy sont liées statiquement ou fournies par le système. La copie d’ADB et sa notice proviennent de [Platform Tools pour macOS](https://dl.google.com/android/repository/platform-tools_r37.0.4-darwin.zip). Les composants WinUSB et les runtimes Microsoft concernent uniquement Windows.

Le paquet fournit les textes de licence et les notices dans ce dossier. Les notices ADB, Python, scrcpy et PyInstaller sont prélevées sur les distributions à la compilation. Les bibliothèques partagées restent dans des fichiers séparés. Les références suivantes identifient les projets et leurs sources.

| Composant | Texte et provenance |
| --- | --- |
| Python 3.14 | `Python.txt` de l’interpréteur livré par le runner. [CPython](https://github.com/python/cpython/tree/3.14) |
| Qt, Qt for Python, PySide6 Essentials et Shiboken6 6.12.1 | LGPL v3, `qt-lgpl.txt` et `qt-gpl.txt`. [Qt Base](https://github.com/qt/qtbase/tree/v6.12.1), [Qt SVG](https://github.com/qt/qtsvg/tree/v6.12.1), [Qt for Python](https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.12.1) et [composants tiers de Qt](https://doc.qt.io/qt-6/licenses-used-in-qt.html). Les DLL de runtime Microsoft sont fournies par les roues Windows de Qt for Python. |
| Chargeur PyInstaller 6.22.3 | `PyInstaller-COPYING.txt`, GPL avec exception du chargeur. [Sources](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3) |
| scrcpy client et serveur 5.1, Genymobile | Apache 2.0, `scrcpy.txt`. [Sources et recettes de compilation](https://github.com/Genymobile/scrcpy/tree/v5.1/app/deps) |
| ADB et pilotes d’accès WinUSB de Platform Tools 37.0.4 | `adb-NOTICE.txt` issu de [l’archive Google](https://dl.google.com/android/repository/platform-tools_r37.0.4-win.zip). [Sources Android](https://android.googlesource.com/platform/packages/modules/adb/) |
| SDL 3.4.22 | zlib, `SDL.txt`. [Sources](https://github.com/libsdl-org/SDL/tree/release-3.4.22) |
| FFmpeg 9.1 | LGPL 2.1, `ffmpeg.txt`. [Sources](https://ffmpeg.org/releases/ffmpeg-9.1.tar.xz) et [options de compilation](https://github.com/Genymobile/scrcpy/blob/v5.1/app/deps/ffmpeg.sh) |
| libusb 1.0.30 | LGPL 2.1, `libusb.txt`. [Sources](https://github.com/libusb/libusb/tree/v1.0.30) |
| dav1d 1.5.5 et zlib | `dav1d.txt` et `zlib.txt`. [dav1d](https://downloads.videolan.org/pub/videolan/dav1d/1.5.5/) et [zlib](https://zlib.net/) |

Les bibliothèques Qt, FFmpeg et libusb sont fournies sans modification. Les textes de licence correspondants s’appliquent à leur remplacement et à leur modification. OBS Studio n’est pas redistribué dans le paquet.
