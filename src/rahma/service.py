"""Couche metier de l'application Rahma.

Ce module applique toutes les regles de gestion (R1 a R16) et les operations
automatiques (A1 a A8). Il ne contient aucune saisie utilisateur (input) ni
aucun affichage terminal (print).
"""

import logging
from dataclasses import dataclass
from datetime import date

from rahma.constantes import (
    FORMAT_INSCRIPTION,
    FORMAT_MATRICULE,
    FORMAT_RECU,
    FORMAT_VERSEMENT,
)
from rahma.echeances import (
    annee_universitaire_en_cours,
    annee_universitaire_suivante,
    bornes_annee_universitaire,
    calculer_tranches,
    determiner_statut_inscription,
)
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
    RahmaError,
    VersementIntrouvableError,
)
from rahma.modeles import (
    EtatTranche,
    Etudiant,
    Filiere,
    FiltreRecherche,
    Inscription,
    LigneRetard,
    ModePaiement,
    Sexe,
    SituationInscription,
    StatutInscription,
    Versement,
    valider_annee_universitaire,
    valider_code_filiere,
)
from rahma.stockage import Stockage

journal = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResumeFiliere:
    """Statistique resumee d'une filiere pour l'affichage du sous-menu 1."""

    filiere: Filiere
    nb_inscrits: int
    nb_feminin: int
    nb_masculin: int


@dataclass(frozen=True)
class VueEtudiant:
    """Vue enrichie d'un etudiant avec sa derniere inscription connue."""

    etudiant: Etudiant
    age: int
    derniere_inscription: Inscription | None


@dataclass(frozen=True)
class ApercuVersements:
    """Compteurs affiches dans l'en-tete du menu des versements."""

    tranches_en_retard: int
    tranches_a_venir: int
    alertes_bientot: int
    tranches_reglees: int
    inscriptions_soldees: int
    inscriptions_en_attente: int


