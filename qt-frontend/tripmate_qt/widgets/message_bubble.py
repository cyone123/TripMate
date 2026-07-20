from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from tripmate_qt.domain.models import HistoryMessage


class MessageBubble(QFrame):
    """Readable, plain-text message display with response-state labels and copy action."""

    def __init__(self, message: HistoryMessage, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("userMessage" if message.role == "user" else "assistantMessage")
        self.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        header = QHBoxLayout()
        role = QLabel("你" if message.role == "user" else "TripMate")
        role.setObjectName("messageRole")
        header.addWidget(role)
        if message.response_type:
            label = QLabel({
                "question": "正在了解你的偏好",
                "itinerary": "行程已生成或更新",
                "text": "旅行建议",
            }.get(message.response_type, "旅行建议"))
            label.setObjectName("responseType")
            header.addWidget(label)
        header.addStretch()
        copy = QPushButton("复制")
        copy.setObjectName("copyMessage")
        copy.setToolTip("复制消息内容")
        copy.setAccessibleName("复制消息内容")
        copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(message.content))
        header.addWidget(copy)
        layout.addLayout(header)
        content = QLabel(message.content)
        content.setWordWrap(True)
        content.setTextInteractionFlags(Qt.TextSelectableByMouse)
        content.setObjectName("messageContent")
        layout.addWidget(content)
