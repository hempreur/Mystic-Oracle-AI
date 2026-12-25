"""Point d'entrée de l'exécutable Windows."""

import sys

from mystic_oracle.application import lancer

sys.exit(lancer(sys.argv))
