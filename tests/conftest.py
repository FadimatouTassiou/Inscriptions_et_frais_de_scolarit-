"""Fixtures partagees pour tous les tests pytest de Rahma."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from rahma.service import ServiceRahma
from rahma.stockage_sqlite import StockageSQLite


@pytest.fixture
def date_reference() -> date:
    """Date fixe utilisee dans les tests pour ne jamais dependre de la date systeme."""
    return date(2026, 10, 15)


@pytest.fixture
def stockage_temp(tmp_path: Path) -> Iterator[StockageSQLite]:
    """Cree une base SQLite temporaire isolee pour chaque test."""
    stockage = StockageSQLite(tmp_path / "rahma_test.db")
    stockage.initialiser()
    try:
        yield stockage
    finally:
        stockage.fermer()


@pytest.fixture
def service_temp(stockage_temp: StockageSQLite) -> ServiceRahma:
    """Fournit un service metier branche sur une base SQLite temporaire."""
    return ServiceRahma(stockage_temp)
