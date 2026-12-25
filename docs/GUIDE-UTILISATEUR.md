# Guide utilisateur

## Se présenter

Avant la première question, le logiciel demande votre **nom ou prénom**, votre **date de naissance** et votre **pays de
naissance**. L'âge se calcule tout seul et reste à jour.

- La date s'écrit `JJ/MM/AA` ou `JJ/MM/AAAA`. Avec deux chiffres, l'année retenue est la plus récente possible : `01/01/26`
  donne 2026. Écrivez `01/01/1926` pour une personne née en 1926. La date comprise et l'âge s'affichent aussitôt.
- Le bouton à gauche de la question indique pour qui vous tirez les cartes. Cliquez dessus pour changer de personne.
- Désactivez *Me reconnaître la prochaine fois* pour que le profil soit oublié à la fermeture.

La lecture s'adresse à vous par votre nom, tient compte de votre âge et de votre étape de vie, et relie votre profil aux cartes
tirées dans la rubrique **Votre profil dans ce tirage**. Le profil n'influence jamais le hasard du tirage. Pour une personne
mineure, la lecture évite les thèmes amoureux et sexuels.

**Précisions facultatives** : accord au féminin ou au masculin, situation, activité, pays où l'on vit. Elles rendent la lecture
de l'IA plus juste, et rien n'oblige à les remplir.

## Clients et proches

La page **Clients et proches** réunit une fiche par personne : identité, précisions, téléphone, courriel, notes privées,
tirages et cartes qui reviennent. *Nouveau tirage pour…* la rend active.

- Les coordonnées et les notes privées ne sont jamais transmises à l'IA ni ajoutées aux exports d'une consultation.
- **Exporter** rassemble tout ce que le logiciel sait d'une personne. **Supprimer** efface sa fiche et, si vous le cochez,
  tous ses tirages.
- Si vous recevez des clients, vous êtes responsable de leurs données : demandez leur accord, ne notez que l'utile et
  répondez à leurs demandes d'accès ou d'effacement. Protégez aussi votre session Windows.

## Suivre une question dans le temps

**Reprendre la question** (historique ou fiche) prépare un nouveau tirage sur la même question. La lecture contient alors
**Depuis votre dernier tirage** : ce qui revient, ce qui change et l'évolution de la tonalité. L'historique affiche la
comparaison des deux tirages. Écrire une autre question rompt le lien.

## Tirer les cartes à deux

Choisissez **Lien entre deux personnes** (amis, parent et enfant, collègues, couple) ou **Couple et relations**, puis la
seconde personne. La lecture parle du lien : elle n'affirme jamais ce que l'autre pense. Avec une personne mineure, seule la
première méthode est proposée, sans lecture amoureuse.

## Carte du jour

Une carte par jour et par personne, avec un conseil, une note et un calendrier. Le **rappel quotidien** ouvre une petite
fenêtre à l'heure choisie, même si l'application est fermée. Il s'agit d'une tâche planifiée de Windows : désactivez
l'interrupteur, ou désinstallez l'application, et elle disparaît.

## Sons et décor

**Paramètres > Sons et décor** : bruits de cartes, ambiance (nuit, harpe, pluie, feu), volume et décor de saison.

## Faire un tirage

1. Dans **Nouveau tirage**, écrivez votre question. Le logiciel reconnaît le domaine et propose une méthode.
2. Gardez la méthode proposée ou choisissez-en une dans la liste. Un point doré signale une méthode documentée, un point
   violet une méthode créée pour le logiciel.
3. **Mélangez** et **coupez** si vous le souhaitez : le paquet est déjà mélangé au départ.
4. Choisissez vos cartes dans l'éventail (clic, ou flèches puis Entrée). La molette fait défiler l'éventail.
   **Automatique** tire au hasard les cartes manquantes.
5. **Retournez** les cartes, puis cliquez sur **Interpréter**. Le bouton devient **Arrêter** pendant la rédaction.

Certaines méthodes demandent une information : date de naissance (numérologique), prénom et nom (chiffre cosmique),
prénom, ou nombre de cartes (tirage libre). Le champ est déjà rempli d'après votre profil. Dans la méthode des six, la carte placée au centre dépend du domaine.

### Avec un vrai jeu de cartes

Choisissez **Jeu réel**, puis saisissez vos cartes dans l'ordre des emplacements. Une carte déjà posée disparaît de la liste.

## Lire le résultat

- **Interprétation** : la lecture, en quatre niveaux (rapide, standard, approfondie, expert).
- **Style** (avec l'IA) : équilibré, doux, direct, poétique ou concret. Relancez l'interprétation pour l'appliquer.
- **Détails du tirage** : tonalités, associations, contradictions et règles. Un clic sur une association l'éclaire sur le plateau.
- **Discussion** : posez vos questions complémentaires. Les nouvelles cartes tirées y sont signalées.
- **Tout recouvrir** (tirage du prénom) pose une carte sur chaque lettre.
- **Carte complémentaire** et **Recouvrir** ajoutent une carte sur l'emplacement sélectionné. Cliquez ensuite sur
  **Actualiser** pour en tenir compte.

Un clic sur une carte retournée l'agrandit.

## Installer l'IA locale

1. **Paramètres > IA locale > Télécharger Ollama**, puis installez-le.
2. De retour dans le logiciel, choisissez un modèle. Sa taille, sa licence et la mémoire nécessaire sont affichées avant
   le téléchargement, qui peut être interrompu puis repris.
3. Internet n'est plus nécessaire ensuite.

| Problème | Solution |
|---|---|
| « Mémoire insuffisante » | Choisissez un modèle plus léger, ou le mode *Processeur*. |
| Première réponse lente | Le modèle se charge. Augmentez la durée de maintien en mémoire. |
| Voyant gris « Règles locales » | Ollama est arrêté ou aucun modèle n'est installé : ouvrez *Paramètres > IA locale*. |

Les règles de vérification retirent toute phrase citant une carte absente du tirage, et vous en avertissent. Une IA peut
malgré tout se tromper : ses textes restent des pistes de réflexion.

## Vos données

Elles se trouvent dans `%LOCALAPPDATA%\MysticOracleAI`. **Paramètres > Données et vie privée** permet de désactiver
l'historique, de sauvegarder, de restaurer ou de tout supprimer. Les fichiers ne sont pas chiffrés : toute personne ayant
accès à votre session Windows peut les lire. La désinstallation demande si vous souhaitez aussi les effacer.

Les profils et les consultations contiennent votre date et votre pays de naissance. Les exports PDF et texte n'indiquent que
le nom et l'âge. Supprimer un profil n'efface pas les consultations déjà enregistrées.

## Mises à jour

**Paramètres > À propos > Rechercher une mise à jour** interroge GitHub à ce moment-là seulement, sans envoyer de donnée
personnelle. Si une version existe, le bouton ouvre sa page. Installez-la par-dessus l'ancienne : vos données sont conservées.

## Personnaliser

- **Bibliothèque > Modifier** : réécrivez les textes d'une carte. L'original reste récupérable.
- **Paramètres > Mes méthodes** : créez une disposition en faisant glisser les emplacements.
- **Bibliothèque > Importer** : ajoutez un jeu. Le format est décrit dans `BASE-DE-CONNAISSANCES.md`.

## Raccourcis

`F11` : plein écran. `Ctrl+N` : nouveau tirage. `Tab` : passer d'une commande à l'autre.

## À savoir

Les cartes n'annoncent rien de certain et ne remplacent ni un médecin, ni un juriste, ni un conseiller financier. Si une
question exprime une détresse, le logiciel n'interprète pas le tirage et indique des numéros d'aide.
