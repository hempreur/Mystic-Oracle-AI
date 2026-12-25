# Signer l'installateur

Sans signature, Windows affiche « Windows a protégé votre ordinateur ». La signature exige un certificat délivré à votre
nom, ou à celui d'une fondation : personne ne peut l'obtenir à votre place.

## Piste gratuite : SignPath Foundation

[SignPath Foundation](https://signpath.org/) signe gratuitement les logiciels libres. Il faut notamment :

1. ajouter au dépôt une **licence libre** reconnue par l'OSI (fichier `LICENSE`). Le dépôt n'en a pas : ce choix vous appartient,
   car il autorise d'autres personnes à réutiliser le code ;
2. déposer une demande sur leur site et attendre leur accord ;
3. relier leur service à GitHub Actions. L'éditeur affiché par Windows sera « SignPath Foundation ».

## Piste payante : certificat fourni en fichier .pfx

Les étapes sont déjà prêtes dans GitHub Actions. Dans *Settings > Secrets and variables > Actions*, créez :

| Secret | Contenu |
|---|---|
| `SIGNATURE_PFX` | le fichier `.pfx` encodé en base64 |
| `SIGNATURE_MOT_DE_PASSE` | son mot de passe |

L'exécutable et l'installateur seront alors signés à chaque compilation. Sans ces secrets, les étapes sont ignorées.
Beaucoup d'autorités livrent désormais la clé sur un support matériel ou dans leur service en ligne : vérifiez avant l'achat
que votre certificat s'utilise depuis GitHub Actions, car `installation/signer.ps1` ne gère que le format `.pfx`.

Même signé, un logiciel récent peut encore déclencher un avertissement tant qu'il a été peu téléchargé.

Ces étapes n'ont pas pu être essayées avec un vrai certificat.
