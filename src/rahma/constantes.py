"""Regroupe toutes les constantes de reglage de l'application Rahma.

Aucune donnee metier (ni filiere, ni etudiant, ni annee) n'est ecrite ici.
Toutes les regles configurables sont centralisees dans ce module.
"""

# Mois de debut de l'annee universitaire (10 = octobre).
MOIS_DEBUT_ANNEE: int = 10

# Nombre de tranches de paiement et duree en mois entre deux tranches.
NOMBRE_TRANCHES: int = 3
MOIS_PAR_TRANCHE: int = 3

# Nombre de jours avant echeance pour afficher une alerte "bientot".
JOURS_ALERTE: int = 15

# Bornes autorisees pour les frais d'une filiere (en FCFA entiers).
FRAIS_MIN: int = 1000
FRAIS_MAX: int = 10_000_000

# Bornes d'age realistes pour un etudiant a la date d'evaluation.
AGE_MIN: int = 15
AGE_MAX: int = 70

# Nombre maximal d'essais avant de revenir au sous-menu en cours.
NOMBRE_ESSAIS: int = 3

# Noms des dossiers de donnees et de sorties.
DOSSIER_DONNEES: str = "donnees"
DOSSIER_SORTIES: str = "sorties"
DOSSIER_RECUS: str = "recus"

# Noms de fichiers par defaut.
NOM_BASE_SQLITE: str = "rahma.db"
NOM_FICHIER_LOG: str = "rahma.log"
NOM_GRAPHIQUE_DEFAUT: str = "versements_cumules.png"

# Formats automatiques des identifiants (modifiables ici).
FORMAT_MATRICULE: str = "{annee}-{ordre:04d}"
FORMAT_INSCRIPTION: str = "INS-{ordre:06d}"
FORMAT_VERSEMENT: str = "VER-{ordre:06d}"
FORMAT_RECU: str = "REC-{ordre:06d}"

# Formats de dates pour l'affichage utilisateur et le stockage ISO.
FORMAT_DATE_AFFICHAGE: str = "%d/%m/%Y"
FORMAT_DATE_ISO: str = "%Y-%m-%d"

# Longueurs autorisees pour la validation des textes saisis.
LONGUEUR_NOM_MIN: int = 2
LONGUEUR_NOM_MAX: int = 50
LONGUEUR_TEL_MIN: int = 8
LONGUEUR_TEL_MAX: int = 15
LONGUEUR_CODE_FILIERE_MIN: int = 2
LONGUEUR_CODE_FILIERE_MAX: int = 10
LONGUEUR_NOM_FILIERE_MIN: int = 3
LONGUEUR_NOM_FILIERE_MAX: int = 60

# Reglages du graphique Matplotlib (10x6 pouces, 150 DPI).
LARGEUR_GRAPHIQUE: int = 10
HAUTEUR_GRAPHIQUE: int = 6
DPI_GRAPHIQUE: int = 150

# Noms abreges des mois en francais (sans accents) pour l'axe du graphique.
MOIS_FR_ABREGES: tuple[str, ...] = (
    "Jan",
    "Fev",
    "Mar",
    "Avr",
    "Mai",
    "Jun",
    "Jul",
    "Aou",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
