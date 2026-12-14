"""Objets du domaine metier et validations de l'application Rahma.

Ce module contient uniquement les structures de donnees (enumerations,
dataclasses et classes metier). Il ne contient jamais de print, d'input
ni de requete SQL.
"""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from rahma.constantes import (
    AGE_MAX,
    AGE_MIN,
    FRAIS_MAX,
    FRAIS_MIN,
    LONGUEUR_CODE_FILIERE_MAX,
    LONGUEUR_CODE_FILIERE_MIN,
    LONGUEUR_NOM_FILIERE_MAX,
    LONGUEUR_NOM_FILIERE_MIN,
    LONGUEUR_NOM_MAX,
    LONGUEUR_NOM_MIN,
    LONGUEUR_TEL_MAX,
    LONGUEUR_TEL_MIN,
)
from rahma.erreurs import (
    AnneeInvalideError,
    DateInvalideError,
    FraisInvalideError,
    MontantInvalideError,
    NomInvalideError,
    TelephoneInvalideError,
)


class StatutInscription(StrEnum):
    """Etats possibles d'une inscription administrative."""

    EN_ATTENTE = "EN_ATTENTE"
    VALIDEE = "VALIDEE"
    SOLDEE = "SOLDEE"


class Sexe(StrEnum):
    """Sexe d'un etudiant."""

    FEMININ = "FEMININ"
    MASCULIN = "MASCULIN"


class ModePaiement(StrEnum):
    """Modes de paiement acceptes pour un versement."""

    ESPECES = "ESPECES"
    WAVE = "WAVE"
    ORANGE_MONEY = "ORANGE_MONEY"
    VIREMENT = "VIREMENT"


class EtatTranche(StrEnum):
    """Etat calcule d'une tranche de paiement."""

    REGLEE = "REGLEE"
    A_VENIR = "A_VENIR"
    EN_RETARD = "EN_RETARD"


def valider_nom_personne(valeur: str, libelle: str = "Nom") -> str:
    """Nettoie et verifie un nom ou prenom d'etudiant.

    Autorise les lettres (avec ou sans accents saisis), espaces, tirets
    et apostrophes. Refuse les chiffres. Supprime les espaces inutiles
    et met une majuscule au debut de chaque mot.
    """
    texte = " ".join(valeur.strip().split())
    if not LONGUEUR_NOM_MIN <= len(texte) <= LONGUEUR_NOM_MAX:
        raise NomInvalideError(
            f"{libelle} invalide : entre {LONGUEUR_NOM_MIN} et {LONGUEUR_NOM_MAX} caracteres requis."
        )
    for caractere in texte:
        if not (caractere.isalpha() or caractere in {" ", "-", "'"}):
            raise NomInvalideError(
                f"{libelle} invalide : uniquement des lettres, espaces, tirets ou apostrophes (pas de chiffres)."
            )
    if not any(caractere.isalpha() for caractere in texte):
        raise NomInvalideError(
            f"{libelle} invalide : doit contenir au moins une lettre."
        )
    # Mettre une majuscule au debut de chaque mot (et apres un tiret ou apostrophe).
    mots_formates: list[str] = []
    for mot in texte.split(" "):
        parties_tiret = [
            "'".join(
                sous[0].upper() + sous[1:].lower() if sous else ""
                for sous in partie.split("'")
            )
            for partie in mot.split("-")
        ]
        mots_formates.append("-".join(parties_tiret))
    return " ".join(mots_formates)


def valider_telephone(valeur: str) -> str:
    """Nettoie et verifie un numero de telephone.

    Tolere les espaces et les points puis les supprime.
    Autorise un '+' en debut suivi de 8 a 15 chiffres uniquement.
    """
    nettoye = valeur.strip().replace(" ", "").replace(".", "")
    if not nettoye:
        raise TelephoneInvalideError(
            "Numero de telephone invalide : veuillez saisir entre 8 et 15 chiffres (exemple : +22790000001)."
        )
    prefixe = ""
    chiffres = nettoye
    if nettoye.startswith("+"):
        prefixe = "+"
        chiffres = nettoye[1:]
    if not chiffres or not all("0" <= c <= "9" for c in chiffres):
        raise TelephoneInvalideError(
            "Numero de telephone invalide : utilisez uniquement des chiffres, avec un '+' facultatif au debut."
        )
    if not LONGUEUR_TEL_MIN <= len(chiffres) <= LONGUEUR_TEL_MAX:
        raise TelephoneInvalideError(
            f"Numero de telephone invalide : entre {LONGUEUR_TEL_MIN} et {LONGUEUR_TEL_MAX} chiffres requis."
        )
    return prefixe + chiffres


