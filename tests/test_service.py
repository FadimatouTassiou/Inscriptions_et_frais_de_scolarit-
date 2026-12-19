"""Tests des regles de gestion R1 a R15, recherche, filtres et annee 2040-2041."""

import logging
from datetime import date
from pathlib import Path

import pytest

from rahma.erreurs import (
    AnneeInvalideError,
    DateInvalideError,
    DepassementFraisError,
    EtudiantIntrouvableError,
    FiliereDejaExistanteError,
    FiliereIntrouvableError,
    InscriptionDejaExistanteError,
    InscriptionSoldeeError,
    ModificationRefuseeError,
    MontantInvalideError,
)
from rahma.modeles import (
    FiltreRecherche,
    ModePaiement,
    Sexe,
    StatutInscription,
)
from rahma.recus import enregistrer_recu
from rahma.service import ServiceRahma
from rahma.stockage_sqlite import StockageSQLite

JOUR = date(2026, 10, 15)


def _creer_service(tmp_path: Path) -> ServiceRahma:
    stockage = StockageSQLite(tmp_path / "test_rahma.db")
    stockage.initialiser()
    return ServiceRahma(stockage)


def test_r1_r2_r6_r7_inscription_et_modification_frais(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        fil = service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
        # Doublon filiere refuse
        with pytest.raises(FiliereDejaExistanteError):
            service.ajouter_filiere("INFO", "Autre", 300_000, aujourd_hui=JOUR)

        # R2 : etudiant et filiere doivent exister
        with pytest.raises(EtudiantIntrouvableError):
            service.inscrire_etudiant(
                "2026-9999", "INFO", "2026-2027", aujourd_hui=JOUR
            )

        etu = service.ajouter_etudiant(
            "Diallo",
            "Fatou",
            Sexe.FEMININ,
            date(2005, 3, 10),
            "+22790000001",
            aujourd_hui=JOUR,
        )
        # R7 : matricule automatique
        assert etu.matricule == "2026-0001"

        with pytest.raises(FiliereIntrouvableError):
            service.inscrire_etudiant(
                etu.matricule, "INCONNU", "2026-2027", aujourd_hui=JOUR
            )

        ins = service.inscrire_etudiant(
            etu.matricule, fil.code, "2026-2027", aujourd_hui=JOUR
        )
        assert ins.numero == "INS-000001"
        assert ins.frais_dus == 300_000
        assert ins.statut == StatutInscription.EN_ATTENTE

        # R1 : une seule inscription par annee
        with pytest.raises(InscriptionDejaExistanteError):
            service.inscrire_etudiant(
                etu.matricule, fil.code, "2026-2027", aujourd_hui=JOUR
            )

        # R6 : changer les frais de la filiere ne touche pas l'inscription existante
        service.modifier_filiere("INFO", nouveaux_frais=450_000)
        assert service.obtenir_inscription(ins.numero).frais_dus == 300_000
    finally:
        service.stockage.fermer()


def test_r4_r5_r9_r12_versements_et_cas_limites(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        service.ajouter_filiere("GEST", "Gestion", 300_000, aujourd_hui=JOUR)
        etu = service.ajouter_etudiant(
            "Moussa",
            "Ibrahim",
            Sexe.MASCULIN,
            date(2004, 1, 20),
            "90000002",
            aujourd_hui=JOUR,
        )
        ins = service.inscrire_etudiant(
            etu.matricule, "GEST", "2026-2027", aujourd_hui=JOUR
        )

        # R12 : versement avant la date d'inscription refuse
        with pytest.raises(DateInvalideError):
            service.enregistrer_versement(
                ins.numero,
                50_000,
                ModePaiement.ESPECES,
                date_versement=date(2026, 10, 10),
                aujourd_hui=JOUR,
            )

        # Versement partiel < tranche 1 -> reste EN_ATTENTE
        _, reglees1, sit1 = service.enregistrer_versement(
            ins.numero,
            50_000,
            ModePaiement.ESPECES,
            aujourd_hui=JOUR,
        )
        assert reglees1 == ()
        assert sit1.inscription.statut == StatutInscription.EN_ATTENTE

        # Gros versement qui atteint tranche 1 et tranche 2 (total = 200 000) -> VALIDEE
        _, reglees2, sit2 = service.enregistrer_versement(
            ins.numero,
            150_000,
            ModePaiement.WAVE,
            aujourd_hui=JOUR,
        )
        assert reglees2 == (1, 2)
        assert sit2.inscription.statut == StatutInscription.VALIDEE

        # R4 : depassement du reste a payer (reste = 100 000)
        with pytest.raises(DepassementFraisError) as exc:
            service.enregistrer_versement(
                ins.numero,
                120_000,
                ModePaiement.ORANGE_MONEY,
                aujourd_hui=JOUR,
            )
        assert "100000" in str(exc.value)

        # Versement exactement egal au reste a payer -> SOLDEE
        _, reglees3, sit3 = service.enregistrer_versement(
            ins.numero,
            100_000,
            ModePaiement.VIREMENT,
            aujourd_hui=JOUR,
        )
        assert reglees3 == (3,)
        assert sit3.inscription.statut == StatutInscription.SOLDEE
        assert sit3.reste_a_payer == 0

        # R9 : plus de versement sur une inscription soldee
        with pytest.raises(InscriptionSoldeeError):
            service.enregistrer_versement(
                ins.numero,
                1000,
                ModePaiement.ESPECES,
                aujourd_hui=JOUR,
            )
    finally:
        service.stockage.fermer()


def test_r11_r15_et_annee_2040_2041(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
        service.ajouter_filiere("DROIT", "Droit", 390_000, aujourd_hui=JOUR)
        etu = service.ajouter_etudiant(
            "Traore",
            "Amina",
            Sexe.FEMININ,
            date(2005, 8, 12),
            "+22790000003",
            aujourd_hui=JOUR,
        )

        # R11 : annee passee refusee en saisie normale
        with pytest.raises(AnneeInvalideError):
            service.inscrire_etudiant(
                etu.matricule, "INFO", "2024-2025", aujourd_hui=JOUR
            )

        ins = service.inscrire_etudiant(
            etu.matricule, "INFO", "2026-2027", aujourd_hui=JOUR
        )
        # Sans versement, modification autorisee (change filiere -> met a jour frais_dus)
        maj = service.modifier_inscription(
            ins.numero,
            nouveau_code_filiere="DROIT",
            nouvelle_annee="2027-2028",
            aujourd_hui=JOUR,
        )
        assert maj.code_filiere == "DROIT"
        assert maj.frais_dus == 390_000

        # Apres un versement, R15 interdit de changer filiere ou annee
        service.enregistrer_versement(
            ins.numero, 100_000, ModePaiement.ESPECES, aujourd_hui=JOUR
        )
        with pytest.raises(ModificationRefuseeError):
            service.modifier_inscription(
                ins.numero, nouveau_code_filiere="INFO", aujourd_hui=JOUR
            )

        # Test avec l'annee 2040-2041 sans modifier le code
        futur_jour = date(2040, 10, 15)
        etu_futur = service.ajouter_etudiant(
            "Future",
            "Nadia",
            Sexe.FEMININ,
            date(2020, 4, 1),
            "+22790000099",
            aujourd_hui=futur_jour,
        )
        ins_futur = service.inscrire_etudiant(
            etu_futur.matricule,
            "INFO",
            "2040-2041",
            aujourd_hui=futur_jour,
        )
        assert ins_futur.annee_universitaire == "2040-2041"
    finally:
        service.stockage.fermer()


def test_recherche_intelligente_caracteres_speciaux_et_filtre(tmp_path: Path) -> None:
    service = _creer_service(tmp_path)
    try:
        service.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
        e1 = service.ajouter_etudiant(
            "Diallo",
            "Fatou",
            Sexe.FEMININ,
            date(2005, 5, 5),
            "90000010",
            aujourd_hui=JOUR,
        )
        service.ajouter_etudiant(
            "Barry",
            "Oumar",
            Sexe.MASCULIN,
            date(2000, 1, 1),
            "90000011",
            aujourd_hui=JOUR,
        )
        service.inscrire_etudiant(e1.matricule, "INFO", "2026-2027", aujourd_hui=JOUR)

        # '%' et '_' ne doivent pas matcher tout le monde dans LIKE
        assert service.rechercher_etudiants("%") == []
        assert service.rechercher_etudiants("_") == []
        assert len(service.rechercher_etudiants("fat")) == 1
        assert len(service.rechercher_etudiants("90000011")) == 1

        filtre = FiltreRecherche(
            sexe=Sexe.FEMININ,
            code_filiere="INFO",
            annee_universitaire="2026-2027",
            tri="nom",
        )
        vues = service.filtrer_etudiants(filtre, aujourd_hui=JOUR)
        assert len(vues) == 1
        assert vues[0].etudiant.matricule == e1.matricule
    finally:
        service.stockage.fermer()


def test_lister_filieres_effectifs_feminin_masculin(service_temp: ServiceRahma) -> None:
    service_temp.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
    e_f = service_temp.ajouter_etudiant(
        "Diallo", "Fatou", Sexe.FEMININ, date(2005, 4, 1), "90000021", aujourd_hui=JOUR
    )
    e_m = service_temp.ajouter_etudiant(
        "Moussa", "Ali", Sexe.MASCULIN, date(2004, 4, 1), "90000022", aujourd_hui=JOUR
    )
    service_temp.inscrire_etudiant(e_f.matricule, "INFO", "2026-2027", aujourd_hui=JOUR)
    service_temp.inscrire_etudiant(e_m.matricule, "INFO", "2026-2027", aujourd_hui=JOUR)

    resumes = service_temp.lister_filieres(
        annee_universitaire="2026-2027", tri="inscrits"
    )
    assert len(resumes) == 1
    assert resumes[0].nb_inscrits == 2
    assert resumes[0].nb_feminin == 1
    assert resumes[0].nb_masculin == 1


def test_modifier_etudiant_conserve_matricule(service_temp: ServiceRahma) -> None:
    etu = service_temp.ajouter_etudiant(
        "Barry", "Amina", Sexe.FEMININ, date(2005, 6, 1), "90000030", aujourd_hui=JOUR
    )
    maj = service_temp.modifier_etudiant(
        etu.matricule,
        telephone="+22790000099",
        aujourd_hui=JOUR,
    )
    assert maj.matricule == etu.matricule
    assert maj.telephone == "+22790000099"


def test_filtrer_inscriptions_et_versements(service_temp: ServiceRahma) -> None:
    service_temp.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
    etu = service_temp.ajouter_etudiant(
        "Traore",
        "Moussa",
        Sexe.MASCULIN,
        date(2004, 7, 1),
        "90000040",
        aujourd_hui=JOUR,
    )
    ins = service_temp.inscrire_etudiant(
        etu.matricule, "INFO", "2026-2027", aujourd_hui=JOUR
    )
    service_temp.enregistrer_versement(
        ins.numero, 100_000, ModePaiement.WAVE, aujourd_hui=JOUR
    )
    service_temp.enregistrer_versement(
        ins.numero, 50_000, ModePaiement.ESPECES, aujourd_hui=JOUR
    )

    inscr_filtrees = service_temp.filtrer_inscriptions(
        FiltreRecherche(annee_universitaire="2026-2027"), aujourd_hui=JOUR
    )
    assert len(inscr_filtrees) == 1

    vers_wave = service_temp.filtrer_versements(
        FiltreRecherche(mode_paiement=ModePaiement.WAVE), aujourd_hui=JOUR
    )
    assert len(vers_wave) == 1
    assert vers_wave[0].montant == 100_000


def test_apercu_versements_compteurs(service_temp: ServiceRahma) -> None:
    service_temp.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
    etu = service_temp.ajouter_etudiant(
        "Garba", "Halima", Sexe.FEMININ, date(2005, 8, 1), "90000050", aujourd_hui=JOUR
    )
    ins = service_temp.inscrire_etudiant(
        etu.matricule, "INFO", "2026-2027", aujourd_hui=JOUR
    )
    service_temp.enregistrer_versement(
        ins.numero, 300_000, ModePaiement.VIREMENT, aujourd_hui=JOUR
    )
    apercu = service_temp.apercu_versements(aujourd_hui=JOUR)
    assert apercu.inscriptions_soldees == 1
    assert apercu.tranches_reglees == 3


def test_r15_modifier_date_inscription_et_recalcul_echeances(
    service_temp: ServiceRahma,
) -> None:
    service_temp.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
    etu = service_temp.ajouter_etudiant(
        "Issa", "Nadia", Sexe.FEMININ, date(2005, 3, 10), "90000060", aujourd_hui=JOUR
    )
    ins = service_temp.inscrire_etudiant(
        etu.matricule, "INFO", "2026-2027", date_inscription=JOUR, aujourd_hui=JOUR
    )

    # Date passee refusee (R11)
    with pytest.raises(DateInvalideError):
        service_temp.modifier_inscription(
            ins.numero,
            nouvelle_date_inscription=date(2026, 10, 10),
            aujourd_hui=JOUR,
        )

    # Date future valide : les echeances sont recalculees
    nouvelle_date = date(2026, 11, 1)
    maj = service_temp.modifier_inscription(
        ins.numero,
        nouvelle_date_inscription=nouvelle_date,
        aujourd_hui=JOUR,
    )
    assert maj.date_inscription == nouvelle_date
    sit = service_temp.obtenir_situation(ins.numero, aujourd_hui=JOUR)
    assert sit.tranches[0].echeance == date(2027, 2, 1)

    # Un versement deja enregistre avant la nouvelle date bloque la modification (R12)
    service_temp.enregistrer_versement(
        ins.numero,
        50_000,
        ModePaiement.ESPECES,
        date_versement=date(2026, 11, 5),
        aujourd_hui=date(2026, 11, 10),
    )
    with pytest.raises(DateInvalideError):
        service_temp.modifier_inscription(
            ins.numero,
            nouvelle_date_inscription=date(2026, 11, 10),
            aujourd_hui=date(2026, 11, 10),
        )


def test_r16_modifier_versement_statut_recu_et_journal(
    service_temp: ServiceRahma,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    service_temp.ajouter_filiere("INFO", "Informatique", 300_000, aujourd_hui=JOUR)
    etu = service_temp.ajouter_etudiant(
        "Moussa",
        "Oumar",
        Sexe.MASCULIN,
        date(2004, 2, 15),
        "90000070",
        aujourd_hui=JOUR,
    )
    ins = service_temp.inscrire_etudiant(
        etu.matricule, "INFO", "2026-2027", date_inscription=JOUR, aujourd_hui=JOUR
    )
    vers, _, _ = service_temp.enregistrer_versement(
        ins.numero,
        300_000,
        ModePaiement.ESPECES,
        date_versement=JOUR,
        aujourd_hui=JOUR,
    )
    assert (
        service_temp.obtenir_inscription(ins.numero).statut == StatutInscription.SOLDEE
    )

    # Regles R3, R4 et R12 reverifiees lors de la modification
    with pytest.raises(MontantInvalideError):
        service_temp.modifier_versement(
            vers.numero, nouveau_montant=0, aujourd_hui=JOUR
        )
    with pytest.raises(DepassementFraisError):
        service_temp.modifier_versement(
            vers.numero, nouveau_montant=350_000, aujourd_hui=JOUR
        )
    with pytest.raises(DateInvalideError):
        service_temp.modifier_versement(
            vers.numero, nouvelle_date=date(2026, 10, 10), aujourd_hui=JOUR
        )

    # Correction valide : le statut redescend de SOLDEE a VALIDEE
    date_corr = date(2026, 10, 20)
    with caplog.at_level(logging.INFO, logger="rahma.service"):
        vers_maj, reglees, sit_apres = service_temp.modifier_versement(
            vers.numero,
            nouveau_montant=150_000,
            nouvelle_date=date_corr,
            nouveau_mode=ModePaiement.WAVE,
            aujourd_hui=date_corr,
        )

    assert vers_maj.numero_recu == vers.numero_recu
    assert vers_maj.montant == 150_000
    assert vers_maj.mode_paiement == ModePaiement.WAVE
    assert sit_apres.inscription.statut == StatutInscription.VALIDEE
    assert reglees == (1,)
    assert "300000 -> 150000" in caplog.text

    chemin = enregistrer_recu(
        sit_apres,
        vers_maj,
        tmp_path / "sorties",
        tranches_reglees=reglees,
        corrige_le=date_corr,
    )
    contenu = chemin.read_text(encoding="utf-8")
    assert vers.numero_recu in contenu
    assert "CORRIGE le 20/10/2026" in contenu
