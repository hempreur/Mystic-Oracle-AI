# Base de connaissances

## Méthode

Les noms, numéros et mots-clés des 61 lames ont été recoupés entre plusieurs sites publics (liste dans
`mystic_oracle/data/sources.json` et dans *Paramètres > À propos*). Les textes d'interprétation par domaine, les symboles et
les conseils sont des **rédactions originales** construites à partir de ces mots-clés.

## Ce qui n'a pas pu être vérifié

*Le Grand Livre de l'Oracle Gé* de Gérard Barbier n'a pas été consulté. Restent donc à confirmer avec l'ouvrage :

| Sujet | Ce que fait le logiciel |
|---|---|
| Calcul du nombre de cartes (numérologique, chiffre cosmique) | Réduction usuelle entre 1 et 9, en gardant 11 et 22. Présenté comme une adaptation. |
| Rôle des emplacements (seize, numérologique, cosmique, personnalité, prénom) | Aucun rôle n'est inventé : lecture d'ensemble. |
| Pyramide à quinze cartes | Aucune source trouvée : adaptation de la grande pyramide, signalée comme personnalisée. |
| Recouvrement | Aucune règle complète trouvée : possibilité proposée comme personnalisée. |
| Associations | 41 documentées ; 32 créées pour le logiciel, signalées une à une. |

## Profil de la personne

Les liens entre le profil et les cartes sont des règles **créées pour ce logiciel**, absentes des sources : lame portant le
numéro du chemin de vie, saison de naissance (hémisphère Nord), tranche d'âge des lames 45 à 52, thèmes d'origine (lames 4, 5,
10, 51, 52, 54 et 61). Le signe solaire suit les dates usuelles, qui varient d'un jour selon les années. L'année personnelle
suit la réduction numérologique courante. Le pays sert seulement à évoquer les origines : aucun trait n'en est déduit.

## Désaccords entre les sources

Ils figurent sur la fiche de chaque carte concernée. Les principaux : « Route » ou « Roue » (16), « Hôpital » ou « Clé du
destin » (35), indépendance ou infidélité (57), et surtout **La Croix** (58), parfois lue comme un décès. Le logiciel y voit
une fin au sens large et n'annonce ni décès, ni grossesse, ni maladie.

Huit lames changent de sens à l'envers : 8, 12, 16, 18, 28, 35, 39 et 44.

## Votre maquette

Les cartes visibles sur l'image de départ (17 La Réussite, 5 La Stabilité, 36 L'Amour, 53 Le Chemin, 9 La Passion) ne
correspondent pas aux lames des sources : 17 est L'Étoile, 5 Les Tours, 36 Le Cœur Partagé, 53 La Flûte Brisée et
9 L'Escargot. La numérotation documentée a été suivie.

## Modifier sans recompiler

- `data/decks/oracle61/deck.json` : cartes. `associations.json` : associations et effets de voisinage.
- `data/tirages.json` : méthodes. `data/modeles_ia.json` : modèles proposés.
- Dans l'application installée, ces fichiers sont sous `_internal\mystic_oracle\data`. Une mise à jour les remplace : préférez
  l'éditeur intégré, qui écrit dans `%LOCALAPPDATA%\MysticOracleAI\personnalisation.json`.
- Associations personnelles : dans ce dernier fichier, ajoutez
  `{"oracle61": {"associations": [{"cartes": [1, 2], "tonalite": "favorable", "texte": "…", "statut": "personnalisee"}]}}`.

## Importer un jeu

Une archive `.zip` contenant à sa racine `deck.json`, et les images PNG, JPG ou WebP :

```json
{"id": "mon-jeu", "nom": "Mon jeu", "dos": "dos.png",
 "cartes": [{"numero": 1, "nom": "La Lune", "illustration": "cartes/01.png", "polarite": 0,
             "mots_cles": ["rêve"], "significations": {"positif": "…", "defavorable": "…", "neutre": "…"},
             "interpretations": {"general": "…", "sentiments": "…"}}]}
```

Seuls `id`, `nom`, `numero` et le nom de chaque carte sont obligatoires. Un texte absent est signalé comme manquant. La
`polarite` va de -2 (difficile) à 2 (favorable). **Exporter** le jeu intégré donne un modèle complet. N'importez que des
images dont vous avez les droits.