def valider_code_filiere(valeur: str) -> str:
    """Verifie et met en majuscules le code d'une filiere."""
    code = valeur.strip().upper()
    if not LONGUEUR_CODE_FILIERE_MIN <= len(code) <= LONGUEUR_CODE_FILIERE_MAX:
        raise NomInvalideError(
            f"Code de filiere invalide : entre {LONGUEUR_CODE_FILIERE_MIN} et {LONGUEUR_CODE_FILIERE_MAX} caracteres requis."
        )
    if not all(c.isascii() and c.isalnum() for c in code):
        raise NomInvalideError(
            "Code de filiere invalide : uniquement des lettres et des chiffres (exemple : INFO)."
        )
    return code


def valider_nom_filiere(valeur: str) -> str:
    """Nettoie et verifie le nom d'une filiere."""
    nom = " ".join(valeur.strip().split())
    if not LONGUEUR_NOM_FILIERE_MIN <= len(nom) <= LONGUEUR_NOM_FILIERE_MAX:
        raise NomInvalideError(
            f"Nom de filiere invalide : entre {LONGUEUR_NOM_FILIERE_MIN} et {LONGUEUR_NOM_FILIERE_MAX} caracteres requis."
        )
    for caractere in nom:
        if not (caractere.isalnum() or caractere in {" ", "-"}):
            raise NomInvalideError(
                "Nom de filiere invalide : uniquement lettres, chiffres, espaces et tirets."
            )
    return nom


def valider_annee_universitaire(valeur: str) -> str:
    """Verifie la regle R10 : format AAAA-AAAA avec deuxieme annee = premiere + 1."""
    texte = valeur.strip()
    morceaux = texte.split("-")
    if len(morceaux) != 2:
        raise AnneeInvalideError(
            "Annee universitaire invalide : format attendu AAAA-AAAA (exemple : 2025-2026)."
        )
    debut_str, fin_str = morceaux
    if (
        len(debut_str) != 4
        or len(fin_str) != 4
        or not all("0" <= c <= "9" for c in debut_str)
        or not all("0" <= c <= "9" for c in fin_str)
    ):
        raise AnneeInvalideError(
            "Annee universitaire invalide : utilisez 4 chiffres de chaque cote du tiret (exemple : 2025-2026)."
        )
    debut = int(debut_str)
    fin = int(fin_str)
    if fin != debut + 1:
        raise AnneeInvalideError(
            "Annee universitaire invalide : la deuxieme annee doit suivre directement la premiere (exemple : 2025-2026)."
        )
    return f"{debut:04d}-{fin:04d}"


def calculer_age(date_naissance: date, aujourd_hui: date) -> int:
    """Calcule l'age exact en annees a une date de reference donnee."""
    deja_anniversaire = (aujourd_hui.month, aujourd_hui.day) >= (
        date_naissance.month,
        date_naissance.day,
    )
    age = aujourd_hui.year - date_naissance.year
    if not deja_anniversaire:
        age -= 1
    return age


def valider_date_naissance(date_naissance: date, aujourd_hui: date) -> date:
    """Verifie la regle R13 : pas dans le futur et age entre AGE_MIN et AGE_MAX."""
    if date_naissance > aujourd_hui:
        raise DateInvalideError(
            "Date de naissance invalide : elle ne peut pas etre dans le futur."
        )
    age = calculer_age(date_naissance, aujourd_hui)
    if not AGE_MIN <= age <= AGE_MAX:
        raise DateInvalideError(
            f"Date de naissance invalide : l'age de l'etudiant doit etre compris entre {AGE_MIN} et {AGE_MAX} ans."
        )
    return date_naissance


