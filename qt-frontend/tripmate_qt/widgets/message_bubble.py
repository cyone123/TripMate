from __future__ import annotations

from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QDesktopServices, QGuiApplication, QTextDocument
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from tripmate_qt.domain.models import HistoryMessage


_MARKDOWN_FEATURES = QTextDocument.MarkdownFeatures(
    QTextDocument.MarkdownDialectGitHub | QTextDocument.MarkdownNoHTML
)


def render_markdown(content: str) -> str:
    """Render GitHub-style Markdown while keeping raw HTML inert."""
    document = QTextDocument()
    document.setMarkdown(content, _MARKDOWN_FEATURES)
    html = document.toHtml()
    return html.replace('<body style="', '<body style=" color:#1f2937;', 1)


def open_markdown_link(href: str) -> bool:
    """Open only explicit web and email links from rendered messages."""
    url = QUrl(href)
    if not url.isValid() or url.scheme().lower() not in {"http", "https", "mailto"}:
        return False
    return QDesktopServices.openUrl(url)


class MessageBubble(QFrame):
    """Readable Markdown message display with response-state labels and copy action."""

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
        self.content = QLabel(render_markdown(message.content))
        self.content.setWordWrap(True)
        self.content.setTextFormat(Qt.RichText)
        self.content.setTextInteractionFlags(
            Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard
        )
        self.content.setOpenExternalLinks(False)
        self.content.linkActivated.connect(open_markdown_link)
        self.content.setObjectName("messageContent")
        self.content.setAccessibleName("消息内容")
        layout.addWidget(self.content)
