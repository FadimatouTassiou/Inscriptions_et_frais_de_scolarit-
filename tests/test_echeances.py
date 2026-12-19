"""Tests unitaires pour le module echeances.py (dates, mois et tranches)."""

from datetime import date

from rahma.echeances import (
    ajouter_mois,
    annee_universitaire_en_cours,
    annee_universitaire_suivante,
    calculer_seuils_tranches,
    calculer_tranches,
    determiner_statut_inscription,
)
from rahma.modeles import EtatTranche, StatutInscription


def test_ajouter_mois_fins_de_mois_et_bissextile() -> None:
    # 30 novembre + 3 mois -> 28 fevrier (annee non bissextile)
    assert ajouter_mois(date(2025, 11, 30), 3) == date(2026, 2, 28)
    # 30 novembre + 3 mois -> 29 fevrier (annee bissextile 2024)
    assert ajouter_mois(date(2023, 11, 30), 3) == date(2024, 2, 29)
    # 31 janvier + 1 mois -> 28 fevrier
    assert ajouter_mois(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_annee_universitaire_en_cours_et_suivante() -> None:
    assert annee_universitaire_en_cours(date(2026, 10, 1)) == "2026-2027"
    assert annee_universitaire_en_cours(date(2026, 9, 30)) == "2025-2026"
    assert annee_universitaire_suivante("2040-2041") == "2041-2042"


def test_seuils_tranches_frais_non_divisibles_par_3() -> None:
    # 100 000 FCFA -> 33 333, 66 666, 100 000 (la 3e tranche absorbe le reste)
    assert calculer_seuils_tranches(100_000) == (33_333, 66_666, 100_000)


def test_calculer_tranches_etats_et_alerte_bientot() -> None:
    date_ins = date(2026, 10, 1)
    # Echeances : 01/01/2027, 01/04/2027, 01/07/2027.
    # A la date 20/12/2026, tranche 1 est a 12 jours -> alerte_bientot = True.
    tranches = calculer_tranches(
        frais_dus=300_000,
        date_inscription=date_ins,
        total_verse=0,
        aujourd_hui=date(2026, 12, 20),
    )
    assert tranches[0].etat == EtatTranche.A_VENIR
    assert tranches[0].alerte_bientot is True
    assert tranches[1].alerte_bientot is False

    # A la date 05/04/2027 avec 100 000 verses -> T1 reglee, T2 en retard, T3 a venir.
    tranches_2 = calculer_tranches(
        frais_dus=300_000,
        date_inscription=date_ins,
        total_verse=100_000,
        aujourd_hui=date(2027, 4, 5),
    )
    assert tranches_2[0].etat == EtatTranche.REGLEE
    assert tranches_2[1].etat == EtatTranche.EN_RETARD
    assert tranches_2[2].etat == EtatTranche.A_VENIR


def test_determiner_statut_inscription_seuil_exact_r5() -> None:
    assert (
        determiner_statut_inscription(300_000, 99_999) == StatutInscription.EN_ATTENTE
    )
    assert determiner_statut_inscription(300_000, 100_000) == StatutInscription.VALIDEE
    assert determiner_statut_inscription(300_000, 300_000) == StatutInscription.SOLDEE
