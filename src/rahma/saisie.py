"""Module unique de saisie controlee (seul fichier utilisant input()).

Chaque fonction verifie immediatement ce que tape l'utilisateur,
explique l'erreur avec un exemple concret, et redemande la meme question
jusqu'a NOMBRE_ESSAIS fois avant de revenir proprement au sous-menu.
"""

from collections.abc import Callable, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import TypeVar

from rahma.constantes import (
    FORMAT_DATE_AFFICHAGE,
    FRAIS_MAX,
    FRAIS_MIN,
    NOMBRE_ESSAIS,
)
from rahma.erreurs import (
    AbandonSaisieError,
    RahmaError,
)
from rahma.fichiers import resoudre_chemin_import
from rahma.modeles import (
    valider_code_filiere,
    valider_date_naissance,
    valider_nom_filiere,
    valider_nom_personne,
    valider_telephone,
)

T = TypeVar("T")


def _signaler_echec(essai: int, message: str, exemple: str) -> None:
    """Affiche l'erreur et l'exemple, ou leve AbandonSaisieError apres 3 echecs."""
    print(f"Erreur : {message} Exemple : {exemple}")
    if essai >= NOMBRE_ESSAIS:
        raise AbandonSaisieError(
            f"Trop d'essais invalides ({NOMBRE_ESSAIS}). Retour au sous-menu."
        )


def attendre_entree(message: str = "Appuyez sur Entree pour continuer...") -> None:
    """Met le programme en pause jusqu'a ce que l'utilisateur appuie sur Entree."""
    input(f"\n{message}")


def demander_choix_menu(nb_options: int, libelle: str = "Votre choix") -> int:
    """Demande un numero d'option entre 1 et nb_options (lettres refusees)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input(f"{libelle} (1-{nb_options}) : ").strip()
        if not brut or not all("0" <= c <= "9" for c in brut):
            _signaler_echec(
                essai,
                "Veuillez saisir uniquement un nombre de la liste.",
                f"1 (entre 1 et {nb_options})",
            )
            continue
        choix = int(brut)
        if not 1 <= choix <= nb_options:
            _signaler_echec(
                essai,
                f"Le choix doit etre compris entre 1 et {nb_options}.",
                "1",
            )
            continue
        return choix
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_oui_non(question: str) -> bool:
    """Pose une question fermee acceptant uniquement O (oui) ou N (non)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        reponse = input(f"{question} (O/N) : ").strip().upper()
        if reponse == "O":
            return True
        if reponse == "N":
            return False
        _signaler_echec(
            essai,
            "Repondez uniquement par O (oui) ou N (non).",
            "O",
        )
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_nom(libelle: str) -> str:
    """Demande un nom ou prenom valide (sans chiffres)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input(f"{libelle} : ")
        try:
            return valider_nom_personne(brut, libelle)
        except RahmaError as erreur:
            _signaler_echec(essai, str(erreur), "Diallo")
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_telephone() -> str:
    """Demande un numero de telephone valide (chiffres et '+' initial permis)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input("Telephone : ")
        try:
            return valider_telephone(brut)
        except RahmaError as erreur:
            _signaler_echec(essai, str(erreur), "+22790000001")
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_code_filiere() -> str:
    """Demande un code de filiere (2 a 10 caracteres alphanumeriques)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input("Code de la filiere : ")
        try:
            return valider_code_filiere(brut)
        except RahmaError as erreur:
            _signaler_echec(essai, str(erreur), "INFO")
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_nom_filiere() -> str:
    """Demande le nom complet d'une filiere."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input("Nom de la filiere : ")
        try:
            return valider_nom_filiere(brut)
        except RahmaError as erreur:
            _signaler_echec(essai, str(erreur), "Informatique de Gestion")
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_description_facultative(
    libelle: str = "Description (facultative, Entree pour ignorer)",
) -> str:
    """Demande une description facultative : appuyer sur Entree est toujours accepte."""
    brut = input(f"{libelle} : ")
    return " ".join(brut.strip().split()) if brut else ""


