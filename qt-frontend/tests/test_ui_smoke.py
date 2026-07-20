from PyQt5.QtWidgets import QMessageBox

from tripmate_qt.controllers.travel_session import TravelSessionController
from tripmate_qt.domain.models import Session
from tripmate_qt.views.main_window import MainWindow


class NoopApi:
    def cancel_all(self):
        pass


def test_workspace_has_three_resizable_columns(qapp):
    window = MainWindow(TravelSessionController(NoopApi()))
    window.show()

    assert window.minimumWidth() == 960
    assert window.splitter.count() == 3
    assert window.chat_pane.composer.accessibleName() == "旅行需求输入框"


def test_confirming_delete_dispatches_to_controller(qapp, monkeypatch):
    controller = TravelSessionController(NoopApi())
    controller.sessions = [Session(4, "待删除行程", None, "2026-01-01", "2026-01-01")]
    window = MainWindow(controller)
    deleted: list[int] = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.Yes)
    monkeypatch.setattr(controller, "remove_session", deleted.append)

    window._confirm_delete(4)

    assert deleted == [4]
