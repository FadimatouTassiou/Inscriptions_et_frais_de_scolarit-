"""Tests des statistiques pandas et du graphique Matplotlib."""

from datetime import date
from pathlib import Path

import pytest

from rahma.erreurs import FichierInvalideError
from rahma.modeles import ModePaiement, Sexe, Versement
from rahma.service import ServiceRahma
from rahma.statistiques import (
    calculer_bilan_filieres,
    calculer_repartitions,
    calculer_retards_par_filiere,
    calculer_serie_versements_mensuels,
    generer_graphique_versements,
)
from rahma.stockage_sqlite import StockageSQLite

JOUR = date(2026, 10, 15)


def test_serie_cumul_avec_mois_vide_et_generation_png(tmp_path: Path) -> None:
    # Janvier 2026 (100 000), Fevrier vide (0), Mars 2026 (150 000)
    versements = [
        Versement(
            numero="VER-000001",
            numero_inscription="INS-000001",
            montant=100_000,
            date_versement=date(2026, 1, 12),
            mode_paiement=ModePaiement.ESPECES,
            numero_recu="REC-000001",
            aujourd_hui=JOUR,
        ),
        Versement(
            numero="VER-000002",
            numero_inscription="INS-000001",
            montant=150_000,
            date_versement=date(2026, 3, 20),
            mode_paiement=ModePaiement.WAVE,
            numero_recu="REC-000002",
            aujourd_hui=JOUR,
        ),
    ]
    serie = calculer_serie_versements_mensuels(versements)
    assert list(serie["label_mois"]) == ["Jan 2026", "Fev 2026", "Mar 2026"]
    assert list(serie["montant_mois"]) == [100_000, 0, 150_000]
    assert list(serie["cumul"]) == [100_000, 100_000, 250_000]

    chemin_png = tmp_path / "sorties" / "versements_cumules.png"
    generer_graphique_versements(versements, chemin_png)
    assert chemin_png.exists()
    assert chemin_png.stat().st_size > 1000

    with pytest.raises(FichierInvalideError):
        generer_graphique_versements([], tmp_path / "vide.png")


def test_bilan_repartitions_et_retards_pandas(tmp_path: Path) -> None:
    stockage = StockageSQLite(tmp_path / "stats.db")
    stockage.initialiser()
    service = ServiceRahma(stockage)
    try:
        service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
        etu = service.ajouter_etudiant(
            "Diallo",
            "Fatou",
            Sexe.FEMININ,
            date(2005, 5, 5),
            "+22790000001",
            aujourd_hui=JOUR,
        )
        ins = service.inscrire_etudiant(
            etu.matricule,
            "INFO",
            "2025-2026",
            date_inscription=date(2025, 10, 10),
            mode_historique=True,
            aujourd_hui=JOUR,
        )
        service.enregistrer_versement(
            ins.numero,
            100_000,
            ModePaiement.WAVE,
            date_versement=date(2025, 10, 15),
            aujourd_hui=JOUR,
        )

        bilan = calculer_bilan_filieres(service)
        assert int(bilan.iloc[0]["montant_du"]) == 300_000
        assert int(bilan.iloc[0]["montant_percu"]) == 100_000
        assert int(bilan.iloc[0]["montant_restant"]) == 200_000

        rep = calculer_repartitions(service)
        assert int(rep["par_sexe"].iloc[0]["nombre"]) == 1
        assert int(rep["par_mode_paiement"].iloc[0]["total_fcfa"]) == 100_000

        retards = calculer_retards_par_filiere(service, aujourd_hui=JOUR)
        assert int(retards.iloc[0]["nb_tranches_retard"]) == 2
        assert int(retards.iloc[0]["montant_total_retard"]) == 200_000
    finally:
        stockage.fermer()