@dataclass(frozen=True)
class Tranche:
    """Une tranche de paiement calculee a la volee (jamais enregistree en base)."""

    rang: int
    echeance: date
    seuil: int
    etat: EtatTranche
    alerte_bientot: bool = False


@dataclass(frozen=True)
class FiltreRecherche:
    """Filtre unifie pour rechercher et trier etudiants, inscriptions et versements."""

    texte: str | None = None
    matricule: str | None = None
    sexe: Sexe | None = None
    code_filiere: str | None = None
    annee_universitaire: str | None = None
    age_min: int | None = None
    age_max: int | None = None
    date_naissance_debut: date | None = None
    date_naissance_fin: date | None = None
    date_inscription_debut: date | None = None
    date_inscription_fin: date | None = None
    date_versement_debut: date | None = None
    date_versement_fin: date | None = None
    mode_paiement: ModePaiement | None = None
    tri: str = "nom"
    decroissant: bool = False

    def __post_init__(self) -> None:
        # Verification de coherence des bornes du filtre.
        if (
            self.age_min is not None
            and self.age_max is not None
            and self.age_min > self.age_max
        ):
            raise MontantInvalideError(
                "Filtre invalide : l'age minimum doit etre inferieur ou egal a l'age maximum."
            )
        if (
            self.date_naissance_debut is not None
            and self.date_naissance_fin is not None
            and self.date_naissance_debut > self.date_naissance_fin
        ):
            raise DateInvalideError(
                "Filtre invalide : la date de naissance de debut doit preceder la date de fin."
            )
        if (
            self.date_inscription_debut is not None
            and self.date_inscription_fin is not None
            and self.date_inscription_debut > self.date_inscription_fin
        ):
            raise DateInvalideError(
                "Filtre invalide : la date d'inscription de debut doit preceder la date de fin."
            )
        if (
            self.date_versement_debut is not None
            and self.date_versement_fin is not None
            and self.date_versement_debut > self.date_versement_fin
        ):
            raise DateInvalideError(
                "Filtre invalide : la date de versement de debut doit preceder la date de fin."
            )
        if self.annee_universitaire is not None:
            valider_annee_universitaire(self.annee_universitaire)


class Filiere:
    """Une filiere d'etudes, avec ses frais de scolarite."""

    def __init__(
        self,
        code: str,
        nom: str,
        frais: int,
        description: str = "",
        date_creation: date | None = None,
    ) -> None:
        # On passe par les proprietes pour appliquer les verifications des la creation.
        self.code = code
        self.nom = nom
        self.frais = frais
        self.description = description
        self.date_creation = (
            date_creation if date_creation is not None else date.today()
        )

    @property
    def code(self) -> str:
        """Retourne le code unique de la filiere en majuscules."""
        return self._code

    @code.setter
    def code(self, valeur: str) -> None:
        self._code = valider_code_filiere(valeur)

    @property
    def nom(self) -> str:
        """Retourne le nom complet de la filiere."""
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        self._nom = valider_nom_filiere(valeur)

    @property
    def frais(self) -> int:
        """Retourne les frais de la filiere, en FCFA."""
        return self._frais

    @frais.setter
    def frais(self, valeur: int) -> None:
        # Regle R8 : les frais doivent rester entre le minimum et le maximum.
        if isinstance(valeur, bool) or not isinstance(valeur, int):
            raise FraisInvalideError("Les frais doivent etre un nombre entier en FCFA.")
        if not FRAIS_MIN <= valeur <= FRAIS_MAX:
            raise FraisInvalideError(
                f"Les frais doivent etre compris entre {FRAIS_MIN} et {FRAIS_MAX} FCFA."
            )
        self._frais = valeur

    @property
    def description(self) -> str:
        """Retourne la description facultative de la filiere."""
        return self._description

    @description.setter
    def description(self, valeur: str) -> None:
        # La description est facultative : une chaine vide est acceptee.
        self._description = " ".join(valeur.strip().split()) if valeur else ""