class ServiceRahma:
    """Service principal orchestrant les regles metier sur le stockage."""

    def __init__(self, stockage: Stockage) -> None:
        self.stockage = stockage

    def _date_ref(self, aujourd_hui: date | None) -> date:
        return aujourd_hui if aujourd_hui is not None else date.today()

    # =========================================================================
    # FILIERES
    # =========================================================================

    def ajouter_filiere(
        self,
        code: str,
        nom: str,
        frais: int,
        description: str = "",
        date_creation: date | None = None,
        aujourd_hui: date | None = None,
    ) -> Filiere:
        """Cree et enregistre une nouvelle filiere apres controle des doublons."""
        code_norm = valider_code_filiere(code)
        if self.stockage.obtenir_filiere(code_norm) is not None:
            raise FiliereDejaExistanteError(
                f"Cette filiere existe deja (code {code_norm})."
            )
        reference = self._date_ref(aujourd_hui)
        creation = date_creation if date_creation is not None else reference
        filiere = Filiere(
            code=code_norm,
            nom=nom,
            frais=frais,
            description=description,
            date_creation=creation,
        )
        self.stockage.ajouter_filiere(filiere)
        return filiere

    def modifier_filiere(
        self,
        code: str,
        nouveau_nom: str | None = None,
        nouveaux_frais: int | None = None,
        nouvelle_description: str | None = None,
    ) -> Filiere:
        """Modifie une filiere sans toucher aux frais des inscriptions deja creees (R6)."""
        code_norm = valider_code_filiere(code)
        filiere = self.stockage.obtenir_filiere(code_norm)
        if filiere is None:
            raise FiliereIntrouvableError(
                f"Aucune filiere trouvee avec le code {code_norm}."
            )
        if nouveau_nom is not None:
            filiere.nom = nouveau_nom
        if nouveaux_frais is not None:
            filiere.frais = nouveaux_frais
        if nouvelle_description is not None:
            filiere.description = nouvelle_description
        self.stockage.modifier_filiere(filiere)
        return filiere

    def obtenir_filiere(self, code: str) -> Filiere:
        """Retourne une filiere ou leve FiliereIntrouvableError."""
        code_norm = valider_code_filiere(code)
        filiere = self.stockage.obtenir_filiere(code_norm)
        if filiere is None:
            raise FiliereIntrouvableError(
                f"Aucune filiere trouvee avec le code {code_norm}."
            )
        return filiere

    def rechercher_filieres(self, motif: str) -> list[Filiere]:
        """Recherche les filieres dont le code ou le nom contient le motif."""
        return self.stockage.rechercher_filieres(motif)

    def lister_filieres(
        self,
        annee_universitaire: str | None = None,
        tri: str = "code",
        decroissant: bool = False,
    ) -> list[ResumeFiliere]:
        """Liste les filieres avec leurs effectifs F/M et options de tri/filtre."""
        if annee_universitaire is not None:
            valider_annee_universitaire(annee_universitaire)

        filieres = self.stockage.lister_filieres()
        inscriptions = self.stockage.lister_inscriptions()
        etudiants_par_mat = {e.matricule: e for e in self.stockage.lister_etudiants()}

        resumes: list[ResumeFiliere] = []
        for filiere in filieres:
            inscr_filiere = [
                ins
                for ins in inscriptions
                if ins.code_filiere == filiere.code
                and (
                    annee_universitaire is None
                    or ins.annee_universitaire == annee_universitaire
                )
            ]
            nb_feminin = sum(
                1
                for ins in inscr_filiere
                if etudiants_par_mat.get(ins.matricule) is not None
                and etudiants_par_mat[ins.matricule].sexe == Sexe.FEMININ
            )
            nb_masculin = sum(
                1
                for ins in inscr_filiere
                if etudiants_par_mat.get(ins.matricule) is not None
                and etudiants_par_mat[ins.matricule].sexe == Sexe.MASCULIN
            )
            resumes.append(
                ResumeFiliere(
                    filiere=filiere,
                    nb_inscrits=len(inscr_filiere),
                    nb_feminin=nb_feminin,
                    nb_masculin=nb_masculin,
                )
            )

        if tri == "nom":
            resumes.sort(key=lambda r: r.filiere.nom.lower(), reverse=decroissant)
        elif tri == "inscrits":
            # Par defaut du plus grand au plus petit pour les effectifs.
            resumes.sort(key=lambda r: r.nb_inscrits, reverse=not decroissant)
        elif tri == "annee_creation":
            resumes.sort(
                key=lambda r: (r.filiere.date_creation.year, r.filiere.date_creation),
                reverse=decroissant,
            )
        else:
            resumes.sort(key=lambda r: r.filiere.code, reverse=decroissant)

        return resumes

    # =========================================================================
    # ETUDIANTS
    # =========================================================================

    def ajouter_etudiant(
        self,
        nom: str,
        prenom: str,
        sexe: Sexe,
        date_naissance: date,
        telephone: str,
        matricule: str | None = None,
        aujourd_hui: date | None = None,
    ) -> Etudiant:
        """Cree un etudiant avec matricule automatique (R7) ou fourni lors d'un import."""
        reference = self._date_ref(aujourd_hui)
        if matricule is not None and matricule.strip():
            matricule_final = matricule.strip().upper()
            if self.stockage.obtenir_etudiant(matricule_final) is not None:
                raise RahmaError(
                    f"Un etudiant avec le matricule {matricule_final} existe deja."
                )
        else:
            ordre = self.stockage.prochain_ordre_matricule(reference.year)
            matricule_final = FORMAT_MATRICULE.format(
                annee=reference.year,
                ordre=ordre,
            )

        etudiant = Etudiant(
            matricule=matricule_final,
            nom=nom,
            prenom=prenom,
            sexe=sexe,
            date_naissance=date_naissance,
            telephone=telephone,
            aujourd_hui=reference,
        )
        self.stockage.ajouter_etudiant(etudiant)
        return etudiant

    def modifier_etudiant(
        self,
        matricule: str,
        nom: str | None = None,
        prenom: str | None = None,
        sexe: Sexe | None = None,
        date_naissance: date | None = None,
        telephone: str | None = None,
        aujourd_hui: date | None = None,
    ) -> Etudiant:
        """Modifie un etudiant existant sans jamais changer son matricule."""
        reference = self._date_ref(aujourd_hui)
        etudiant = self.obtenir_etudiant(matricule)
        if nom is not None:
            etudiant.nom = nom
        if prenom is not None:
            etudiant.prenom = prenom
        if sexe is not None:
            etudiant.sexe = sexe
        if date_naissance is not None:
            etudiant.definir_date_naissance(date_naissance, reference)
        if telephone is not None:
            etudiant.telephone = telephone
        self.stockage.modifier_etudiant(etudiant)
        return etudiant

    def obtenir_etudiant(self, matricule: str) -> Etudiant:
        """Retourne un etudiant par matricule ou leve EtudiantIntrouvableError."""
        etudiant = self.stockage.obtenir_etudiant(matricule.strip().upper())
        if etudiant is None:
            raise EtudiantIntrouvableError(
                f"Aucun etudiant trouve avec le matricule {matricule.strip().upper()}."
            )
        return etudiant

    def rechercher_etudiants(self, motif: str) -> list[Etudiant]:
        """Recherche intelligente par nom, prenom, matricule ou telephone."""
        return self.stockage.rechercher_etudiants(motif)

    def _derniere_inscription_par_etudiant(self) -> dict[str, Inscription]:
        """Associe chaque matricule a sa derniere inscription en date."""
        resultat: dict[str, Inscription] = {}
        # lister_inscriptions trie deja par date decroissante et numero decroissant.
        for ins in self.stockage.lister_inscriptions():
            if ins.matricule not in resultat:
                resultat[ins.matricule] = ins
        return resultat

    def filtrer_etudiants(
        self,
        filtre: FiltreRecherche | None = None,
        aujourd_hui: date | None = None,
    ) -> list[VueEtudiant]:
        """Filtre et trie les etudiants avec le filtre unifie."""
        reference = self._date_ref(aujourd_hui)
        crit = filtre if filtre is not None else FiltreRecherche()
        etudiants = self.stockage.lister_etudiants()
        inscriptions = self.stockage.lister_inscriptions()
        dernieres = self._derniere_inscription_par_etudiant()

        inscriptions_par_etu: dict[str, list[Inscription]] = {}
        for ins in inscriptions:
            inscriptions_par_etu.setdefault(ins.matricule, []).append(ins)

        vues: list[VueEtudiant] = []
        for etu in etudiants:
            age_etu = etu.age(reference)
            if crit.texte:
                mot = crit.texte.strip().lower()
                if mot not in etu.nom.lower() and mot not in etu.prenom.lower():
                    continue
            if crit.matricule and crit.matricule.strip().upper() not in etu.matricule:
                continue
            if crit.sexe is not None and etu.sexe != crit.sexe:
                continue
            if crit.age_min is not None and age_etu < crit.age_min:
                continue
            if crit.age_max is not None and age_etu > crit.age_max:
                continue
            if (
                crit.date_naissance_debut is not None
                and etu.date_naissance < crit.date_naissance_debut
            ):
                continue
            if (
                crit.date_naissance_fin is not None
                and etu.date_naissance > crit.date_naissance_fin
            ):
                continue

            # Si un critere porte sur l'inscription, on verifie qu'au moins
            # une inscription de l'etudiant y correspond.
            besoin_filtre_inscr = any(
                [
                    crit.code_filiere is not None,
                    crit.annee_universitaire is not None,
                    crit.date_inscription_debut is not None,
                    crit.date_inscription_fin is not None,
                ]
            )
            if besoin_filtre_inscr:
                liste_inscr = inscriptions_par_etu.get(etu.matricule, [])
                correspond = any(
                    self._inscription_correspond_criteres(ins, crit)
                    for ins in liste_inscr
                )
                if not correspond:
                    continue

            vues.append(
                VueEtudiant(
                    etudiant=etu,
                    age=age_etu,
                    derniere_inscription=dernieres.get(etu.matricule),
                )
            )

        if crit.tri == "matricule":
            vues.sort(key=lambda v: v.etudiant.matricule, reverse=crit.decroissant)
        elif crit.tri == "age":
            vues.sort(key=lambda v: v.age, reverse=crit.decroissant)
        elif crit.tri == "prenom":
            vues.sort(key=lambda v: v.etudiant.prenom.lower(), reverse=crit.decroissant)
        else:
            vues.sort(
                key=lambda v: (v.etudiant.nom.lower(), v.etudiant.prenom.lower()),
                reverse=crit.decroissant,
            )
        return vues

    def _inscription_correspond_criteres(
        self,
        ins: Inscription,
        crit: FiltreRecherche,
    ) -> bool:
        if (
            crit.code_filiere is not None
            and ins.code_filiere != crit.code_filiere.strip().upper()
        ):
            return False
        if (
            crit.annee_universitaire is not None
            and ins.annee_universitaire != crit.annee_universitaire
        ):
            return False
        if (
            crit.date_inscription_debut is not None
            and ins.date_inscription < crit.date_inscription_debut
        ):
            return False
        return not (
            crit.date_inscription_fin is not None
            and ins.date_inscription > crit.date_inscription_fin
        )

    # =========================================================================
    # INSCRIPTIONS
    # =========================================================================

    def annees_autorisees_inscription(
        self,
        aujourd_hui: date | None = None,
    ) -> tuple[str, str]:
        """Retourne (annee_en_cours, annee_suivante) selon la regle R11."""
        reference = self._date_ref(aujourd_hui)
        courante = annee_universitaire_en_cours(reference)
        suivante = annee_universitaire_suivante(courante)
        return courante, suivante

    def inscrire_etudiant(
        self,
        matricule: str,
        code_filiere: str,
        annee_universitaire: str,
        date_inscription: date | None = None,
        mode_historique: bool = False,
        numero: str | None = None,
        aujourd_hui: date | None = None,
    ) -> Inscription:
        """Inscrit un etudiant dans une filiere selon les regles R1, R2, R5, R6, R10, R11."""
        reference = self._date_ref(aujourd_hui)

        # R2 : etudiant et filiere doivent exister avant l'inscription.
        etudiant = self.obtenir_etudiant(matricule)
        filiere = self.obtenir_filiere(code_filiere)

        # R10 : verification du format AAAA-AAAA.
        annee_valide = valider_annee_universitaire(annee_universitaire)
        date_ins = date_inscription if date_inscription is not None else reference

        # R11 : en saisie normale, pas d'annee passee ni de date dans le passe.
        if not mode_historique:
            courante, suivante = self.annees_autorisees_inscription(reference)
            if annee_valide not in (courante, suivante):
                raise AnneeInvalideError(
                    f"Annee refusee : seules l'annee en cours ({courante}) et l'annee suivante ({suivante}) sont autorisees."
                )
            if date_ins < reference:
                raise DateInvalideError(
                    "Date d'inscription invalide : elle ne peut pas etre dans le passe."
                )
            _, fin_annee = bornes_annee_universitaire(annee_valide)
            if date_ins > fin_annee:
                raise DateInvalideError(
                    f"Date d'inscription invalide : elle doit preceder la fin de l'annee universitaire ({fin_annee.strftime('%d/%m/%Y')})."
                )
        elif date_ins > reference:
            raise DateInvalideError(
                "Date d'inscription historique invalide : elle ne peut pas etre dans le futur."
            )

        # R1 : une seule inscription par etudiant et par annee universitaire.
        existante = self.stockage.obtenir_inscription_etudiant_annee(
            etudiant.matricule,
            annee_valide,
        )
        if existante is not None:
            raise InscriptionDejaExistanteError(
                f"{etudiant.prenom} {etudiant.nom} ({etudiant.matricule}) est deja inscrit pour l'annee {annee_valide}."
            )

        if numero is not None and numero.strip():
            numero_final = numero.strip().upper()
            if self.stockage.obtenir_inscription(numero_final) is not None:
                raise RahmaError(
                    f"Une inscription avec le numero {numero_final} existe deja."
                )
        else:
            ordre = self.stockage.prochain_ordre_inscription()
            numero_final = FORMAT_INSCRIPTION.format(ordre=ordre)

        # R5 et R6 : statut initial EN_ATTENTE et copie des frais de la filiere.
        inscription = Inscription(
            numero=numero_final,
            matricule=etudiant.matricule,
            code_filiere=filiere.code,
            annee_universitaire=annee_valide,
            frais_dus=filiere.frais,
            date_inscription=date_ins,
            statut=StatutInscription.EN_ATTENTE,
        )
        self.stockage.ajouter_inscription(inscription)
        return inscription

    def obtenir_inscription(self, numero: str) -> Inscription:
        """Retourne une inscription par numero ou leve RahmaError."""
        inscription = self.stockage.obtenir_inscription(numero.strip().upper())
        if inscription is None:
            raise RahmaError(
                f"Aucune inscription trouvee avec le numero {numero.strip().upper()}."
            )
        return inscription

    def modifier_inscription(
        self,
        numero_inscription: str,
        nouveau_code_filiere: str | None = None,
        nouvelle_annee: str | None = None,
        nouvelle_date_inscription: date | None = None,
        aujourd_hui: date | None = None,
    ) -> Inscription:
        """Modifie une inscription en respectant strictement la regle R15."""
        reference = self._date_ref(aujourd_hui)
        inscription = self.obtenir_inscription(numero_inscription)

        if inscription.statut == StatutInscription.SOLDEE:
            raise InscriptionSoldeeError(
                "Modification impossible : cette inscription est deja soldee."
            )

        versements = self.stockage.lister_versements(inscription.numero)
        changement_filiere = (
            nouveau_code_filiere is not None
            and valider_code_filiere(nouveau_code_filiere) != inscription.code_filiere
        )
        changement_annee = (
            nouvelle_annee is not None
            and valider_annee_universitaire(nouvelle_annee)
            != inscription.annee_universitaire
        )

        if versements and (changement_filiere or changement_annee):
            raise ModificationRefuseeError(
                "Modification refusee : une inscription qui a deja des versements ne peut changer ni de filiere ni d'annee."
            )

        annee_cible = inscription.annee_universitaire
        if changement_annee and nouvelle_annee is not None:
            annee_valide = valider_annee_universitaire(nouvelle_annee)
            courante, suivante = self.annees_autorisees_inscription(reference)
            if annee_valide not in (courante, suivante):
                raise AnneeInvalideError(
                    f"Annee refusee : seules {courante} et {suivante} sont autorisees."
                )
            doublon = self.stockage.obtenir_inscription_etudiant_annee(
                inscription.matricule,
                annee_valide,
            )
            if doublon is not None and doublon.numero != inscription.numero:
                raise InscriptionDejaExistanteError(
                    f"Cet etudiant est deja inscrit pour l'annee {annee_valide}."
                )
            annee_cible = annee_valide

        date_cible = (
            nouvelle_date_inscription
            if nouvelle_date_inscription is not None
            else inscription.date_inscription
        )
        if nouvelle_date_inscription is not None:
            # R11 : la nouvelle date ne doit pas etre dans le passe.
            if date_cible < reference:
                raise DateInvalideError(
                    "Date d'inscription invalide : elle ne peut pas etre dans le passe."
                )
            # R12 : aucun versement deja enregistre ne doit preceder la nouvelle date.
            for vers in versements:
                if vers.date_versement < date_cible:
                    raise DateInvalideError(
                        "Date d'inscription refusee : un versement existe deja avant le "
                        f"{date_cible.strftime('%d/%m/%Y')} ({vers.numero})."
                    )

        _, fin_annee = bornes_annee_universitaire(annee_cible)
        if date_cible > fin_annee:
            raise DateInvalideError(
                "La date d'inscription depasse la fin de l'annee universitaire choisie."
            )

        if changement_filiere and nouveau_code_filiere is not None:
            nouvelle_filiere = self.obtenir_filiere(nouveau_code_filiere)
            inscription.code_filiere = nouvelle_filiere.code
            inscription.frais_dus = nouvelle_filiere.frais

        inscription.annee_universitaire = annee_cible
        inscription.date_inscription = date_cible

        self.stockage.modifier_inscription(inscription)
        return inscription

    def filtrer_inscriptions(
        self,
        filtre: FiltreRecherche | None = None,
        aujourd_hui: date | None = None,
    ) -> list[Inscription]:
        """Filtre et trie les inscriptions avec le filtre unifie."""
        reference = self._date_ref(aujourd_hui)
        crit = filtre if filtre is not None else FiltreRecherche()
        inscriptions = self.stockage.lister_inscriptions()
        etudiants_par_mat = {e.matricule: e for e in self.stockage.lister_etudiants()}

        resultat: list[Inscription] = []
        for ins in inscriptions:
            if not self._inscription_correspond_criteres(ins, crit):
                continue
            etu = etudiants_par_mat.get(ins.matricule)
            if etu is None:
                continue
            if crit.texte:
                mot = crit.texte.strip().lower()
                if mot not in etu.nom.lower() and mot not in etu.prenom.lower():
                    continue
            if crit.matricule and crit.matricule.strip().upper() not in etu.matricule:
                continue
            if crit.sexe is not None and etu.sexe != crit.sexe:
                continue
            age_etu = etu.age(reference)
            if crit.age_min is not None and age_etu < crit.age_min:
                continue
            if crit.age_max is not None and age_etu > crit.age_max:
                continue
            if (
                crit.date_naissance_debut is not None
                and etu.date_naissance < crit.date_naissance_debut
            ):
                continue
            if (
                crit.date_naissance_fin is not None
                and etu.date_naissance > crit.date_naissance_fin
            ):
                continue
            resultat.append(ins)

        if crit.tri == "date":
            resultat.sort(key=lambda i: i.date_inscription, reverse=crit.decroissant)
        elif crit.tri == "annee":
            resultat.sort(key=lambda i: i.annee_universitaire, reverse=crit.decroissant)
        elif crit.tri == "filiere":
            resultat.sort(key=lambda i: i.code_filiere, reverse=crit.decroissant)
        elif crit.tri == "statut":
            resultat.sort(key=lambda i: i.statut.value, reverse=crit.decroissant)
        else:
            resultat.sort(key=lambda i: i.numero, reverse=crit.decroissant)
        return resultat

    # =========================================================================
    # VERSEMENTS, SITUATIONS ET TRANCHES
    # =========================================================================

    def enregistrer_versement(
        self,
        numero_inscription: str,
        montant: int,
        mode_paiement: ModePaiement,
        date_versement: date | None = None,
        numero: str | None = None,
        numero_recu: str | None = None,
        aujourd_hui: date | None = None,
    ) -> tuple[Versement, tuple[int, ...], SituationInscription]:
        """Enregistre un versement (R3, R4, R5, R9, R12) et recalcule le statut."""
        reference = self._date_ref(aujourd_hui)
        inscription = self.obtenir_inscription(numero_inscription)

        # R9 : aucun versement sur une inscription deja soldee.
        if inscription.statut == StatutInscription.SOLDEE:
            raise InscriptionSoldeeError(
                "Versement refuse : cette inscription est deja entierement soldee."
            )

        date_vers = date_versement if date_versement is not None else reference

        # R3 et R12 : montant > 0 et date entre date_inscription et aujourd'hui.
        if date_vers > reference:
            raise DateInvalideError(
                "Date de versement invalide : elle ne peut pas etre dans le futur."
            )
        if date_vers < inscription.date_inscription:
            raise DateInvalideError(
                "Date de versement invalide : elle ne peut pas preceder la date d'inscription "
                f"({inscription.date_inscription.strftime('%d/%m/%Y')})."
            )

        total_actuel = self.stockage.total_verse_inscription(inscription.numero)
        reste_a_payer = inscription.frais_dus - total_actuel

        if isinstance(montant, bool) or not isinstance(montant, int) or montant <= 0:
            raise MontantInvalideError(
                "Le montant du versement doit etre un entier strictement positif en FCFA."
            )

        # R4 : le total verse ne depasse jamais les frais dus.
        if montant > reste_a_payer:
            raise DepassementFraisError(
                f"Versement refuse : le montant ({montant} FCFA) depasse le reste a payer ({reste_a_payer} FCFA)."
            )

        if numero is not None and numero.strip():
            numero_final = numero.strip().upper()
            if self.stockage.obtenir_versement(numero_final) is not None:
                raise RahmaError(
                    f"Un versement avec le numero {numero_final} existe deja."
                )
        else:
            ordre_ver = self.stockage.prochain_ordre_versement()
            numero_final = FORMAT_VERSEMENT.format(ordre=ordre_ver)

        if numero_recu is not None and numero_recu.strip():
            recu_final = numero_recu.strip().upper()
        else:
            ordre_rec = self.stockage.prochain_ordre_recu()
            recu_final = FORMAT_RECU.format(ordre=ordre_rec)

        tranches_avant = calculer_tranches(
            inscription.frais_dus,
            inscription.date_inscription,
            total_actuel,
            reference,
        )

        versement = Versement(
            numero=numero_final,
            numero_inscription=inscription.numero,
            montant=montant,
            date_versement=date_vers,
            mode_paiement=mode_paiement,
            numero_recu=recu_final,
            aujourd_hui=reference,
        )

        nouveau_total = total_actuel + montant
        nouveau_statut = determiner_statut_inscription(
            inscription.frais_dus,
            nouveau_total,
        )
        self.stockage.ajouter_versement(versement, nouveau_statut)

        tranches_apres = calculer_tranches(
            inscription.frais_dus,
            inscription.date_inscription,
            nouveau_total,
            reference,
        )
        reglees_maintenant = tuple(
            t_apres.rang
            for t_avant, t_apres in zip(tranches_avant, tranches_apres, strict=True)
            if t_avant.etat != EtatTranche.REGLEE and t_apres.etat == EtatTranche.REGLEE
        )

        situation = self.obtenir_situation(inscription.numero, aujourd_hui=reference)
        return versement, reglees_maintenant, situation

    def modifier_versement(
        self,
        numero_versement: str,
        nouveau_montant: int | None = None,
        nouvelle_date: date | None = None,
        nouveau_mode: ModePaiement | None = None,
        aujourd_hui: date | None = None,
    ) -> tuple[Versement, tuple[int, ...], SituationInscription]:
        """Modifie un versement (R16), recalcule le statut et journalise l'operation."""
        reference = self._date_ref(aujourd_hui)
        cle = numero_versement.strip().upper()
        ancien = self.stockage.obtenir_versement(cle)
        if ancien is None:
            raise VersementIntrouvableError(
                f"Aucun versement trouve avec le numero {cle}."
            )

        inscription = self.obtenir_inscription(ancien.numero_inscription)
        montant_final = ancien.montant if nouveau_montant is None else nouveau_montant
        date_finale = ancien.date_versement if nouvelle_date is None else nouvelle_date
        mode_final = ancien.mode_paiement if nouveau_mode is None else nouveau_mode

        # R3 et R12 : montant > 0 et date comprise entre l'inscription et aujourd'hui.
        if (
            isinstance(montant_final, bool)
            or not isinstance(montant_final, int)
            or montant_final <= 0
        ):
            raise MontantInvalideError(
                "Le montant du versement doit etre un entier strictement positif en FCFA."
            )
        if date_finale > reference:
            raise DateInvalideError(
                "Date de versement invalide : elle ne peut pas etre dans le futur."
            )
        if date_finale < inscription.date_inscription:
            raise DateInvalideError(
                "Date de versement invalide : elle ne peut pas preceder la date d'inscription "
                f"({inscription.date_inscription.strftime('%d/%m/%Y')})."
            )

        # R4 : le nouveau total (sans compter l'ancien montant) ne depasse pas frais_dus.
        total_actuel = self.stockage.total_verse_inscription(inscription.numero)
        total_sans_ancien = total_actuel - ancien.montant
        max_autorise = inscription.frais_dus - total_sans_ancien
        if montant_final > max_autorise:
            raise DepassementFraisError(
                f"Modification refusee : le montant ({montant_final} FCFA) depasse le maximum "
                f"autorise ({max_autorise} FCFA)."
            )

        versement_maj = Versement(
            numero=ancien.numero,
            numero_inscription=ancien.numero_inscription,
            montant=montant_final,
            date_versement=date_finale,
            mode_paiement=mode_final,
            numero_recu=ancien.numero_recu,
            aujourd_hui=reference,
        )

        nouveau_total = total_sans_ancien + montant_final
        nouveau_statut = determiner_statut_inscription(
            inscription.frais_dus,
            nouveau_total,
        )
        self.stockage.modifier_versement(versement_maj, nouveau_statut)

        # Journalisation obligatoire de la correction (ancienne et nouvelle valeur).
        journal.info(
            "Correction versement %s (recu %s) : montant %s -> %s FCFA | "
            "date %s -> %s | mode %s -> %s | statut %s -> %s",
            ancien.numero,
            ancien.numero_recu,
            ancien.montant,
            versement_maj.montant,
            ancien.date_versement.strftime("%d/%m/%Y"),
            versement_maj.date_versement.strftime("%d/%m/%Y"),
            ancien.mode_paiement.value,
            versement_maj.mode_paiement.value,
            inscription.statut.value,
            nouveau_statut.value,
        )

        tranches_apres = calculer_tranches(
            inscription.frais_dus,
            inscription.date_inscription,
            nouveau_total,
            reference,
        )
        reglees_apres = tuple(
            t.rang for t in tranches_apres if t.etat == EtatTranche.REGLEE
        )
        situation = self.obtenir_situation(inscription.numero, aujourd_hui=reference)
        return versement_maj, reglees_apres, situation

    def obtenir_situation(
        self,
        numero_inscription: str,
        aujourd_hui: date | None = None,
    ) -> SituationInscription:
        """Construit la fiche complete d'une inscription."""
        reference = self._date_ref(aujourd_hui)
        inscription = self.obtenir_inscription(numero_inscription)
        etudiant = self.obtenir_etudiant(inscription.matricule)
        filiere = self.obtenir_filiere(inscription.code_filiere)
        versements = self.stockage.lister_versements(inscription.numero)
        total_verse = sum(v.montant for v in versements)
        tranches = calculer_tranches(
            inscription.frais_dus,
            inscription.date_inscription,
            total_verse,
            reference,
        )
        return SituationInscription(
            etudiant=etudiant,
            filiere=filiere,
            inscription=inscription,
            tranches=tuple(tranches),
            total_verse=total_verse,
            reste_a_payer=max(0, inscription.frais_dus - total_verse),
            versements=tuple(versements),
        )

    def obtenir_situations_etudiant(
        self,
        matricule: str,
        aujourd_hui: date | None = None,
    ) -> list[SituationInscription]:
        """Retourne toutes les situations d'inscription d'un etudiant."""
        reference = self._date_ref(aujourd_hui)
        etudiant = self.obtenir_etudiant(matricule)
        inscriptions = [
            ins
            for ins in self.stockage.lister_inscriptions()
            if ins.matricule == etudiant.matricule
        ]
        return [
            self.obtenir_situation(ins.numero, aujourd_hui=reference)
            for ins in inscriptions
        ]

    def filtrer_versements(
        self,
        filtre: FiltreRecherche | None = None,
        aujourd_hui: date | None = None,
    ) -> list[Versement]:
        """Filtre et trie les versements avec le filtre unifie."""
        reference = self._date_ref(aujourd_hui)
        crit = filtre if filtre is not None else FiltreRecherche()
        versements = self.stockage.lister_versements()
        inscriptions_par_num = {
            ins.numero: ins for ins in self.stockage.lister_inscriptions()
        }
        etudiants_par_mat = {e.matricule: e for e in self.stockage.lister_etudiants()}

        resultat: list[Versement] = []
        for vers in versements:
            if (
                crit.mode_paiement is not None
                and vers.mode_paiement != crit.mode_paiement
            ):
                continue
            if (
                crit.date_versement_debut is not None
                and vers.date_versement < crit.date_versement_debut
            ):
                continue
            if (
                crit.date_versement_fin is not None
                and vers.date_versement > crit.date_versement_fin
            ):
                continue

            ins = inscriptions_par_num.get(vers.numero_inscription)
            if ins is None or not self._inscription_correspond_criteres(ins, crit):
                continue
            etu = etudiants_par_mat.get(ins.matricule)
            if etu is None:
                continue
            if crit.texte:
                mot = crit.texte.strip().lower()
                if mot not in etu.nom.lower() and mot not in etu.prenom.lower():
                    continue
            if crit.matricule and crit.matricule.strip().upper() not in etu.matricule:
                continue
            if crit.sexe is not None and etu.sexe != crit.sexe:
                continue
            age_etu = etu.age(reference)
            if crit.age_min is not None and age_etu < crit.age_min:
                continue
            if crit.age_max is not None and age_etu > crit.age_max:
                continue
            if (
                crit.date_naissance_debut is not None
                and etu.date_naissance < crit.date_naissance_debut
            ):
                continue
            if (
                crit.date_naissance_fin is not None
                and etu.date_naissance > crit.date_naissance_fin
            ):
                continue
            resultat.append(vers)

        if crit.tri == "montant":
            resultat.sort(key=lambda v: v.montant, reverse=crit.decroissant)
        elif crit.tri == "mode":
            resultat.sort(key=lambda v: v.mode_paiement.value, reverse=crit.decroissant)
        elif crit.tri == "numero":
            resultat.sort(key=lambda v: v.numero, reverse=crit.decroissant)
        else:
            resultat.sort(
                key=lambda v: (v.date_versement, v.numero),
                reverse=crit.decroissant,
            )
        return resultat

    def lister_tranches_en_retard(
        self,
        annee_universitaire: str | None = None,
        aujourd_hui: date | None = None,
    ) -> list[LigneRetard]:
        """Retourne toutes les tranches EN_RETARD a la date de reference."""
        reference = self._date_ref(aujourd_hui)
        if annee_universitaire is not None:
            valider_annee_universitaire(annee_universitaire)

        inscriptions = self.stockage.lister_inscriptions()
        etudiants_par_mat = {e.matricule: e for e in self.stockage.lister_etudiants()}
        filieres_par_code = {f.code: f for f in self.stockage.lister_filieres()}
        versements = self.stockage.lister_versements()

        totaux_par_inscr: dict[str, int] = {}
        for vers in versements:
            totaux_par_inscr[vers.numero_inscription] = (
                totaux_par_inscr.get(vers.numero_inscription, 0) + vers.montant
            )

        lignes: list[LigneRetard] = []
        for ins in inscriptions:
            if (
                annee_universitaire is not None
                and ins.annee_universitaire != annee_universitaire
            ):
                continue
            if ins.statut == StatutInscription.SOLDEE:
                continue
            etu = etudiants_par_mat.get(ins.matricule)
            fil = filieres_par_code.get(ins.code_filiere)
            if etu is None or fil is None:
                continue

            total_verse = totaux_par_inscr.get(ins.numero, 0)
            tranches = calculer_tranches(
                ins.frais_dus,
                ins.date_inscription,
                total_verse,
                reference,
            )
            for tranche in tranches:
                if tranche.etat == EtatTranche.EN_RETARD:
                    montant_retard = max(0, tranche.seuil - total_verse)
                    lignes.append(
                        LigneRetard(
                            matricule=etu.matricule,
                            nom=etu.nom,
                            prenom=etu.prenom,
                            telephone=etu.telephone,
                            code_filiere=fil.code,
                            nom_filiere=fil.nom,
                            annee_universitaire=ins.annee_universitaire,
                            numero_inscription=ins.numero,
                            rang_tranche=tranche.rang,
                            date_echeance=tranche.echeance,
                            jours_retard=(reference - tranche.echeance).days,
                            montant_en_retard=montant_retard,
                        )
                    )

        lignes.sort(
            key=lambda lig: (lig.jours_retard, lig.montant_en_retard),
            reverse=True,
        )
        return lignes

    def apercu_versements(
        self,
        aujourd_hui: date | None = None,
    ) -> ApercuVersements:
        """Calcule les compteurs de tranches et statuts pour le menu versements."""
        reference = self._date_ref(aujourd_hui)
        inscriptions = self.stockage.lister_inscriptions()
        versements = self.stockage.lister_versements()

        totaux_par_inscr: dict[str, int] = {}
        for vers in versements:
            totaux_par_inscr[vers.numero_inscription] = (
                totaux_par_inscr.get(vers.numero_inscription, 0) + vers.montant
            )

        retards = 0
        a_venir = 0
        alertes = 0
        reglees = 0
        soldees = 0
        en_attente = 0

        for ins in inscriptions:
            if ins.statut == StatutInscription.SOLDEE:
                soldees += 1
            elif ins.statut == StatutInscription.EN_ATTENTE:
                en_attente += 1

            total_verse = totaux_par_inscr.get(ins.numero, 0)
            tranches = calculer_tranches(
                ins.frais_dus,
                ins.date_inscription,
                total_verse,
                reference,
            )
            for tranche in tranches:
                if tranche.etat == EtatTranche.EN_RETARD:
                    retards += 1
                elif tranche.etat == EtatTranche.REGLEE:
                    reglees += 1
                else:
                    a_venir += 1
                    if tranche.alerte_bientot:
                        alertes += 1

        return ApercuVersements(
            tranches_en_retard=retards,
            tranches_a_venir=a_venir,
            alertes_bientot=alertes,
            tranches_reglees=reglees,
            inscriptions_soldees=soldees,
            inscriptions_en_attente=en_attente,
        )
