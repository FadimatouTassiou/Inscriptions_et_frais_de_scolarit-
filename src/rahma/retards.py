"""Tache automatique hebdomadaire : export CSV des etudiants en retard.

Ce script est separe du menu interactif et ne affiche aucun message d'accueil.
Codes de retour : 0 en cas de succes (meme liste vide), 1 en cas d'erreur.
"""

import argparse
import logging
import sys
from datetime import date, datetime
from pathlib import Path

from rahma.constantes import (
    DOSSIER_DONNEES,
    DOSSIER_SORTIES,
    FORMAT_DATE_ISO,
    NOM_BASE_SQLITE,
    NOM_FICHIER_LOG,
)
from rahma.erreurs import RahmaError
from rahma.fichiers import exporter_tranches_retard_csv
from rahma.service import ServiceRahma
from rahma.stockage_sqlite import StockageSQLite


def _configurer_journal(chemin_log: Path) -> logging.Logger:
    """Configure le journal dans sorties/rahma.log (niveaux INFO et ERROR)."""
    chemin_log.parent.mkdir(parents=True, exist_ok=True)
    journal = logging.getLogger("rahma.retards")
    journal.setLevel(logging.INFO)
    journal.handlers.clear()

    gestionnaire = logging.FileHandler(chemin_log, encoding="utf-8")
    gestionnaire.setLevel(logging.INFO)
    formateur = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s : %(message)s")
    gestionnaire.setFormatter(formateur)
    journal.addHandler(gestionnaire)
    return journal


def _construire_parseur() -> argparse.ArgumentParser:
    """Construit le parseur d'options en ligne de commande."""
    parseur = argparse.ArgumentParser(
        prog="rahma-retards",
        description="Exporte en CSV la liste des tranches en retard de paiement.",
    )
    parseur.add_argument(
        "--sortie",
        type=str,
        default=None,
        help="Dossier ou fichier CSV de sortie (defaut : sorties/retards-AAAA-MM-JJ.csv).",
    )
    parseur.add_argument(
        "--date",
        type=str,
        default=None,
        help="Date de reference AAAA-MM-JJ (defaut : aujourd'hui).",
    )
    parseur.add_argument(
        "--base",
        type=str,
        default=None,
        help="Chemin vers la base SQLite (defaut : donnees/rahma.db).",
    )
    return parseur


def _resoudre_chemin_sortie(sortie_arg: str | None, reference: date) -> Path:
    """Determine le chemin complet du fichier CSV a produire."""
    nom_defaut = f"retards-{reference.strftime(FORMAT_DATE_ISO)}.csv"
    if sortie_arg is None:
        return Path(DOSSIER_SORTIES) / nom_defaut
    candidat = Path(sortie_arg)
    if candidat.suffix.lower() != ".csv":
        return candidat / nom_defaut
    return candidat


def main(argv: list[str] | None = None) -> int:
    """Point d'entree de la tache automatique rahma-retards."""
    parseur = _construire_parseur()
    args = parseur.parse_args(argv)

    chemin_sortie_log = Path(DOSSIER_SORTIES) / NOM_FICHIER_LOG
    journal = _configurer_journal(chemin_sortie_log)

    try:
        if args.date is not None:
            try:
                reference = datetime.strptime(args.date, FORMAT_DATE_ISO).date()
            except ValueError as erreur:
                journal.error("Date --date invalide (%s) : %s", args.date, erreur)
                return 1
        else:
            reference = date.today()

        chemin_base = (
            Path(args.base)
            if args.base is not None
            else Path(DOSSIER_DONNEES) / NOM_BASE_SQLITE
        )
        if not chemin_base.exists() or not chemin_base.is_file():
            journal.error("Base SQLite introuvable : %s", chemin_base)
            return 1

        chemin_csv = _resoudre_chemin_sortie(args.sortie, reference)

        stockage = StockageSQLite(chemin_base)
        try:
            stockage.initialiser()
            service = ServiceRahma(stockage)
            lignes = service.lister_tranches_en_retard(aujourd_hui=reference)
            exporter_tranches_retard_csv(lignes, chemin_csv)
            journal.info(
                "Export des retards termine : %d ligne(s) ecrite(s) dans %s.",
                len(lignes),
                chemin_csv,
            )
        finally:
            stockage.fermer()
        return 0
    except (RahmaError, OSError) as erreur:
        journal.error("Echec de la tache rahma-retards : %s", erreur)
        return 1


if __name__ == "__main__":
    sys.exit(main())
