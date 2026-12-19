"""Generation et reimpression des recus de versement numerotes.

Chaque versement accepte produit automatiquement un recu texte
enregistre dans sorties/recus/REC-000001.txt.
"""

from datetime import date
from pathlib import Path

from rahma.constantes import DOSSIER_RECUS, FORMAT_DATE_AFFICHAGE
from rahma.erreurs import GenerationRecuError, VersementIntrouvableError
from rahma.modeles import SituationInscription, Versement
from rahma.service import ServiceRahma


def _formater_fcfa(montant: int) -> str:
    """Formate un montant entier avec des espaces comme separateurs de milliers."""
    return f"{montant:,}".replace(",", " ") + " FCFA"


def formater_recu(
    situation: SituationInscription,
    versement: Versement,
    tranches_reglees: tuple[int, ...] = (),
    corrige_le: date | None = None,
) -> str:
    """Construit le texte complet d'un recu de versement."""
    if tranches_reglees:
        texte_tranches = ", ".join(f"Tranche {r}" for r in tranches_reglees)
    else:
        texte_tranches = "Avance sur tranche en cours"

    lignes = [
        "==================================================",
        "           RAHMA - RECU DE VERSEMENT              ",
        "==================================================",
        f"Numero de recu       : {versement.numero_recu}",
        f"Numero de versement  : {versement.numero}",
        f"Date du versement    : {versement.date_versement.strftime(FORMAT_DATE_AFFICHAGE)}",
    ]
    if corrige_le is not None:
        lignes.append(
            f"Mention              : CORRIGE le {corrige_le.strftime(FORMAT_DATE_AFFICHAGE)}"
        )
    lignes.extend(
        [
            "--------------------------------------------------",
            f"Etudiant             : {situation.etudiant.nom} {situation.etudiant.prenom}",
            f"Matricule            : {situation.etudiant.matricule}",
            f"Filiere              : {situation.filiere.code} - {situation.filiere.nom}",
            f"Annee universitaire  : {situation.inscription.annee_universitaire}",
            f"Inscription          : {situation.inscription.numero}",
            "--------------------------------------------------",
            f"Montant verse        : {_formater_fcfa(versement.montant)}",
            f"Mode de paiement     : {versement.mode_paiement.value}",
            f"Tranches reglees     : {texte_tranches}",
            f"Total verse cumule   : {_formater_fcfa(situation.total_verse)}",
            f"Reste a payer        : {_formater_fcfa(situation.reste_a_payer)}",
            f"Statut inscription   : {situation.inscription.statut.value}",
            "==================================================",
        ]
    )
    return "\n".join(lignes) + "\n"


def enregistrer_recu(
    situation: SituationInscription,
    versement: Versement,
    dossier_sorties: Path,
    tranches_reglees: tuple[int, ...] = (),
    corrige_le: date | None = None,
) -> Path:
    """Genere le recu et l'enregistre dans sorties/recus/<numero_recu>.txt."""
    dossier_recus = dossier_sorties / DOSSIER_RECUS
    try:
        dossier_recus.mkdir(parents=True, exist_ok=True)
        chemin_recu = dossier_recus / f"{versement.numero_recu}.txt"
        contenu = formater_recu(
            situation,
            versement,
            tranches_reglees,
            corrige_le=corrige_le,
        )
        chemin_recu.write_text(contenu, encoding="utf-8")
        return chemin_recu
    except OSError as erreur:
        raise GenerationRecuError(
            f"Impossible d'enregistrer le recu {versement.numero_recu}."
        ) from erreur


def reimprimer_recu(
    service: ServiceRahma,
    numero_versement: str,
    dossier_sorties: Path | None = None,
    aujourd_hui: date | None = None,
) -> tuple[str, Path | None]:
    """Reconstruit et reimprime un recu a partir d'un numero de versement."""
    versement = service.stockage.obtenir_versement(numero_versement.strip().upper())
    if versement is None:
        raise VersementIntrouvableError(
            f"Aucun versement trouve avec le numero {numero_versement.strip().upper()}."
        )
    situation = service.obtenir_situation(
        versement.numero_inscription,
        aujourd_hui=aujourd_hui,
    )
    texte = formater_recu(situation, versement)
    chemin: Path | None = None
    if dossier_sorties is not None:
        chemin = enregistrer_recu(situation, versement, dossier_sorties)
    return texte, chemin
