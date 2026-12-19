"""Exceptions metier propres a l'application Rahma.

Chaque exception porte un message simple en francais sans accent,
directement affichable a l'utilisateur final sans jargon technique.
"""


class RahmaError(Exception):
    """Exception de base pour toutes les erreurs metier de Rahma."""


class InscriptionDejaExistanteError(RahmaError):
    """Levee si un etudiant a deja une inscription pour cette annee."""


class EtudiantIntrouvableError(RahmaError):
    """Levee lorsqu'aucun etudiant ne correspond a la recherche."""


class FiliereIntrouvableError(RahmaError):
    """Levee lorsqu'une filiere demandee n'existe pas."""


class FiliereDejaExistanteError(RahmaError):
    """Levee lorsqu'une filiere avec le meme code existe deja."""


class MontantInvalideError(RahmaError):
    """Levee lorsqu'un montant de versement est nul, negatif ou invalide."""


class DateInvalideError(RahmaError):
    """Levee lorsqu'une date est incorrecte ou hors periode autorisee."""


class DepassementFraisError(RahmaError):
    """Levee si un versement depasse le reste a payer de l'inscription."""


class InscriptionSoldeeError(RahmaError):
    """Levee si on tente de modifier ou payer une inscription deja soldee."""


class FraisInvalideError(RahmaError):
    """Levee si les frais d'une filiere sortent des bornes autorisees."""


class AnneeInvalideError(RahmaError):
    """Levee si l'annee universitaire n'a pas le format ou l'ordre attendu."""


class TelephoneInvalideError(RahmaError):
    """Levee si le numero de telephone ne respecte pas le format attendu."""


class NomInvalideError(RahmaError):
    """Levee si un nom, prenom ou code/nom de filiere est invalide."""


class ModificationRefuseeError(RahmaError):
    """Levee si une regle de gestion interdit une modification."""


class FichierInvalideError(RahmaError):
    """Levee lorsqu'un fichier CSV, JSON ou image est introuvable ou invalide."""


class GenerationRecuError(RahmaError):
    """Levee si l'enregistrement d'un recu sur disque echoue."""


class AbandonSaisieError(RahmaError):
    """Levee apres trop d'echecs de saisie pour revenir au sous-menu."""


class VersementIntrouvableError(RahmaError):
    """Levee lorsqu'aucun versement ne correspond au numero demande."""


class StockageError(RahmaError):
    """Levee lorsqu'une erreur technique survient lors de l'acces aux donnees."""