def demander_montant(
    libelle: str = "Montant en FCFA",
    minimum: int = FRAIS_MIN,
    maximum: int = FRAIS_MAX,
) -> int:
    """Demande un montant entier en FCFA (espaces toleres, exemple : 150 000)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input(f"{libelle} : ").strip().replace(" ", "")
        if not brut or not all("0" <= c <= "9" for c in brut):
            _signaler_echec(
                essai,
                "Saisissez un nombre entier positif sans virgule.",
                "150 000",
            )
            continue
        valeur = int(brut)
        if not minimum <= valeur <= maximum:
            _signaler_echec(
                essai,
                f"Le montant doit etre compris entre {minimum} et {maximum} FCFA.",
                str(minimum),
            )
            continue
        return valeur
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_date(
    libelle: str,
    defaut_aujourd_hui: bool = False,
    aujourd_hui: date | None = None,
) -> date:
    """Demande une date reelle au format JJ/MM/AAAA."""
    reference = aujourd_hui if aujourd_hui is not None else date.today()
    indication = " (Entree = aujourd'hui)" if defaut_aujourd_hui else ""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input(f"{libelle} [JJ/MM/AAAA]{indication} : ").strip()
        if not brut and defaut_aujourd_hui:
            return reference
        try:
            return datetime.strptime(brut, FORMAT_DATE_AFFICHAGE).date()
        except ValueError:
            _signaler_echec(
                essai,
                "Date invalide ou format incorrect (JJ/MM/AAAA requis).",
                reference.strftime(FORMAT_DATE_AFFICHAGE),
            )
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_date_naissance(aujourd_hui: date | None = None) -> date:
    """Demande une date de naissance conforme a la regle R13."""
    reference = aujourd_hui if aujourd_hui is not None else date.today()
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input("Date de naissance [JJ/MM/AAAA] : ").strip()
        try:
            date_naiss = datetime.strptime(brut, FORMAT_DATE_AFFICHAGE).date()
        except ValueError:
            _signaler_echec(
                essai,
                "Date invalide ou format incorrect (JJ/MM/AAAA requis).",
                "15/05/2004",
            )
            continue
        try:
            return valider_date_naissance(date_naiss, reference)
        except RahmaError as erreur:
            _signaler_echec(essai, str(erreur), "15/05/2004")
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_choix_liste(
    titre: str,
    elements: Sequence[T],
    formater: Callable[[T], str],
) -> T:
    """Affiche une liste numerotee et fait choisir un element par son numero."""
    if not elements:
        raise RahmaError("Aucun element disponible dans cette liste.")
    print(f"\n{titre}")
    for indice, element in enumerate(elements, start=1):
        print(f"  {indice}. {formater(element)}")
    choix = demander_choix_menu(len(elements), "Choisissez un numero")
    return elements[choix - 1]


def demander_texte_non_vide(libelle: str, exemple: str = "Diallo") -> str:
    """Demande un texte non vide (utilise pour la recherche)."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input(f"{libelle} : ").strip()
        if brut:
            return brut
        _signaler_echec(essai, "La saisie ne peut pas etre vide.", exemple)
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_bornes_entiers(
    libelle_min: str,
    libelle_max: str,
    minimum: int,
    maximum: int,
) -> tuple[int, int]:
    """Demande deux entiers (min <= max) pour un filtre."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        borne_min = demander_montant(libelle_min, minimum=minimum, maximum=maximum)
        borne_max = demander_montant(libelle_max, minimum=minimum, maximum=maximum)
        if borne_min <= borne_max:
            return borne_min, borne_max
        _signaler_echec(
            essai,
            "La borne minimale doit etre inferieure ou egale a la borne maximale.",
            f"{minimum} puis {maximum}",
        )
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_bornes_dates(
    libelle_debut: str,
    libelle_fin: str,
) -> tuple[date, date]:
    """Demande deux dates (debut <= fin) pour un filtre."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        debut = demander_date(libelle_debut)
        fin = demander_date(libelle_fin)
        if debut <= fin:
            return debut, fin
        _signaler_echec(
            essai,
            "La date de debut doit etre anterieure ou egale a la date de fin.",
            "01/01/2025 puis 31/12/2025",
        )
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_nom_fichier(
    libelle: str,
    nom_defaut: str,
    extension: str,
    dossier_destination: Path,
) -> Path:
    """Demande un nom de fichier valide, ajoute l'extension et confirme l'ecrasement."""
    ext = extension if extension.startswith(".") else f".{extension}"
    dossier_destination.mkdir(parents=True, exist_ok=True)

    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input(f"{libelle} (Entree = {nom_defaut}) : ").strip()
        nom = brut if brut else nom_defaut
        if "/" in nom or "\\" in nom or ".." in nom:
            _signaler_echec(
                essai,
                "Saisissez uniquement un nom de fichier sans dossier.",
                nom_defaut,
            )
            continue
        if not nom.lower().endswith(ext.lower()):
            nom = nom + ext
        radical = nom[: -len(ext)]
        if not radical or not all(
            (c.isascii() and c.isalnum()) or c in {"-", "_"} for c in radical
        ):
            _signaler_echec(
                essai,
                "Nom de fichier invalide : utilisez uniquement lettres, chiffres, '-' et '_'.",
                nom_defaut,
            )
            continue
        cible = dossier_destination / nom
        if cible.exists():
            print(f"Attention : le fichier '{cible}' existe deja.")
            if not demander_oui_non("Voulez-vous le remplacer ?"):
                if essai >= NOMBRE_ESSAIS:
                    raise AbandonSaisieError("Export annule.")
                continue
        return cible
    raise AbandonSaisieError("Retour au sous-menu.")


def demander_chemin_import(dossier_donnees: Path) -> Path:
    """Demande le chemin d'un fichier CSV a importer et le resout."""
    for essai in range(1, NOMBRE_ESSAIS + 1):
        brut = input("Nom ou chemin du fichier CSV : ")
        try:
            return resoudre_chemin_import(brut, dossier_donnees)
        except RahmaError as erreur:
            _signaler_echec(essai, str(erreur), "donnees/etudiants.csv")
    raise AbandonSaisieError("Retour au sous-menu.")
