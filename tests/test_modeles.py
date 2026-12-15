"""Tests unitaires des modeles du domaine et de leurs validations."""

from datetime import date

import pytest

from rahma.erreurs import (
    AnneeInvalideError,
    DateInvalideError,
    FraisInvalideError,
    MontantInvalideError,
    NomInvalideError,
    TelephoneInvalideError,
)
from rahma.modeles import (
    Etudiant,
    Filiere,
    FiltreRecherche,
    Inscription,
    ModePaiement,
    Sexe,
    Versement,
    valider_annee_universitaire,
    valider_nom_personne,
    valider_telephone,
)

AUJOURD_HUI = date(2026, 10, 15)


def test_filiere_valide_et_description_facultative() -> None:
    filiere = Filiere(code=" info ", nom="Informatique", frais=450000, description="")
    assert filiere.code == "INFO"
    assert filiere.frais == 450000
    assert filiere.description == ""


@pytest.mark.parametrize("frais_invalide", [0, 999, 10_000_001, -5000])
def test_filiere_frais_hors_bornes_r8(frais_invalide: int) -> None:
    with pytest.raises(FraisInvalideError):
        Filiere(code="INFO", nom="Informatique", frais=frais_invalide)


def test_nom_avec_chiffres_refuse_et_accents_permis() -> None:
    assert valider_nom_personne("  diallo  fatou  ") == "Diallo Fatou"
    assert valider_nom_personne("h\u00e9l\u00e8ne") == "H\u00e9l\u00e8ne"
    with pytest.raises(NomInvalideError):
        valider_nom_personne("Fatou2")


def test_telephone_valide_et_avec_lettres_refuse() -> None:
    assert valider_telephone("+227 90.00.00.01") == "+22790000001"
    with pytest.raises(TelephoneInvalideError):
        valider_telephone("9000ABC1")
    with pytest.raises(TelephoneInvalideError):
        valider_telephone("12345")


def test_etudiant_age_et_date_naissance_r13() -> None:
    etu = Etudiant(
        matricule="2026-0001",
        nom="diallo",
        prenom="fatou",
        sexe=Sexe.FEMININ,
        date_naissance=date(2005, 5, 10),
        telephone="90000001",
        aujourd_hui=AUJOURD_HUI,
    )
    assert etu.nom == "Diallo"
    assert etu.age(AUJOURD_HUI) == 21

    # Futur refuse
    with pytest.raises(DateInvalideError):
        Etudiant(
            matricule="2026-0002",
            nom="Diallo",
            prenom="Amina",
            sexe=Sexe.FEMININ,
            date_naissance=date(2027, 1, 1),
            telephone="90000002",
            aujourd_hui=AUJOURD_HUI,
        )

    # Trop jeune (< 15 ans) refuse
    with pytest.raises(DateInvalideError):
        Etudiant(
            matricule="2026-0003",
            nom="Diallo",
            prenom="Amina",
            sexe=Sexe.FEMININ,
            date_naissance=date(2015, 1, 1),
            telephone="90000003",
            aujourd_hui=AUJOURD_HUI,
        )


def test_annee_universitaire_r10() -> None:
    assert valider_annee_universitaire("2040-2041") == "2040-2041"
    with pytest.raises(AnneeInvalideError):
        valider_annee_universitaire("2025-2027")
    with pytest.raises(AnneeInvalideError):
        valider_annee_universitaire("2025")


def test_versement_montant_et_date_futur_r3() -> None:
    with pytest.raises(MontantInvalideError):
        Versement(
            numero="VER-000001",
            numero_inscription="INS-000001",
            montant=0,
            date_versement=AUJOURD_HUI,
            mode_paiement=ModePaiement.ESPECES,
            numero_recu="REC-000001",
            aujourd_hui=AUJOURD_HUI,
        )
    with pytest.raises(DateInvalideError):
        Versement(
            numero="VER-000002",
            numero_inscription="INS-000001",
            montant=50000,
            date_versement=date(2026, 10, 20),
            mode_paiement=ModePaiement.WAVE,
            numero_recu="REC-000002",
            aujourd_hui=AUJOURD_HUI,
        )


def test_inscription_valide_et_filtre_bornes_inversees() -> None:
    ins = Inscription(
        numero="INS-000001",
        matricule="2026-0001",
        code_filiere="INFO",
        annee_universitaire="2026-2027",
        frais_dus=450000,
        date_inscription=AUJOURD_HUI,
    )
    assert ins.frais_dus == 450000

    with pytest.raises(MontantInvalideError):
        FiltreRecherche(age_min=30, age_max=20)
    with pytest.raises(DateInvalideError):
        FiltreRecherche(
            date_versement_debut=date(2026, 5, 10),
            date_versement_fin=date(2026, 5, 1),
        )
