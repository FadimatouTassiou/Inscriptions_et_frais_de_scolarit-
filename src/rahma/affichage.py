"""Fonctions d'affichage et de nettoyage du terminal pour Rahma.

Ce module formate des tableaux alignes, affiche la situation complete
d'un etudiant et garde le terminal propre entre les menus.
Aucun accent n'est utilise dans les messages affiches.
"""

import importlib
import os
import sys
import time
from datetime import date

import pandas as pd

from rahma.constantes import FORMAT_DATE_AFFICHAGE
from rahma.modeles import SituationInscription

_TITRE_RAHMA: tuple[str, ...] = (
    "██████╗   █████╗  ██╗  ██╗ ███╗   ███╗  █████╗ ",
    "██╔══██╗ ██╔══██╗ ██║  ██║ ████╗ ████║ ██╔══██╗",
    "██████╔╝ ███████║ ███████║ ██╔████╔██║ ███████║",
    "██╔══██╗ ██╔══██║ ██╔══██║ ██║╚██╔╝██║ ██╔══██║",
    "██║  ██║ ██║  ██║ ██║  ██║ ██║ ╚═╝ ██║ ██║  ██║",
    "╚═╝  ╚═╝ ╚═╝  ╚═╝ ╚═╝  ╚═╝ ╚═╝     ╚═╝ ╚═╝  ╚═╝",
)
_TITRE_RAHMA_ASCII: tuple[str, ...] = (
    "#####    ###   #   #  #   #   ### ",
    "#   #   #   #  #   #  ## ##  #   #",
    "#####   #####  #####  # # #  #####",
    "#   #   #   #  #   #  #   #  #   #",
    "#   #   #   #  #   #  #   #  #   #",
)
_DEGRADE_BLOCS: tuple[int, ...] = (219, 212, 205, 198, 162, 125)
_DEGRADE_CONTOUR: tuple[int, ...] = (175, 168, 162, 126, 89, 53)
_RESET = "\033[0m"
_GRAS = "\033[1m"
_COULEUR_RAIL = 240
_COULEUR_OR = 220
_COULEUR_OR_DOUX = 179
_COULEUR_ROSE_CLAIR = 218
_COULEUR_FUCHSIA = 205
_COULEUR_PISTE = 238
_COULEUR_TEXTE_DOUX = 245


def _c(texte: str, code: int, actif: bool, gras: bool = False) -> str:
    """Applique une couleur ANSI 256 si la sortie est un terminal interactif."""
    if not actif:
        return texte
    prefixe = f"\033[1;38;5;{code}m" if gras else f"\033[38;5;{code}m"
    return f"{prefixe}{texte}{_RESET}"


def _peut_encoder_unicode() -> bool:
    """Verifie si le terminal accepte les caracteres graphiques Unicode."""
    encodage = sys.stdout.encoding or "utf-8"
    echantillon = "┌│└─╮╯█╗╔═║╝╚▲◆●━╸"
    try:
        echantillon.encode(encodage)
    except (LookupError, UnicodeEncodeError):
        return False
    return True


def _colorer_ligne_titre(ligne: str, code_bloc: int, code_contour: int) -> str:
    """Colore separement les blocs pleins et les contours double trait."""
    morceaux: list[str] = []
    for caractere in ligne:
        if caractere == "█":
            morceaux.append(f"\033[38;5;{code_bloc}m{caractere}")
        elif caractere != " ":
            morceaux.append(f"\033[38;5;{code_contour}m{caractere}")
        else:
            morceaux.append(" ")
    morceaux.append(_RESET)
    return "".join(morceaux)


