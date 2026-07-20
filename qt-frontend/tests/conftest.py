import pytest

PyQtWidgets = pytest.importorskip("PyQt5.QtWidgets", reason="PyQt5 is required for Qt tests")


@pytest.fixture(scope="session")
def qapp():
    return PyQtWidgets.QApplication.instance() or PyQtWidgets.QApplication([])


@pytest.fixture
def sample_session_payload():
    return {
        "id": 1,
        "title": "杭州周末游",
        "destination": "杭州",
        "created_at": "2026-01-01T00:00:00",
        "updated_at": "2026-01-01T00:00:00",
    }
