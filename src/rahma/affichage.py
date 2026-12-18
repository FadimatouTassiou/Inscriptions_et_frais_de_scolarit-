"""Fonctions d'affichage et de nettoyage du terminal pour Rahma.

Ce module formate des tableaux alignes, affiche la situation complete
d'un etudiant et garde le terminal propre entre les menus.
Aucun accent n'est utilise dans les messages affiches.
"""

import os
from datetime import date

import pandas as pd

from rahma.constantes import FORMAT_DATE_AFFICHAGE
from rahma.modeles import SituationInscription


def effacer_ecran() -> None:
    """Efface le terminal sous Windows (cls) et Linux/macOS (clear)."""
    commande = "cls" if os.name == "nt" else "clear"
    os.system(commande)


def afficher_banniere_bienvenue() -> None:
    """Affiche le message de bienvenue au lancement du programme."""
    print("==================================================")
    print("   Assalamu alaikum, bienvenue dans Rahma")
    print("   Gestion des inscriptions et frais de scolarite")
    print("==================================================")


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
    print(
        f"Inscription       : {ins.numero} du {ins.date_inscription.strftime(FORMAT_DATE_AFFICHAGE)}"
    )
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
