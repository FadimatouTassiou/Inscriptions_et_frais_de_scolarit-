"""Fonctions pures pour les annees universitaires et le calcul des tranches.

Ce module utilise uniquement la bibliotheque standard (calendar et datetime).
Les fonctions recoivent toujours la date de reference en parametre pour
faciliter les tests sans dependre de la date systeme.
"""

import calendar
from datetime import date

from rahma.constantes import (
    JOURS_ALERTE,
    MOIS_DEBUT_ANNEE,
    MOIS_PAR_TRANCHE,
)
from rahma.modeles import (
    EtatTranche,
    StatutInscription,
    Tranche,
    valider_annee_universitaire,
)


def ajouter_mois(date_depart: date, nombre_mois: int) -> date:
    """Ajoute un nombre entier de mois a une date en gerant les fins de mois.

    Exemple : 30 novembre + 3 mois donne 28 fevrier (ou 29 si annee bissextile).
    """
    mois_total = (date_depart.month - 1) + nombre_mois
    nouvelle_annee = date_depart.year + mois_total // 12
    nouveau_mois = (mois_total % 12) + 1
    dernier_jour_mois = calendar.monthrange(nouvelle_annee, nouveau_mois)[1]
    nouveau_jour = min(date_depart.day, dernier_jour_mois)
    return date(nouvelle_annee, nouveau_mois, nouveau_jour)


def annee_universitaire_en_cours(aujourd_hui: date) -> str:
    """Calcule l'annee universitaire en cours d'apres la date du jour et MOIS_DEBUT_ANNEE."""
    if aujourd_hui.month >= MOIS_DEBUT_ANNEE:
        debut = aujourd_hui.year
    else:
        debut = aujourd_hui.year - 1
    return f"{debut}-{debut + 1}"


def annee_universitaire_suivante(annee: str) -> str:
    """Retourne l'annee universitaire qui suit directement celle passee en parametre."""
    valide = valider_annee_universitaire(annee)
    debut = int(valide.split("-")[0]) + 1
    return f"{debut}-{debut + 1}"


def bornes_annee_universitaire(annee: str) -> tuple[date, date]:
    """Retourne (date_debut, date_fin) d'une annee universitaire donnee.

    Si MOIS_DEBUT_ANNEE vaut 10, l'annee "2025-2026" va du 01/10/2025 au 30/09/2026.
    """
    valide = valider_annee_universitaire(annee)
    debut_str, fin_str = valide.split("-")
    annee_debut = int(debut_str)
    annee_fin = int(fin_str)
    date_debut = date(annee_debut, MOIS_DEBUT_ANNEE, 1)
    mois_fin = 12 if MOIS_DEBUT_ANNEE == 1 else MOIS_DEBUT_ANNEE - 1
    annee_calendrier_fin = annee_debut if MOIS_DEBUT_ANNEE == 1 else annee_fin
    dernier_jour = calendar.monthrange(annee_calendrier_fin, mois_fin)[1]
    date_fin = date(annee_calendrier_fin, mois_fin, dernier_jour)
    return date_debut, date_fin


def calculer_seuils_tranches(frais_dus: int) -> tuple[int, int, int]:
    """Calcule les seuils cumulatifs des 3 tranches selon la regle R14.

    Tranche 1 = frais // 3
    Tranche 2 = (2 * frais) // 3
    Tranche 3 = frais (elle absorbe le reste de la division entiere).
    """
    seuil_1 = frais_dus // 3
    seuil_2 = (2 * frais_dus) // 3
    seuil_3 = frais_dus
    return seuil_1, seuil_2, seuil_3


def calculer_tranches(
    frais_dus: int,
    date_inscription: date,
    total_verse: int,
    aujourd_hui: date,
) -> list[Tranche]:
    """Calcule les 3 tranches d'une inscription sans jamais les stocker."""
    seuils = calculer_seuils_tranches(frais_dus)
    tranches: list[Tranche] = []

    for indice, seuil in enumerate(seuils, start=1):
        echeance = ajouter_mois(date_inscription, indice * MOIS_PAR_TRANCHE)
        if total_verse >= seuil:
            etat = EtatTranche.REGLEE
            alerte = False
        elif aujourd_hui > echeance:
            etat = EtatTranche.EN_RETARD
            alerte = False
        else:
            etat = EtatTranche.A_VENIR
            jours_restants = (echeance - aujourd_hui).days
            alerte = 0 <= jours_restants <= JOURS_ALERTE

        tranches.append(
            Tranche(
                rang=indice,
                echeance=echeance,
                seuil=seuil,
                etat=etat,
                alerte_bientot=alerte,
            )
        )
    return tranches


def determiner_statut_inscription(
    frais_dus: int,
    total_verse: int,
) -> StatutInscription:
    """Calcule le statut d'une inscription selon la regle R5."""
    seuil_1, _, seuil_3 = calculer_seuils_tranches(frais_dus)
    if total_verse >= seuil_3:
        return StatutInscription.SOLDEE
    if total_verse >= seuil_1:
        return StatutInscription.VALIDEE
    return StatutInscription.EN_ATTENTE
