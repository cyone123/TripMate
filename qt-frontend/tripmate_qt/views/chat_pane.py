from __future__ import annotations

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from tripmate_qt.domain.models import HistoryMessage, Session
from tripmate_qt.widgets.message_bubble import MessageBubble
from tripmate_qt.widgets.message_composer import MessageComposer


class ChatPane(QFrame):
    send_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("chatPane")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        self.title = QLabel("选择一个旅行会话")
        self.title.setObjectName("paneTitle")
        layout.addWidget(self.title)
        self.status = QLabel("")
        self.status.setObjectName("chatStatus")
        layout.addWidget(self.status)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.message_container = QWidget()
        self.message_layout = QVBoxLayout(self.message_container)
        self.message_layout.setContentsMargins(2, 6, 2, 6)
        self.message_layout.setSpacing(8)
        self.message_layout.addStretch()
        self.scroll.setWidget(self.message_container)
        layout.addWidget(self.scroll, 1)
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.timeout.connect(self._scroll_to_bottom)
        composer_row = QHBoxLayout()
        self.composer = MessageComposer()
        self.composer.setPlaceholderText("告诉 TripMate 你的目的地、日期和偏好…")
        self.composer.setMaximumHeight(112)
        self.composer.setAccessibleName("旅行需求输入框")
        self.composer.submit_requested.connect(self.send_requested)
        composer_row.addWidget(self.composer, 1)
        self.send_button = QPushButton("发送")
        self.send_button.setObjectName("primaryAction")
        self.send_button.setToolTip("发送旅行需求（Enter）")
        self.send_button.clicked.connect(lambda: self.send_requested.emit(self.composer.toPlainText()))
        composer_row.addWidget(self.send_button)
        layout.addLayout(composer_row)

    def set_active_session(self, session: Session | None) -> None:
        self.title.setText(session.title if session else "选择一个旅行会话")

    def set_messages(self, messages: list[HistoryMessage]) -> None:
        while self.message_layout.count() > 1:
            item = self.message_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not messages:
            welcome = QLabel("从一段旅行需求开始，例如：\n“帮我安排三天杭州美食和自然风景行程。”")
            welcome.setObjectName("emptyCopy")
            welcome.setWordWrap(True)
            self.message_layout.insertWidget(0, welcome)
        else:
            for index, message in enumerate(messages):
                self.message_layout.insertWidget(index, MessageBubble(message))
        self._scroll_timer.start(0)

    def _scroll_to_bottom(self) -> None:
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def set_busy(self, busy: bool, sending: bool) -> None:
        self.composer.setDisabled(busy)
        self.send_button.setDisabled(busy)
        if not sending:
            self.status.setText("")

    def set_activity(self, activity: str) -> None:
        self.status.setText(activity)

    def clear_composer(self) -> None:
        self.composer.clear()
