"""Tests du stockage SQLite, de la fabrique et de l'isolation des bases temporaires."""

from datetime import date
from pathlib import Path

import pytest

from rahma.erreurs import RahmaError
from rahma.fabrique import creer_stockage, preparer_dossiers
from rahma.modeles import Etudiant, Filiere, Inscription, Sexe
from rahma.stockage_sqlite import StockageSQLite


def test_preparer_dossiers_et_fabrique_sqlite(tmp_path: Path) -> None:
    dossier_donnees, dossier_sorties = preparer_dossiers(racine=tmp_path)
    assert dossier_donnees.is_dir()
    assert dossier_sorties.is_dir()
    assert (dossier_sorties / "recus").is_dir()

    stockage = creer_stockage("sqlite", racine=tmp_path)
    try:
        assert (tmp_path / "donnees" / "rahma.db").exists()
        assert stockage.lister_filieres() == []
    finally:
        stockage.fermer()


def test_fabrique_type_inconnu_leve_rahma_error(tmp_path: Path) -> None:
    with pytest.raises(RahmaError):
        creer_stockage("oracle", racine=tmp_path)


def test_stockage_sqlite_cles_etrangeres_actives(tmp_path: Path) -> None:
    stockage = StockageSQLite(tmp_path / "fk.db")
    stockage.initialiser()
    try:
        ins_invalide = Inscription(
            numero="INS-000001",
            matricule="2026-9999",
            code_filiere="INFO",
            annee_universitaire="2026-2027",
            frais_dus=300_000,
            date_inscription=date(2026, 10, 15),
        )
        with pytest.raises(RahmaError):
            stockage.ajouter_inscription(ins_invalide)
    finally:
        stockage.fermer()


def test_stockage_sqlite_crud_de_base(tmp_path: Path) -> None:
    stockage = StockageSQLite(tmp_path / "crud.db")
    stockage.initialiser()
    try:
        fil = Filiere("INFO", "Informatique", 300_000, date_creation=date(2026, 9, 1))
        stockage.ajouter_filiere(fil)
        assert stockage.obtenir_filiere("info") is not None

        etu = Etudiant(
            "2026-0001",
            "Diallo",
            "Fatou",
            Sexe.FEMININ,
            date(2005, 5, 1),
            "+22790000001",
            aujourd_hui=date(2026, 10, 15),
        )
        stockage.ajouter_etudiant(etu)
        assert stockage.prochain_ordre_matricule(2026) == 2
        assert stockage.prochain_ordre_inscription() == 1
        assert stockage.prochain_ordre_versement() == 1
        assert stockage.prochain_ordre_recu() == 1
    finally:
        stockage.fermer()