class Etudiant:
    """Un etudiant identifie par un matricule unique genere automatiquement."""

    def __init__(
        self,
        matricule: str,
        nom: str,
        prenom: str,
        sexe: Sexe,
        date_naissance: date,
        telephone: str,
        aujourd_hui: date | None = None,
    ) -> None:
        reference = aujourd_hui if aujourd_hui is not None else date.today()
        self.matricule = matricule
        self.nom = nom
        self.prenom = prenom
        self.sexe = sexe
        valider_date_naissance(date_naissance, reference)
        self._date_naissance = date_naissance
        self.telephone = telephone

    @property
    def matricule(self) -> str:
        """Retourne le matricule unique de l'etudiant."""
        return self._matricule

    @matricule.setter
    def matricule(self, valeur: str) -> None:
        nettoye = valeur.strip().upper()
        if not nettoye:
            raise NomInvalideError("Le matricule de l'etudiant ne peut pas etre vide.")
        self._matricule = nettoye

    @property
    def nom(self) -> str:
        """Retourne le nom de famille de l'etudiant."""
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        self._nom = valider_nom_personne(valeur, "Nom")

    @property
    def prenom(self) -> str:
        """Retourne le prenom de l'etudiant."""
        return self._prenom

    @prenom.setter
    def prenom(self, valeur: str) -> None:
        self._prenom = valider_nom_personne(valeur, "Prenom")

    @property
    def sexe(self) -> Sexe:
        """Retourne le sexe de l'etudiant."""
        return self._sexe

    @sexe.setter
    def sexe(self, valeur: Sexe) -> None:
        if not isinstance(valeur, Sexe):
            raise NomInvalideError("Sexe invalide : choisissez FEMININ ou MASCULIN.")
        self._sexe = valeur

    @property
    def date_naissance(self) -> date:
        """Retourne la date de naissance de l'etudiant."""
        return self._date_naissance

    def definir_date_naissance(self, valeur: date, aujourd_hui: date) -> None:
        """Met a jour la date de naissance en verifiant la regle R13."""
        valider_date_naissance(valeur, aujourd_hui)
        self._date_naissance = valeur

    @property
    def telephone(self) -> str:
        """Retourne le numero de telephone nettoye de l'etudiant."""
        return self._telephone

    @telephone.setter
    def telephone(self, valeur: str) -> None:
        self._telephone = valider_telephone(valeur)

    def age(self, aujourd_hui: date) -> int:
        """Retourne l'age de l'etudiant a la date de reference."""
        return calculer_age(self._date_naissance, aujourd_hui)


class Inscription:
    """Inscription administrative d'un etudiant dans une filiere pour une annee."""

    def __init__(
        self,
        numero: str,
        matricule: str,
        code_filiere: str,
        annee_universitaire: str,
        frais_dus: int,
        date_inscription: date,
        statut: StatutInscription = StatutInscription.EN_ATTENTE,
    ) -> None:
        self.numero = numero
        self.matricule = matricule
        self.code_filiere = code_filiere
        self.annee_universitaire = annee_universitaire
        self.frais_dus = frais_dus
        self.date_inscription = date_inscription
        self.statut = statut

    @property
    def numero(self) -> str:
        """Retourne le numero unique de l'inscription."""
        return self._numero

    @numero.setter
    def numero(self, valeur: str) -> None:
        nettoye = valeur.strip().upper()
        if not nettoye:
            raise NomInvalideError("Le numero d'inscription ne peut pas etre vide.")
        self._numero = nettoye

    @property
    def matricule(self) -> str:
        """Retourne le matricule de l'etudiant inscrit."""
        return self._matricule

    @matricule.setter
    def matricule(self, valeur: str) -> None:
        nettoye = valeur.strip().upper()
        if not nettoye:
            raise NomInvalideError("Le matricule associe a l'inscription est requis.")
        self._matricule = nettoye

    @property
    def code_filiere(self) -> str:
        """Retourne le code de la filiere choisie."""
        return self._code_filiere

    @code_filiere.setter
    def code_filiere(self, valeur: str) -> None:
        self._code_filiere = valider_code_filiere(valeur)

    @property
    def annee_universitaire(self) -> str:
        """Retourne l'annee universitaire au format AAAA-AAAA."""
        return self._annee_universitaire

    @annee_universitaire.setter
    def annee_universitaire(self, valeur: str) -> None:
        self._annee_universitaire = valider_annee_universitaire(valeur)

    @property
    def frais_dus(self) -> int:
        """Retourne les frais dus figes au moment de l'inscription."""
        return self._frais_dus

    @frais_dus.setter
    def frais_dus(self, valeur: int) -> None:
        if isinstance(valeur, bool) or not isinstance(valeur, int):
            raise FraisInvalideError("Les frais dus doivent etre un entier en FCFA.")
        if not FRAIS_MIN <= valeur <= FRAIS_MAX:
            raise FraisInvalideError(
                f"Les frais dus doivent etre compris entre {FRAIS_MIN} et {FRAIS_MAX} FCFA."
            )
        self._frais_dus = valeur

    @property
    def statut(self) -> StatutInscription:
        """Retourne le statut actuel de l'inscription."""
        return self._statut

    @statut.setter
    def statut(self, valeur: StatutInscription) -> None:
        if not isinstance(valeur, StatutInscription):
            raise NomInvalideError("Statut d'inscription invalide.")
        self._statut = valeur


