from unittest.mock import Mock

import pytest

from app.database import get_db


def test_get_db_yields_session_and_closes_it(monkeypatch):
    session = Mock()
    monkeypatch.setattr("app.database.SessionLocal", Mock(return_value=session))
    dependency = get_db()

    assert next(dependency) is session
    with pytest.raises(StopIteration):
        next(dependency)
    session.close.assert_called_once_with()
