from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QMessageBox

from tripmate_qt.controllers.travel_session import TravelSessionController
from tripmate_qt.domain.models import HistoryMessage, Session
from tripmate_qt.views.main_window import MainWindow
from tripmate_qt.widgets.message_bubble import MessageBubble, open_markdown_link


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


def test_message_bubble_renders_markdown_and_escapes_raw_html(qapp):
    bubble = MessageBubble(HistoryMessage(
        "message-1",
        "assistant",
        "## 推荐\n\n- 西湖\n- **灵隐寺**\n\n<script>alert('x')</script>",
        "text",
    ))

    html = bubble.content.text()

    assert bubble.content.textFormat() == Qt.RichText
    assert "<h2" in html
    assert "<ul" in html
    assert "font-weight:600" in html
    assert "&lt;script&gt;" in html
    assert "color:#1f2937" in html
    assert bubble.content.accessibleName() == "消息内容"


def test_markdown_links_reject_unsafe_schemes(qapp, monkeypatch):
    opened = []
    monkeypatch.setattr(
        "tripmate_qt.widgets.message_bubble.QDesktopServices.openUrl",
        lambda url: opened.append(url) or True,
    )

    assert open_markdown_link("javascript:alert(1)") is False
    assert open_markdown_link("https://example.com/trip") is True
    assert [url.toString() for url in opened] == ["https://example.com/trip"]
