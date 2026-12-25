# Architecture

```
lancer.py                     point d'entrée de l'exécutable
mystic_oracle/
  application.py              assemblage, polices, journal technique, instance unique
  autotest.py                 contrôle de bout en bout de l'application installée
  chemins.py                  ressources livrées et dossier de l'utilisateur
  coeur/                      métier, sans interface ni IA
    cartes.py                 jeux de cartes, personnalisation, import et export
    tirages.py                méthodes, méthodes personnelles, calculs numérologiques
    session.py                mélange, coupe, sélection, compléments (aucun accès à la question)
    personne.py               profil : âge, étape de vie, repères de naissance, liens avec les cartes
    suivi.py                  comparaison de deux tirages, cartes récurrentes
    contexte.py               domaine, forme et horizon de la question, recommandation, précautions
    regles.py                 associations, voisinages, contradictions, lecture sans IA
  ia/
    ollama.py                 client local, génération progressive, annulation, téléchargement
    consignes.py              connaissances transmises au modèle pour CE tirage
    verification.py           retrait des cartes inventées
    materiel.py               mémoire, carte graphique, modèle conseillé
  stockage/                   SQLite, export PDF et texte, sauvegarde
  interface/                  objets exposés à QML (*_qt.py) et écrans (qml/)
  systeme/                    rappel quotidien (Planificateur de tâches), recherche de mise à jour
  rappel_quotidien.py         petite fenêtre du rappel (--rappel)
  data/                       base de connaissances au format JSON
  ressources/                 polices, pictogrammes, décors
outils/                       génération des illustrations, des décors et des sons
installation/                 PyInstaller, Inno Setup, script de compilation
tests/                        tests automatisés
```

## Trajet d'une consultation

1. `contexte.analyser_question` repère le domaine, la forme de la question et les précautions utiles.
2. `SessionTirage` mélange le paquet (Fisher-Yates, `random.SystemRandom`) et distribue. Il ne reçoit ni la question ni
   l'IA. L'interface ne connaît que le *nombre* de cartes de l'éventail, jamais leur identité.
3. `regles.analyser` choisit pour chaque carte le texte correspondant au domaine, à l'emplacement et à l'orientation, puis
   calcule associations, influences des voisines, contradictions, repères de temps et dynamique.
   Le profil (`personne.profil`) intervient ici, après le tirage : il ajoute une adresse, une question de réflexion et des
   résonances calculées. `SessionTirage` ne le reçoit jamais.
4. `consignes` récupère uniquement ces faits et les transmet au modèle : c'est la génération augmentée par les
   connaissances locales. Aucune autre carte n'apparaît dans la consigne.
5. `verification` contrôle le texte terminé. Sans modèle, ou en cas d'erreur, `regles.rediger` produit la lecture.

## Choix techniques

- **Ollama plutôt qu'une bibliothèque intégrée** : il gère NVIDIA, AMD, Intel et le processeur, et se met à jour séparément.
  Le client n'accepte qu'une adresse locale et ignore les modèles « cloud » d'Ollama, qui sortiraient de l'ordinateur.
- **Annulation** : elle ferme la connexion, ce qui arrête aussi le calcul du modèle.
- **Fluidité** : réseau et IA s'exécutent dans des fils séparés. Le contrôle automatique mesure les blocages de l'interface.
- **Transparence** : fenêtre sans bordure avec canal alpha. L'opacité se règle de 55 à 100 %.
- **Instance unique** : un second lancement ou le rappel envoie la page voulue à la fenêtre ouverte (canal local QLocalServer).
- **Suivi** : l'IA peut citer une carte du tirage précédent uniquement dans la rubrique de comparaison. Elle ne peut pas y faire
  revenir une carte absente de l'un des deux tirages, et la liste exacte des cartes communes est ajoutée par le programme.
- **Sons** : fichiers WAV synthétisés par `outils/sons.py`, lus par QSoundEffect. FFmpeg n'est pas livré.
- **Mises à jour** : les données personnelles sont séparées du programme, et la base porte un numéro de version.
