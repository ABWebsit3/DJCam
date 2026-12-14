# DJ Cam

DJ Cam ouvre la caméra d’un téléphone Android relié en USB dans une fenêtre dédiée à OBS Studio. La régie en français affiche séparément les réglages, la batterie, la température et la cadence de rendu. L’application fonctionne en local, sans compte, abonnement, publicité, télémétrie, filigrane ni minuterie d’arrêt.

**Version 0.1.0 à valider avant un vrai set.** La détection des objectifs, les formats du Xiaomi 17T, la latence et la reprise de la source dans OBS nécessitent des essais sur le matériel cible. La [fiche d’endurance](docs/ENDURANCE.md) décrit le test de cinq heures.

![Régie DJ Cam sans téléphone connecté, capture de développement sur macOS](docs/regie.png)

## Premier lancement sur Mac

1. Utiliser un Mac **Intel ou Apple Silicon sous macOS 14.4 ou ultérieur**. Télécharger `DJCam-macOS-Universal.zip` dans les artefacts du [workflow macOS](https://github.com/ABWebsit3/DJCam/actions/workflows/macos.yml) ou utiliser la copie construite localement. Extraire l’archive avec le Finder et copier **DJ Cam.app** dans Applications. Python, Qt, scrcpy et ADB sont intégrés.
2. L’app porte une signature locale ad hoc, sans certificat Developer ID ni notarisation Apple. Si macOS bloque une copie dont la provenance a été vérifiée, suivre la [procédure Apple](https://support.apple.com/fr-fr/102445) dans **Réglages Système → Confidentialité et sécurité → Ouvrir quand même** après le premier essai.
3. Comme sous Windows, activer le débogage USB du téléphone, le déverrouiller, le relier par un câble de données et autoriser ce Mac. Sur un ordinateur prêté, éviter de mémoriser l’autorisation. Lancer DJ Cam, sélectionner le profil et ouvrir la vidéo.
4. Autoriser OBS à enregistrer l’écran dans les réglages de confidentialité de macOS, puis redémarrer OBS si demandé. Dans OBS, ajouter la source [Capture d’écran macOS](https://obsproject.com/kb/macos-screen-capture-source), choisir la méthode **Capture de fenêtre** et la fenêtre `DJ Cam - Video OBS` de scrcpy. Masquer le curseur. Laisser la vidéo visible sur un bureau actif. Vérifier la source après chaque reconnexion. Si elle reste noire, sélectionner à nouveau la nouvelle fenêtre.
5. Capturer le mixeur dans OBS et contrôler le décalage comme sous Windows. Les journaux du Mac restent dans `~/Library/Application Support/DJ Cam/journaux`. Le bouton **Journal** ouvre leur dossier. Pour effacer la copie de l’application sur le Mac prêté, quitter DJ Cam puis mettre l’app à la corbeille. Les journaux et la clé ADB utilisateur sont distincts de l’app.

## Premier lancement sur Windows

1. Utiliser Windows 10 x64 version 1809 ou ultérieure, ou Windows 11 x64. Télécharger `DJCam-Windows-x64.zip` dans les artefacts d’un [workflow Windows réussi](https://github.com/ABWebsit3/DJCam/actions/workflows/windows.yml).
2. Extraire **tout** le ZIP dans un dossier accessible en écriture. Conserver `DJCam.exe`, `_internal` et `tools` ensemble. Python, Qt, scrcpy et ADB sont intégrés. OBS Studio reste le logiciel de diffusion.
3. Sur le téléphone sous Android 12 ou ultérieur, activer les options développeur puis **Débogage USB**. Les intitulés de HyperOS dépendent de la version. Fermer les applications qui utilisent la caméra. Brancher un câble de données directement sur le PC, déverrouiller le téléphone et autoriser la clé de ce PC de confiance quand Android le demande.
4. Lancer `DJCam.exe`. Attendre « USB connecté » et la fin de la lecture des caméras. Si Windows ne reconnaît pas le téléphone, vérifier le câble et le [pilote USB du fabricant](https://developer.android.com/studio/run/oem-usb). La portabilité du programme ne remplace pas un pilote matériel manquant.
5. Commencer avec **Live DJ**, caméra arrière automatique et rotation 0°. Cliquer sur **Démarrer la vidéo**. Adapter la rotation après un premier essai. Les réglages sont verrouillés pendant la session. Arrêter la vidéo pour les modifier.

Aucune application à installer sur Android. [scrcpy transfère un serveur temporaire](https://github.com/Genymobile/scrcpy/blob/v5.1/doc/develop.md) et l’exécute avec ADB. Le débogage USB est nécessaire. Le flux ne passe pas par le Wi-Fi. Utiliser un seul téléphone USB à la fois.

## Régler OBS sous Windows

1. Dans la scène OBS, ajouter une source **Capture de fenêtre** et choisir `[scrcpy.exe]: DJ Cam - Video OBS`. La fenêtre de régie a un titre différent. Laisser la vidéo ouverte et non minimisée.
2. Choisir une correspondance stricte sur le titre pour retrouver la fenêtre après une reprise. Désactiver la capture du curseur. Essayer la méthode de capture Windows 10/Windows Graphics Capture si la méthode automatique donne une image noire. Vérifier la [documentation OBS](https://obsproject.com/kb/window-capture-sources).
3. Ajuster la source au canevas. Vérifier dans un enregistrement local le cadrage, l’absence d’interface et la définition effective. La capture de fenêtre dépend de la taille rendue par Windows. Demander du 4K à Android ne garantit pas une capture OBS en 4K sur un bureau plus petit.
4. Ajouter le son du mixeur ou de l’interface audio DJ dans OBS. DJ Cam ne transporte aucun son. Vérifier la synchronisation avec un clap et corriger le décalage dans les propriétés audio avancées d’OBS.
5. Pour terminer, utiliser **Arrêter la vidéo** dans la régie. Fermer seulement la fenêtre vidéo déclenche une tentative de reprise. DJ Cam ne lance ni ne termine le direct OBS.

## Profils et compatibilité

| Profil | Taille demandée | Cadence | Débit demandé |
| --- | --- | --- | --- |
| Endurance | 1280 × 720 | 30 i/s | 4 Mbit/s |
| **Live DJ** par défaut | 1920 × 1080 | 30 i/s | 8 Mbit/s |
| Performance | 1920 × 1080 | 60 i/s | 16 Mbit/s |
| Ultra HD expérimental | 3840 × 2160 | 30 i/s | 24 Mbit/s |

H.264, sans audio ni contrôle à distance, tampon vidéo additionnel de 0 ms. Le temps de capture, d’encodage, de transport, de décodage et de composition OBS reste à mesurer. Les profils sont modifiables de 1 à 100 Mbit/s et par quarts de tour.

Les entrées « ID » et le zoom dépendent de Camera2 et de ce qu’expose HyperOS. La sélection d’un identifiant ou d’un rapport de zoom ne garantit pas une optique physique particulière. Les tailles et fréquences annoncées par Android sont indicatives. DJ Cam permet un essai même pour un format non déclaré. La cadence affichée provient du rendu scrcpy sur le PC. En cas d’échec répété, arrêter puis essayer Endurance et la caméra arrière automatique.

## Surveillance et reprise

- DJ Cam interroge ADB toutes les 3 secondes et vérifie le transport USB. Une autorisation manquante, un appareil hors ligne ou plusieurs téléphones produisent un message explicite. Le bouton circulaire relance l’inventaire au repos.
- Le compteur démarre au premier relevé positif de cadence et inclut les coupures. Les reconnexions comptent les retours effectifs d’images. La session reprend avec le même numéro de série et les mêmes options. Aucun basculement automatique sur un autre téléphone.
- DJ Cam relance scrcpy si le processus se termine, si aucune image n’est confirmée après 25 secondes au démarrage ou si le rendu ne progresse plus pendant 10 secondes. Le délai des tentatives augmente de 2 à 30 secondes. Une image figée qui continue à produire des trames et une panne propre à OBS peuvent échapper à cette surveillance.
- Le titre vidéo reste stable. Une coupure peut produire un noir et une recréation de la fenêtre. La reprise par OBS doit être vérifiée. Prévoir une scène de secours.
- Batterie, température **de la batterie** et charge sont lues toutes les 15 secondes si accessibles. Les alertes visuelles commencent à 20 % ou 42 °C et deviennent rouges à 10 % ou 45 °C. Ces seuils choisis pour l’application ne sont pas des limites constructeur et n’interrompent pas automatiquement la vidéo. Tenir compte des avertissements de l’appareil.
- **Journal** donne accès aux événements et au dossier `journaux` près de l’exécutable, avec repli vers les données utilisateur de Qt si l’ouverture du journal échoue. Rotation à 2 Mo avec quatre sauvegardes. Ces fichiers locaux peuvent contenir les diagnostics ADB et scrcpy. Aucune image n’est enregistrée par DJ Cam.
- La fermeture de la régie arrête ses commandes et son processus scrcpy. Le serveur ADB local partagé peut rester actif. Android peut mémoriser l’autorisation du PC et ADB conserve sa clé sur le PC.

## Développement

Voir [la préparation sur Mac et la compilation Windows](docs/DEVELOPPEMENT.md), [les licences](licenses/COMPOSANTS.md) et [le protocole de validation](docs/ENDURANCE.md).
