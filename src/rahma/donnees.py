"""Script de generation de donnees de demonstration fictives (rahma-donnees).

Fabrique 4 fichiers CSV dans donnees/ avec des filieres, etudiants,
inscriptions et versements entierement fictifs sur au moins 4 annees
universitaires et plus de 12 mois, prets a etre importes depuis le menu.
"""

import csv
import sys
from datetime import date, timedelta
from pathlib import Path

from rahma.constantes import DOSSIER_DONNEES, FORMAT_DATE_AFFICHAGE
from rahma.echeances import ajouter_mois, annee_universitaire_en_cours

# Donnees purement fictives (aucune personne ni numero reel).
FILIERES_DEMO: list[list[str]] = [
    [
        "INFO",
        "Informatique de Gestion",
        "450000",
        "Developpement et systemes",
        "2022-09-01",
    ],
    [
        "GEST",
        "Gestion des Entreprises",
        "360000",
        "Comptabilite et management",
        "2022-09-01",
    ],
    ["DROIT", "Droit des Affaires", "390000", "Droit prive et fiscalite", "2023-09-01"],
    ["GENIE", "Genie Civil", "540000", "Batiment et travaux publics", "2023-09-01"],
]

NOMS_FICTIFS: list[tuple[str, str, str]] = [
    ("Demo", "Amina", "FEMININ"),
    ("Exemple", "Moussa", "MASCULIN"),
    ("Fictif", "Mariama", "FEMININ"),
    ("Testeur", "Ibrahim", "MASCULIN"),
    ("Modele", "Balkissa", "FEMININ"),
    ("Echantillon", "Oumarou", "MASCULIN"),
    ("Simule", "Ramatou", "FEMININ"),
    ("Bac", "Abdoulaye", "MASCULIN"),
    ("Alpha", "Hawa", "FEMININ"),
    ("Beta", "Issaka", "MASCULIN"),
    ("Gamma", "Zainabou", "FEMININ"),
    ("Delta", "Boubacar", "MASCULIN"),
    ("Epsilon", "Fati", "FEMININ"),
    ("Zeta", "Amadou", "MASCULIN"),
    ("Eta", "Salamatu", "FEMININ"),
    ("Theta", "Harouna", "MASCULIN"),
    ("Iota", "Nadia", "FEMININ"),
    ("Kappa", "Souleymane", "MASCULIN"),
    ("Lambda", "Aichatou", "FEMININ"),
    ("Sigma", "Mahamadou", "MASCULIN"),
    ("Omega", "Kadiatou", "FEMININ"),
    ("Kilo", "Yacouba", "MASCULIN"),
    ("Mega", "Rahimatou", "FEMININ"),
    ("Giga", "Salifou", "MASCULIN"),
    ("Tera", "Hadiza", "FEMININ"),
    ("Peta", "Hamidou", "MASCULIN"),
    ("Exa", "Safiatou", "FEMININ"),
    ("Nano", "Garba", "MASCULIN"),
    ("Micro", "Djamila", "FEMININ"),
    ("Pico", "Aliou", "MASCULIN"),
    ("Femto", "Halima", "FEMININ"),
    ("Atto", "Idrissa", "MASCULIN"),
]


