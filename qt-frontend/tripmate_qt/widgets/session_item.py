from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from tripmate_qt.domain.models import Session


class SessionItem(QWidget):
    """A selectable session row with an explicit, accessible delete command."""

    selected = pyqtSignal(int)
    delete_requested = pyqtSignal(int)

    def __init__(self, session: Session, active: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self.session = session
        self.setObjectName("activeSession" if active else "sessionItem")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 7, 6, 7)
        details = QVBoxLayout()
        details.setSpacing(2)
        title = QPushButton(session.title)
        title.setFlat(True)
        title.setToolTip(session.title)
        title.setAccessibleName(f"选择会话：{session.title}")
        title.setObjectName("sessionTitle")
        title.clicked.connect(lambda: self.selected.emit(session.id))
        details.addWidget(title)
        subtitle = QLabel(session.destination or "尚未选择目的地")
        subtitle.setObjectName("sessionDestination")
        subtitle.setToolTip(session.destination or "尚未选择目的地")
        details.addWidget(subtitle)
        layout.addLayout(details, 1)
        delete = QPushButton("删除")
        delete.setObjectName("deleteSession")
        delete.setToolTip(f"删除会话：{session.title}")
        delete.setAccessibleName(f"删除会话：{session.title}")
        delete.clicked.connect(lambda: self.delete_requested.emit(session.id))
        layout.addWidget(delete)
