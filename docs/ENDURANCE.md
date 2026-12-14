# Recette sur le Xiaomi 17T et OBS Studio

**Fiche à remplir sur matériel réel. Aucun résultat n’est prérempli.** Prévoir cinq heures de session après les essais courts. Utiliser une scène de test et un enregistrement local OBS. Pour qualifier cinq heures sans coupure, refaire une session complète sans les débranchements volontaires.

## Préparer le poste

Consigner la version de Windows ou macOS, le processeur, la carte graphique et son pilote, OBS et sa méthode de capture, la version de DJ Cam, le modèle et la version Android/HyperOS, le port et le câble USB, la température ambiante, la luminosité et la ventilation. Prévoir assez de disque et empêcher la mise en veille automatique de l’ordinateur durant l’essai. Conserver les protections thermiques du téléphone. Sur Mac, vérifier la permission de capture d’OBS et tester la reprise de la fenêtre sur le bureau utilisé pour le set.

1. Tester le ZIP extrait dans un chemin avec espaces sur chaque système cible, idéalement sans Python, ADB, scrcpy ou Qt préinstallés. Démarrer hors connexion Internet. Contrôler le refus d’autorisation USB puis l’acceptation.
2. Essayer chaque profil deux minutes avec un sujet mobile. Relever les ID proposés, le champ visible, le zoom, les quatre rotations, la cadence stabilisée et les éventuels refus de caméra ou d’encodeur. Tester séparément l’écran du téléphone verrouillé et déverrouillé. Choisir l’état qui préserve la caméra sur cette version de HyperOS.
3. Vérifier la source **Capture de fenêtre** avec correspondance du titre `DJ Cam - Video OBS` dans l’enregistrement OBS. Contrôler les bords, le curseur, la netteté, l’absence d’icône et d’interface. Tester aussi le passage de la régie au premier plan.
4. Capturer l’audio du mixeur DJ dans OBS. Préparer un signal visuel et sonore commun, comme un clap filmé et repris par un micro routé dans la même chaîne que le mix. Relever tous les filtres et décalages existants.
5. Commencer avec Live DJ. Employer le même éclairage, la même alimentation et les mêmes réglages OBS que pour le live. Lancer l’enregistrement et ouvrir les statistiques OBS. Commencer un nouveau fichier [releves.csv](releves.csv).

## Déroulement

| Instant | Manipulation et preuve à conserver |
| --- | --- |
| Départ | Noter la batterie, la température, la charge et la cadence. Mesurer la latence et la synchronisation initiales. |
| Toutes les 15 min | Remplir une ligne de relevé. Vérifier que le sujet bouge dans OBS, la cadence, l’état USB, les alertes, le compteur de reprises, les images manquées au rendu et à l’encodage, le CPU et la mémoire du processus. |
| Chaque heure | Répéter les mesures de latence et de synchro sur cinq événements. Conserver les instants de l’enregistrement pour la relecture. |
| 1 h 30 | Débrancher le câble pendant 10 secondes. Rebrancher sur le même port. Chronométrer séparément la détection USB, la reprise scrcpy et le retour du mouvement dans OBS. |
| 2 h 30 | Fermer seulement la fenêtre vidéo. Vérifier la nouvelle fenêtre, la continuité du compteur de session et la correspondance du titre dans OBS. |
| 3 h 30 | Débrancher pendant 30 secondes, puis reconnecter le même téléphone. Vérifier les réglages, l’orientation, l’ID et la charge. Refaire le contrôle audio juste après la reprise. |
| 4 h | Marquer la durée habituelle du set et mesurer la dérive depuis le départ. |
| 5 h | Derniers relevés, clap et mesures de latence. Arrêter DJ Cam puis OBS. Vérifier la libération de la caméra en la rouvrant sur le téléphone. Vérifier l’absence de processus scrcpy résiduel. Sauvegarder journal, relevés et enregistrement. |

En cas d’alerte système, de surchauffe ou de batterie proche de l’arrêt, interrompre l’essai et documenter la cause. L’état « En charge » ne garantit pas que le port compense la consommation. Refaire l’essai avec Endurance si nécessaire.

## Mesurer sans confondre les délais

**Latence vidéo locale.** Afficher un chronomètre avec millisecondes sur le PC, dans le champ du Xiaomi. Placer l’aperçu OBS à côté, hors du champ. Prendre une capture d’écran contenant le chronomètre direct et sa copie filmée. Soustraire la lecture retardée de la lecture directe. Sur cinq captures, noter la médiane et le maximum. Pour isoler le retard supplémentaire d’OBS, inclure aussi la fenêtre scrcpy et comparer les trois lectures. Conserver la fréquence de l’écran et celle d’OBS avec les résultats. Cette mesure inclut les rafraîchissements et ne mesure pas le délai jusqu’aux spectateurs.

**Décalage audio/vidéo.** Dans un éditeur affichant la forme d’onde de l’enregistrement, repérer l’instant du contact visuel et le début du pic audio. Calculer `Δ = instant vidéo − instant audio` en millisecondes. Une valeur positive indique que le son arrive avant l’image. Retarder alors l’audio dans OBS. Si l’image est en avance, examiner le retard du chemin audio ou retarder la source vidéo. Refaire la mesure après correction. À 30 i/s une image dure environ 33,3 ms, à 60 i/s environ 16,7 ms. La dérive est la différence entre le décalage final et le décalage initial à réglages constants.

**Coupures.** Classer chaque trou ou gel comme provoqué ou spontané. Distinguer une perte du téléphone, une relance de scrcpy et une source OBS restée noire. Une cadence positive ne prouve pas que le contenu de l’image change. Contrôler l’enregistrement aux instants du journal, et le parcourir en accéléré avec un objet mobile ou une horloge dans le champ.

## Décider du profil à retenir

Critères proposés pour une première recette, à adapter aux contraintes du set. Aucune coupure spontanée, aucune intervention manuelle pour les reprises provoquées après autorisation, retour dans OBS en moins de 30 secondes après rebranchement, paramètres préservés, aucune alerte thermique persistante, réserve de batterie suffisante à cinq heures et dérive audio/vidéo d’au plus une image. Fixer la latence locale acceptable avant l’essai et la comparer à la médiane et au maximum mesurés. Consigner également les échecs et les fonctions non disponibles. Une réussite ne qualifie que la combinaison réellement testée.