class Versement:
    """Un paiement effectue pour une inscription donnee."""

    def __init__(
        self,
        numero: str,
        numero_inscription: str,
        montant: int,
        date_versement: date,
        mode_paiement: ModePaiement,
        numero_recu: str,
        aujourd_hui: date | None = None,
    ) -> None:
        self.numero = numero
        self.numero_inscription = numero_inscription
        self.montant = montant
        reference = aujourd_hui if aujourd_hui is not None else date.today()
        if date_versement > reference:
            raise DateInvalideError(
                "Date de versement invalide : elle ne peut pas etre dans le futur."
            )
        self.date_versement = date_versement
        self.mode_paiement = mode_paiement
        self.numero_recu = numero_recu

    @property
    def numero(self) -> str:
        """Retourne le numero unique du versement."""
        return self._numero

    @numero.setter
    def numero(self, valeur: str) -> None:
        nettoye = valeur.strip().upper()
        if not nettoye:
            raise NomInvalideError("Le numero de versement ne peut pas etre vide.")
        self._numero = nettoye

    @property
    def numero_inscription(self) -> str:
        """Retourne le numero de l'inscription concernee."""
        return self._numero_inscription

    @numero_inscription.setter
    def numero_inscription(self, valeur: str) -> None:
        nettoye = valeur.strip().upper()
        if not nettoye:
            raise NomInvalideError("Le numero d'inscription du versement est requis.")
        self._numero_inscription = nettoye

    @property
    def montant(self) -> int:
        """Retourne le montant entier du versement en FCFA."""
        return self._montant

    @montant.setter
    def montant(self, valeur: int) -> None:
        # Regle R3 : le montant d'un versement est strictement positif.
        if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur <= 0:
            raise MontantInvalideError(
                "Le montant du versement doit etre un entier strictement positif en FCFA."
            )
        self._montant = valeur

    @property
    def mode_paiement(self) -> ModePaiement:
        """Retourne le mode de paiement choisi."""
        return self._mode_paiement

    @mode_paiement.setter
    def mode_paiement(self, valeur: ModePaiement) -> None:
        if not isinstance(valeur, ModePaiement):
            raise MontantInvalideError("Mode de paiement invalide.")
        self._mode_paiement = valeur


@dataclass(frozen=True)
class SituationInscription:
    """Vue complete d'une inscription avec ses tranches et versements."""

    etudiant: Etudiant
    filiere: Filiere
    inscription: Inscription
    tranches: tuple[Tranche, ...]
    total_verse: int
    reste_a_payer: int
    versements: tuple[Versement, ...]


@dataclass(frozen=True)
class LigneRetard:
    """Information sur une tranche en retard pour l'affichage et l'export CSV."""

    matricule: str
    nom: str
    prenom: str
    telephone: str
    code_filiere: str
    nom_filiere: str
    annee_universitaire: str
    numero_inscription: str
    rang_tranche: int
    date_echeance: date
    jours_retard: int
    montant_en_retard: int
