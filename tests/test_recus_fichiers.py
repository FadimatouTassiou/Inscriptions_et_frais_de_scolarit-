"""Tests des recus de versement, imports CSV (avec lignes fautives) et exports."""

import csv
import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from rahma.erreurs import FichierInvalideError
from rahma.fichiers import (
    exporter_bilan_filieres_csv,
    exporter_fiche_etudiant_json,
    exporter_tranches_retard_csv,
    importer_etudiants_csv,
    importer_filieres_csv,
    importer_inscriptions_csv,
    importer_versements_csv,
)
from rahma.modeles import ModePaiement, Sexe
from rahma.recus import enregistrer_recu, reimprimer_recu
from rahma.service import ServiceRahma
from rahma.stockage_sqlite import StockageSQLite

JOUR = date(2026, 10, 15)


def _creer_service(tmp_path: Path) -> ServiceRahma:
    stockage = StockageSQLite(tmp_path / "recus_fichiers.db")
    stockage.initialiser()
    return ServiceRahma(stockage)


def test_recu_cree_et_reimprime(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
        etu = service.ajouter_etudiant(
            "Diallo",
            "Fatou",
            Sexe.FEMININ,
            date(2005, 4, 12),
            "+22790000001",
            aujourd_hui=JOUR,
        )
        ins = service.inscrire_etudiant(
            etu.matricule, "INFO", "2026-2027", aujourd_hui=JOUR
        )
        vers, reglees, sit = service.enregistrer_versement(
            ins.numero,
            100_000,
            ModePaiement.WAVE,
            aujourd_hui=JOUR,
        )
        dossier_sorties = tmp_path / "sorties"
        chemin = enregistrer_recu(sit, vers, dossier_sorties, reglees)
        assert chemin.exists()
        contenu = chemin.read_text(encoding="utf-8")
        assert vers.numero_recu in contenu
        assert etu.matricule in contenu
        assert "Tranche 1" in contenu

        texte, chemin_reimp = reimprimer_recu(
            service,
            vers.numero,
            dossier_sorties=dossier_sorties,
            aujourd_hui=JOUR,
        )
        assert vers.numero_recu in texte
        assert chemin_reimp is not None and chemin_reimp.exists()
    finally:
        service.stockage.fermer()


def test_import_csv_lignes_fautives_et_matricule_auto(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        csv_filieres = tmp_path / "filieres.csv"
        csv_filieres.write_text(
            "code,nom,frais,description\n"
            "INFO,Informatique,300000,Description ok\n"
            "BAD,Filiere invalide,500,Frais trop bas\n",
            encoding="utf-8",
        )
        rap_fil = importer_filieres_csv(service, csv_filieres, aujourd_hui=JOUR)
        assert rap_fil.nb_reussis == 1
        assert rap_fil.nb_ignores == 1
        assert rap_fil.erreurs[0][0] == 3

        csv_etudiants = tmp_path / "etudiants.csv"
        csv_etudiants.write_text(
            "matricule;nom;prenom;sexe;date_naissance;telephone\n"
            ";Diallo;Fatou;FEMININ;12/04/2005;+22790000001\n"
            "2024-0099;Moussa;Ibrahim;MASCULIN;10/01/2003;+22790000002\n"
            ";Ali2;Test;MASCULIN;10/01/2003;+22790000003\n",
            encoding="utf-8-sig",
        )
        rap_etu = importer_etudiants_csv(service, csv_etudiants, aujourd_hui=JOUR)
        assert rap_etu.nb_reussis == 2
        assert rap_etu.nb_ignores == 1
        assert rap_etu.erreurs[0][0] == 4

        csv_inscr = tmp_path / "inscriptions.csv"
        csv_inscr.write_text(
            "numero;matricule;code_filiere;annee_universitaire;date_inscription\n"
            "INS-000001;2024-0099;INFO;2024-2025;10/10/2024\n"
            "INS-000002;2024-9999;INFO;2024-2025;10/10/2024\n",
            encoding="utf-8",
        )
        rap_ins = importer_inscriptions_csv(service, csv_inscr, aujourd_hui=JOUR)
        assert rap_ins.nb_reussis == 1
        assert rap_ins.nb_ignores == 1
        assert rap_ins.erreurs[0][0] == 3

        csv_vers = tmp_path / "versements.csv"
        csv_vers.write_text(
            "numero;numero_inscription;montant;date_versement;mode_paiement\n"
            "VER-000001;INS-000001;100000;15/10/2024;ESPECES\n"
            "VER-000002;INS-000001;500000;15/10/2024;WAVE\n",
            encoding="utf-8",
        )
        rap_ver = importer_versements_csv(service, csv_vers, aujourd_hui=JOUR)
        assert rap_ver.nb_reussis == 1
        assert rap_ver.nb_ignores == 1
        assert rap_ver.erreurs[0][0] == 3
    finally:
        service.stockage.fermer()


def test_import_fichier_inexistant_leve_erreur(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        with pytest.raises(FichierInvalideError):
            importer_filieres_csv(service, tmp_path / "absent.csv", aujourd_hui=JOUR)
    finally:
        service.stockage.fermer()


def test_exports_json_et_csv_relisibles(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
        etu = service.ajouter_etudiant(
            "Diallo",
            "Fatou",
            Sexe.FEMININ,
            date(2005, 4, 12),
            "+22790000001",
            aujourd_hui=JOUR,
        )
        service.inscrire_etudiant(
            etu.matricule,
            "INFO",
            "2024-2025",
            date_inscription=date(2024, 10, 10),
            mode_historique=True,
            aujourd_hui=JOUR,
        )

        # Export JSON fiche etudiant
        chemin_json = tmp_path / "fiche.json"
        situations = service.obtenir_situations_etudiant(
            etu.matricule, aujourd_hui=JOUR
        )
        exporter_fiche_etudiant_json(etu, situations, chemin_json, aujourd_hui=JOUR)
        assert chemin_json.exists()
        contenu_json = json.loads(chemin_json.read_text(encoding="utf-8"))
        assert contenu_json["etudiant"]["matricule"] == etu.matricule
        assert len(contenu_json["inscriptions"]) == 1

        # Export CSV bilan par filiere
        bilan = pd.DataFrame(
            [
                {
                    "code_filiere": "INFO",
                    "nom_filiere": "Informatique",
                    "nb_inscrits": 1,
                    "montant_du": 300_000,
                    "montant_percu": 0,
                    "montant_restant": 300_000,
                }
            ]
        )
        chemin_bilan = tmp_path / "bilan.csv"
        exporter_bilan_filieres_csv(bilan, chemin_bilan)
        assert chemin_bilan.exists()
        with chemin_bilan.open("r", encoding="utf-8-sig", newline="") as f:
            lignes = list(csv.DictReader(f, delimiter=";"))
        assert len(lignes) == 1
        assert lignes[0]["code_filiere"] == "INFO"

        # Export CSV tranches en retard
        retards = service.lister_tranches_en_retard(aujourd_hui=JOUR)
        chemin_retards = tmp_path / "retards.csv"
        exporter_tranches_retard_csv(retards, chemin_retards)
        assert chemin_retards.exists()
        with chemin_retards.open("r", encoding="utf-8-sig", newline="") as f:
            lignes_ret = list(csv.DictReader(f, delimiter=";"))
        assert len(lignes_ret) == 3
        assert lignes_ret[0]["matricule"] == etu.matricule
    finally:
        service.stockage.fermer()