def _afficher_etape_barre(
    libelle: str,
    duree: float,
    nb_pas: int,
    couleur_actif: bool,
    unicode_ok: bool,
) -> None:
    """Affiche une barre de progression animee (ou statique hors terminal)."""
    largeur_barre = 22
    rail = _c("│", _COULEUR_RAIL, couleur_actif) if unicode_ok else "|"
    car_plein = "━" if unicode_ok else "="
    car_pointe = "╸" if unicode_ok else ">"
    car_vide = "─" if unicode_ok else "-"
    libelle_fixe = libelle.ljust(30)

    if not couleur_actif:
        barre = car_plein * largeur_barre
        print(f"{rail}  {libelle_fixe}  {barre}  100%")
        return

    delai = duree / nb_pas
    for indice in range(1, nb_pas + 1):
        ratio = indice / nb_pas
        pourcent = int(ratio * 100)
        pleins = int(ratio * largeur_barre)
        if pleins >= largeur_barre:
            barre = _c(car_plein * largeur_barre, _COULEUR_FUCHSIA, True)
            texte_pct = _c("100%", _COULEUR_OR, True, gras=True)
        else:
            restants = largeur_barre - pleins - 1
            barre = (
                _c(car_plein * pleins, _COULEUR_FUCHSIA, True)
                + _c(car_pointe, _COULEUR_ROSE_CLAIR, True)
                + _c(car_vide * max(restants, 0), _COULEUR_PISTE, True)
            )
            texte_pct = _c(f"{pourcent:3d}%", _COULEUR_OR_DOUX, True)
        sys.stdout.write(f"\r{rail}  {libelle_fixe}  {barre}  {texte_pct}")
        sys.stdout.flush()
        time.sleep(delai)
    sys.stdout.write("\n")
    sys.stdout.flush()


def _vider_tampon_clavier() -> None:
    """Ignore les touches pressees par erreur pendant l'animation sous Windows."""
    if os.name != "nt" or not sys.stdin.isatty():
        return
    try:
        msvcrt = importlib.import_module("msvcrt")
    except ImportError:
        return
    kbhit = getattr(msvcrt, "kbhit", None)
    getwch = getattr(msvcrt, "getwch", None)
    if callable(kbhit) and callable(getwch):
        while kbhit():
            getwch()


def effacer_ecran() -> None:
    """Efface le terminal sous Windows (cls) et Linux/macOS (clear)."""
    commande = "cls" if os.name == "nt" else "clear"
    os.system(commande)


