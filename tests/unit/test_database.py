from unittest.mock import MagicMock, patch

import psycopg
import pytest

from fortress.infrastructure.database.connection import (
    get_connection,
    get_database_url,
)
from fortress.infrastructure.database.health import check_database_connection


def test_database_url_requires_configuration(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with patch("fortress.infrastructure.database.connection.load_dotenv"):
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            get_database_url()


def test_get_connection_uses_database_url(monkeypatch):
    url = "postgresql://test:test@localhost:5433/test"
    monkeypatch.setenv("DATABASE_URL", url)

    with patch("fortress.infrastructure.database.connection.psycopg.connect") as mock_connect:
        get_connection()

    mock_connect.assert_called_once_with(url, connect_timeout=5)


def test_health_check_returns_true():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.fetchone.return_value = (1,)

    with patch("fortress.infrastructure.database.health.get_connection") as mock_get_connection:
        mock_get_connection.return_value.__enter__.return_value = mock_connection

        assert check_database_connection() is True


def test_health_check_returns_false_on_failure():
    with patch(
        "fortress.infrastructure.database.health.get_connection",
        side_effect=psycopg.OperationalError("Connection refused"),
    ):
        assert check_database_connection() is False