def generer_csv_demonstration(
    dossier_donnees: Path,
    aujourd_hui: date | None = None,
) -> dict[str, Path]:
    """Cree les 4 fichiers CSV fictifs dans le dossier indique."""
    reference = aujourd_hui if aujourd_hui is not None else date.today()
    dossier_donnees.mkdir(parents=True, exist_ok=True)

    annee_courante = annee_universitaire_en_cours(reference)
    debut_courant = int(annee_courante.split("-")[0])
    annees_univ = [
        f"{debut_courant - 3}-{debut_courant - 2}",
        f"{debut_courant - 2}-{debut_courant - 1}",
        f"{debut_courant - 1}-{debut_courant}",
        f"{debut_courant}-{debut_courant + 1}",
    ]

    chemin_filieres = dossier_donnees / "filieres.csv"
    with chemin_filieres.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(["code", "nom", "frais", "description", "date_creation"])
        ecrivain.writerows(FILIERES_DEMO)

    chemin_etudiants = dossier_donnees / "etudiants.csv"
    lignes_etudiants: list[list[str]] = []
    for indice, (nom, prenom, sexe) in enumerate(NOMS_FICTIFS, start=1):
        annee_arrivee = (debut_courant - 3) + ((indice - 1) // 8)
        matricule = f"{annee_arrivee}-{indice:04d}"
        annee_naiss = (reference.year - 24) + (indice % 5)
        mois_naiss = 1 + (indice % 12)
        jour_naiss = 1 + (indice % 25)
        date_naiss = f"{jour_naiss:02d}/{mois_naiss:02d}/{annee_naiss}"
        telephone = f"+2279000{indice:04d}"
        lignes_etudiants.append([matricule, nom, prenom, sexe, date_naiss, telephone])

    with chemin_etudiants.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(
            ["matricule", "nom", "prenom", "sexe", "date_naissance", "telephone"]
        )
        ecrivain.writerows(lignes_etudiants)

    codes_fil = ["INFO", "GEST", "DROIT", "GENIE"]
    frais_fil = {"INFO": 450000, "GEST": 360000, "DROIT": 390000, "GENIE": 540000}

    chemin_inscriptions = dossier_donnees / "inscriptions.csv"
    lignes_inscriptions: list[list[str]] = []
    inscriptions_meta: list[tuple[str, str, int, date]] = []

    compteur_ins = 1
    for idx_etu, ligne_etu in enumerate(lignes_etudiants):
        matricule = ligne_etu[0]
        annee_u = annees_univ[idx_etu % len(annees_univ)]
        annee_debut = int(annee_u.split("-")[0])
        code_f = codes_fil[idx_etu % len(codes_fil)]
        mois_ins = 10 + (idx_etu % 3)
        date_ins = min(date(annee_debut, mois_ins, 10), reference)
        num_ins = f"INS-{compteur_ins:06d}"
        lignes_inscriptions.append(
            [
                num_ins,
                matricule,
                code_f,
                annee_u,
                date_ins.strftime(FORMAT_DATE_AFFICHAGE),
            ]
        )
        inscriptions_meta.append((num_ins, code_f, frais_fil[code_f], date_ins))
        compteur_ins += 1

    with chemin_inscriptions.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(
            [
                "numero",
                "matricule",
                "code_filiere",
                "annee_universitaire",
                "date_inscription",
            ]
        )
        ecrivain.writerows(lignes_inscriptions)

    # Versements repartis sur plus de 12 mois avec cas soldes, valides, en attente et retards.
    modes = ["ESPECES", "WAVE", "ORANGE_MONEY", "VIREMENT"]
    chemin_versements = dossier_donnees / "versements.csv"
    lignes_versements: list[list[str]] = []
    compteur_ver = 1

    for idx, (num_ins, _code_f, frais, date_ins) in enumerate(inscriptions_meta):
        profil = idx % 4
        mode = modes[idx % len(modes)]
        paiements: list[tuple[int, date]] = []

        if profil == 0:
            p1 = frais // 3
            p2 = frais // 3
            p3 = frais - p1 - p2
            d1 = min(date_ins + timedelta(days=5), reference)
            d2 = min(ajouter_mois(date_ins, 3), reference)
            d3 = min(ajouter_mois(date_ins, 6), reference)
            if d3 > d2 > d1:
                paiements = [(p1, d1), (p2, d2), (p3, d3)]
            else:
                paiements = [(frais, d1)]
        elif profil == 1:
            p1 = frais // 3
            d1 = min(date_ins + timedelta(days=7), reference)
            paiements = [(p1, d1)]
        elif profil == 2:
            acompte = max(10000, frais // 6)
            d1 = min(date_ins + timedelta(days=10), reference)
            paiements = [(acompte, d1)]

        for montant, date_v in paiements:
            num_ver = f"VER-{compteur_ver:06d}"
            num_recu = f"REC-{compteur_ver:06d}"
            lignes_versements.append(
                [
                    num_ver,
                    num_ins,
                    str(montant),
                    date_v.strftime(FORMAT_DATE_AFFICHAGE),
                    mode,
                    num_recu,
                ]
            )
            compteur_ver += 1

    with chemin_versements.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(
            [
                "numero",
                "numero_inscription",
                "montant",
                "date_versement",
                "mode_paiement",
                "numero_recu",
            ]
        )
        ecrivain.writerows(lignes_versements)

    return {
        "filieres": chemin_filieres,
        "etudiants": chemin_etudiants,
        "inscriptions": chemin_inscriptions,
        "versements": chemin_versements,
    }


def main() -> int:
    """Point d'entree du script rahma-donnees."""
    chemins = generer_csv_demonstration(Path(DOSSIER_DONNEES))
    print("Fichiers de demonstration crees dans donnees/ :")
    for nom, chemin in chemins.items():
        print(f"  - {nom} : {chemin.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