def afficher_banniere_bienvenue() -> None:
    """Affiche l'ecran de bienvenue style Laravel en degrade rose/fuchsia et or."""
    est_tty = sys.stdout.isatty()
    unicode_ok = _peut_encoder_unicode()
    if est_tty and os.name == "nt":
        # Active l'interpretation des sequences ANSI 256 dans le terminal Windows.
        os.system("")

    haut = "┌" if unicode_ok else "+"
    rail = "│" if unicode_ok else "|"
    bas = "└" if unicode_ok else "+"
    h = "─" if unicode_ok else "-"
    coin_hd = "╮" if unicode_ok else "+"
    coin_bd = "╯" if unicode_ok else "+"
    sym_triangle = "▲" if unicode_ok else "^"
    sym_losange = "◆" if unicode_ok else "*"
    sym_point = "●" if unicode_ok else "o"

    ligne_rail = _c(rail, _COULEUR_RAIL, est_tty)
    print(_c(haut, _COULEUR_RAIL, est_tty))

    # Titre en lettres blocs avec contour double trait, centre sur la banniere.
    largeur_banniere = 60
    if unicode_ok:
        marge_titre = " " * max((largeur_banniere - len(_TITRE_RAHMA[0])) // 2, 0)
        for indice, ligne in enumerate(_TITRE_RAHMA):
            if est_tty:
                corps = _colorer_ligne_titre(
                    ligne,
                    _DEGRADE_BLOCS[indice],
                    _DEGRADE_CONTOUR[indice],
                )
            else:
                corps = ligne
            print(f"{ligne_rail}  {marge_titre}{corps}")
    else:
        marge_titre = " " * max((largeur_banniere - len(_TITRE_RAHMA_ASCII[0])) // 2, 0)
        for ligne in _TITRE_RAHMA_ASCII:
            print(f"{ligne_rail}  {marge_titre}{ligne}")

    print(ligne_rail)
    print(
        f"{_c(sym_triangle, _COULEUR_OR, est_tty, gras=True)}  "
        f"{_c('Rahma v1.0 - Inscriptions et frais de scolarite', _COULEUR_OR, est_tty, gras=True)}"
    )
    print(ligne_rail)

    # Barres de progression animees (5,4 s au total, desactivees hors TTY).
    print(
        f"{_c(sym_losange, _COULEUR_FUCHSIA, est_tty, gras=True)}  "
        f"{_c('Preparation de votre espace de travail', _COULEUR_ROSE_CLAIR, est_tty, gras=True)}"
    )
    etapes: tuple[tuple[str, float, int], ...] = (
        ("Initialisation de l'interface", 1.6, 20),
        ("Chargement des donnees", 2.2, 24),
        ("Verification des regles", 1.6, 20),
    )
    for libelle, duree, nb_pas in etapes:
        _afficher_etape_barre(libelle, duree, nb_pas, est_tty, unicode_ok)

    print(ligne_rail)

    # Cadre arrondi final inspire de la zone de confirmation de Laravel CLI.
    largeur_interne = 60
    titre_cadre = "Bienvenue "
    trait_haut = h * (largeur_interne - len(titre_cadre) - 1)
    ligne1 = f"{sym_point} Assalamu alaikum, bienvenue dans Rahma"
    ligne2 = "  Gestion des inscriptions et frais de scolarite"
    ligne3 = "  Pret a demarrer votre session de travail."

    print(
        f"{_c(sym_losange, _COULEUR_FUCHSIA, est_tty)}  "
        f"{_c(titre_cadre, _COULEUR_OR, est_tty, gras=True)}"
        f"{_c(trait_haut + coin_hd, _COULEUR_RAIL, est_tty)}"
    )
    for texte, couleur, gras in (
        (ligne1, _COULEUR_ROSE_CLAIR, True),
        (ligne2, _COULEUR_OR, False),
        (ligne3, _COULEUR_TEXTE_DOUX, False),
    ):
        marge = " " * max(largeur_interne - len(texte) - 1, 0)
        if est_tty and texte.startswith(sym_point):
            corps_cadre = (
                _c(sym_point, _COULEUR_FUCHSIA, True, gras=True)
                + f"{_GRAS}\033[38;5;{couleur}m{texte[1:]}{_RESET}"
            )
        else:
            corps_cadre = _c(texte, couleur, est_tty, gras=gras)
        print(f"{ligne_rail}  {corps_cadre}{marge}{ligne_rail}")
    print(_c(bas + h * (largeur_interne + 1) + coin_bd, _COULEUR_RAIL, est_tty))
    if est_tty:
        _vider_tampon_clavier()


def afficher_au_revoir() -> None:
    """Affiche le message de sortie propre."""
    print("\nMerci d'avoir utilise Rahma. Barakallahu fikum. A la prochaine.")


def formater_montant(montant: int) -> str:
    """Formate un entier en FCFA avec espaces pour les milliers."""
    return f"{montant:,}".replace(",", " ") + " FCFA"


def afficher_entete_menu(titre: str, resume: str = "") -> None:
    """Affiche l'en-tete propre d'un menu ou sous-menu avec ses compteurs."""
    print("==================================================")
    print(f"  {titre}")
    if resume:
        print(f"  {resume}")
    print("==================================================")


def afficher_options(options: list[str]) -> None:
    """Affiche les options numerotees d'un menu."""
    for indice, libelle in enumerate(options, start=1):
        print(f"  {indice}. {libelle}")
    print()


def afficher_tableau(
    entetes: list[str],
    lignes: list[list[str]],
    titre: str = "",
) -> None:
    """Affiche un tableau texte proprement aligne."""
    if titre:
        print(f"\n--- {titre} ---")
    if not lignes:
        print("Aucun element a afficher.")
        return

    largeurs = [len(col) for col in entetes]
    for ligne in lignes:
        for indice, cellule in enumerate(ligne):
            if indice < len(largeurs):
                largeurs[indice] = max(largeurs[indice], len(str(cellule)))

    separateur = "+-" + "-+-".join("-" * larg for larg in largeurs) + "-+"
    ligne_entete = (
        "| "
        + " | ".join(entetes[i].ljust(largeurs[i]) for i in range(len(entetes)))
        + " |"
    )

    print(separateur)
    print(ligne_entete)
    print(separateur)
    for ligne in lignes:
        cellules = [
            str(ligne[i]).ljust(largeurs[i]) if i < len(ligne) else " " * largeurs[i]
            for i in range(len(entetes))
        ]
        print("| " + " | ".join(cellules) + " |")
    print(separateur)


def afficher_dataframe(df: pd.DataFrame, titre: str = "") -> None:
    """Affiche un DataFrame pandas sous forme de tableau texte lisible."""
    entetes = [str(col) for col in df.columns]
    lignes = [[str(valeur) for valeur in ligne] for ligne in df.itertuples(index=False)]
    afficher_tableau(entetes, lignes, titre=titre)


def afficher_situation(
    situation: SituationInscription,
    aujourd_hui: date | None = None,
) -> None:
    """Affiche la fiche complete d'un etudiant et de son inscription."""
    reference = aujourd_hui if aujourd_hui is not None else date.today()
    etu = situation.etudiant
    fil = situation.filiere
    ins = situation.inscription

    print("\n==================================================")
    print("          SITUATION COMPLETE DE L'ETUDIANT        ")
    print("==================================================")
    print(f"Matricule         : {etu.matricule}")
    print(f"Nom et prenom     : {etu.nom} {etu.prenom}")
    print(f"Sexe              : {etu.sexe.value}")
    print(
        "Date de naissance : "
        f"{etu.date_naissance.strftime(FORMAT_DATE_AFFICHAGE)} ({etu.age(reference)} ans)"
    )
    print(f"Telephone         : {etu.telephone}")
    print("--------------------------------------------------")
    print(f"Filiere           : {fil.code} - {fil.nom}")
    print(f"Annee             : {ins.annee_universitaire}")
    print(f"Inscription       : {ins.numero} du {ins.date_inscription.strftime(FORMAT_DATE_AFFICHAGE)}")
    print(f"Statut            : {ins.statut.value}")
    print(f"Frais dus         : {formater_montant(ins.frais_dus)}")
    print(f"Total verse       : {formater_montant(situation.total_verse)}")
    print(f"Reste a payer     : {formater_montant(situation.reste_a_payer)}")

    lignes_tranches: list[list[str]] = []
    for tr in situation.tranches:
        alerte = "Bientot" if tr.alerte_bientot else "-"
        lignes_tranches.append(
            [
                f"Tranche {tr.rang}",
                formater_montant(tr.seuil),
                tr.echeance.strftime(FORMAT_DATE_AFFICHAGE),
                tr.etat.value,
                alerte,
            ]
        )
    afficher_tableau(
        ["Tranche", "Seuil cumule", "Echeance", "Etat", "Alerte"],
        lignes_tranches,
        titre="Echeancier des 3 tranches",
    )

    lignes_versements: list[list[str]] = []
    for vers in situation.versements:
        lignes_versements.append(
            [
                vers.numero,
                vers.date_versement.strftime(FORMAT_DATE_AFFICHAGE),
                formater_montant(vers.montant),
                vers.mode_paiement.value,
                vers.numero_recu,
            ]
        )
    afficher_tableau(
        ["Numero", "Date", "Montant", "Mode", "Recu"],
        lignes_versements,
        titre="Historique des versements",
    )
