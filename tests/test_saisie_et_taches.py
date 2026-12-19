"""Tests de saisie controlee, tache automatique retards et donnees de demo."""

from datetime import date
from pathlib import Path

import pytest

from rahma.donnees import generer_csv_demonstration
from rahma.erreurs import AbandonSaisieError
from rahma.fichiers import (
    importer_etudiants_csv,
    importer_filieres_csv,
    importer_inscriptions_csv,
    importer_versements_csv,
)
from rahma.modeles import ModePaiement, Sexe
from rahma.retards import main as retards_main
from rahma.saisie import (
    demander_bornes_entiers,
    demander_choix_liste,
    demander_choix_menu,
    demander_description_facultative,
    demander_nom,
    demander_oui_non,
    demander_telephone,
)
from rahma.service import ServiceRahma
from rahma.stockage_sqlite import StockageSQLite

JOUR = date(2026, 12, 13)


def test_saisie_nom_avec_chiffres_et_telephone_avec_lettres(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reponses_nom = iter(["Fatou2", "diallo fatou"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(reponses_nom))
    assert demander_nom("Nom") == "Diallo Fatou"

    reponses_tel = iter(["abc12345", "+227 90.00.00.01"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(reponses_tel))
    assert demander_telephone() == "+22790000001"


def test_saisie_description_facultative_et_mode_paiement_invalide(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("builtins.input", lambda _prompt="": "")
    assert demander_description_facultative() == ""

    reponses_mode = iter(["abc", "99", "2"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(reponses_mode))
    choisi = demander_choix_liste(
        "Mode :",
        list(ModePaiement),
        lambda m: m.value,
    )
    assert choisi == ModePaiement.WAVE


def test_saisie_bornes_inversees_oui_non_et_abandon(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reponses_bornes = iter(["30", "20", "18", "25"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(reponses_bornes))
    assert demander_bornes_entiers("Min", "Max", 15, 70) == (18, 25)

    reponses_oui = iter(["X", "o"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(reponses_oui))
    assert demander_oui_non("Confirmer ?") is True

    reponses_echec = iter(["a", "b", "c"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(reponses_echec))
    with pytest.raises(AbandonSaisieError):
        demander_choix_menu(3)


def test_tache_automatique_retards_codes_retour(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    base = tmp_path / "donnees" / "rahma.db"
    stockage = StockageSQLite(base)
    stockage.initialiser()
    service = ServiceRahma(stockage)
    service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
    etu = service.ajouter_etudiant(
        "Diallo",
        "Fatou",
        Sexe.FEMININ,
        date(2005, 5, 5),
        "+22790000001",
        aujourd_hui=JOUR,
    )
    service.inscrire_etudiant(
        etu.matricule,
        "INFO",
        "2025-2026",
        date_inscription=date(2025, 10, 1),
        mode_historique=True,
        aujourd_hui=JOUR,
    )
    stockage.fermer()

    fichier_sortie = tmp_path / "sorties" / "retards_test.csv"
    code_ok = retards_main(
        [
            "--base",
            str(base),
            "--date",
            "2026-12-13",
            "--sortie",
            str(fichier_sortie),
        ]
    )
    assert code_ok == 0
    assert fichier_sortie.exists()
    assert (tmp_path / "sorties" / "rahma.log").exists()

    # Base absente -> code de retour 1
    code_err = retards_main(["--base", str(tmp_path / "inexistante.db")])
    assert code_err == 1

    # Date invalide -> code de retour 1
    code_err_date = retards_main(["--base", str(base), "--date", "13/12/2026"])
    assert code_err_date == 1


def test_donnees_demonstration_et_import_complet(tmp_path: Path) -> None:
    dossier_donnees = tmp_path / "donnees"
    chemins = generer_csv_demonstration(dossier_donnees, aujourd_hui=JOUR)
    assert all(p.exists() for p in chemins.values())

    stockage = StockageSQLite(tmp_path / "demo.db")
    stockage.initialiser()
    service = ServiceRahma(stockage)
    try:
        r_fil = importer_filieres_csv(service, chemins["filieres"], aujourd_hui=JOUR)
        r_etu = importer_etudiants_csv(service, chemins["etudiants"], aujourd_hui=JOUR)
        r_ins = importer_inscriptions_csv(
            service, chemins["inscriptions"], aujourd_hui=JOUR
        )
        r_ver = importer_versements_csv(
            service, chemins["versements"], aujourd_hui=JOUR
        )

        assert r_fil.nb_reussis >= 4 and r_fil.nb_ignores == 0
        assert r_etu.nb_reussis >= 30 and r_etu.nb_ignores == 0
        assert r_ins.nb_reussis >= 30 and r_ins.nb_ignores == 0
        assert r_ver.nb_reussis > 12 and r_ver.nb_ignores == 0

        annees = {ins.annee_universitaire for ins in stockage.lister_inscriptions()}
        assert len(annees) >= 4
    finally:
        stockage.fermer()
