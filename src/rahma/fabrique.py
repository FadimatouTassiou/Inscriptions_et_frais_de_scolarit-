"""Pattern Fabrique pour creer le systeme de stockage de Rahma.

Ce module isole le choix concret du stockage (SQLite par defaut)
et prepare les dossiers indispensables au premier lancement.
"""

from pathlib import Path

from rahma.constantes import (
    DOSSIER_DONNEES,
    DOSSIER_RECUS,
    DOSSIER_SORTIES,
    NOM_BASE_SQLITE,
)
from rahma.erreurs import RahmaError
from rahma.stockage import Stockage
from rahma.stockage_sqlite import StockageSQLite


def preparer_dossiers(racine: Path | None = None) -> tuple[Path, Path]:
    """Cree les dossiers donnees/, sorties/ et sorties/recus/ s'ils n'existent pas."""
    base = racine if racine is not None else Path.cwd()
    dossier_donnees = base / DOSSIER_DONNEES
    dossier_sorties = base / DOSSIER_SORTIES
    dossier_recus = dossier_sorties / DOSSIER_RECUS

    dossier_donnees.mkdir(parents=True, exist_ok=True)
    dossier_sorties.mkdir(parents=True, exist_ok=True)
    dossier_recus.mkdir(parents=True, exist_ok=True)
    return dossier_donnees, dossier_sorties


def creer_stockage(
    type_stockage: str = "sqlite",
    chemin_base: Path | None = None,
    racine: Path | None = None,
) -> Stockage:
    """Fabrique et initialise un stockage pret a l'emploi."""
    choix = type_stockage.strip().lower()
    if choix != "sqlite":
        raise RahmaError(
            f"Type de stockage inconnu : '{type_stockage}'. Utilisez 'sqlite'."
        )
    dossier_donnees, _ = preparer_dossiers(racine=racine)
    chemin = (
        chemin_base if chemin_base is not None else (dossier_donnees / NOM_BASE_SQLITE)
    )
    stockage = StockageSQLite(chemin)
    stockage.initialiser()
    return stockage
