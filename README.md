# Mystic Oracle AI

Logiciel Windows de cartomancie symbolique : vous posez une question, vous tirez vos cartes, et une intelligence
artificielle **installée sur votre ordinateur** rédige une lecture adaptée à la question, aux cartes et à leur place.
Sans abonnement, sans compte et sans envoi de données.

![Aperçu du logiciel](docs/apercu.png)

> Logiciel indépendant, inspiré de la structure de l'Oracle Gé créé par Gérard Barbier (éditions Trajectoire). Il n'est
> ni affilié à l'auteur ou à l'éditeur, ni approuvé par eux. Les illustrations et les textes sont originaux.

## Installer

1. Téléchargez `MysticOracleAI-1.2.0-Installation.exe` (page *Releases*, ou onglet *Actions*, dernière exécution réussie,
   fichier `MysticOracleAI-Installation`).
2. Lancez-le. Aucun droit d'administrateur n'est nécessaire. Le fichier n'est pas signé : Windows peut afficher
   « Windows a protégé votre ordinateur ». Choisissez alors *Informations complémentaires*, puis *Exécuter quand même*.
3. Pour les lectures rédigées par l'IA, installez [Ollama](https://ollama.com/download) (gratuit), puis ouvrez
   *Paramètres > IA locale* et téléchargez un modèle. Le logiciel indique celui qui convient à votre ordinateur.

Sans Ollama, tout fonctionne : les lectures viennent alors du moteur de règles symboliques, et l'interface l'indique.

Configuration : Windows 10 (1809 ou plus récent) ou Windows 11, 64 bits. Conseillé pour l'IA : 16 Go de RAM et 8 Go de VRAM.

## Fonctions

- 61 lames illustrées, 34 méthodes de tirage, et un éditeur pour créer les vôtres.
- Lecture personnalisée selon le nom, l'âge (calculé automatiquement) et le pays de naissance de la personne.
- Fiches « client » et « proche », avec coordonnées et notes privées jamais transmises à l'IA.
- Suivi dans le temps : reprendre une question, comparer deux tirages, repérer les cartes qui reviennent.
- Tirage à deux : couple, amis, parent et enfant.
- Cinq styles de lecture, ambiances sonores, décors de saison.
- Carte du jour avec calendrier et rappel quotidien facultatif.
- Recherche de mise à jour uniquement quand vous la demandez.
- Tirage dans un éventail face cachée, tirage automatique, ou saisie des cartes d'un jeu réel.
- Lecture en quatre niveaux, discussion sur le tirage, cartes complémentaires et recouvrement.
- Bibliothèque modifiable, import et export de jeux, historique, favoris, journal, statistiques, export PDF et texte.
- Sauvegarde et restauration, historique désactivable, suppression définitive.

## Documentation

- [Guide utilisateur](docs/GUIDE-UTILISATEUR.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Base de connaissances : sources, choix et données manquantes](docs/BASE-DE-CONNAISSANCES.md)
- [Signer l'installateur](docs/SIGNATURE.md)
- [Licences tierces](docs/LICENCES-TIERCES.md)

## Développer

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m mystic_oracle          # lancer
.venv\Scripts\python -m pytest                 # tester
powershell -ExecutionPolicy Bypass -File installation\compiler.ps1   # exécutable et installateur
```

La création de l'installateur demande [Inno Setup 6](https://jrsoftware.org/isdl.php).

À chaque envoi sur `main`, GitHub Actions compile l'installateur sur une machine Windows, l'installe, pilote l'application
installée, mesure la transparence de la fenêtre, la désinstalle, puis vérifie une lecture produite par une vraie IA locale
(tous les modèles proposés jusqu'à 8B lors d'un lancement manuel). Un tag `v1.2.0` publie une version.
