from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from tripmate_qt.domain.models import Session
from tripmate_qt.widgets.session_item import SessionItem


class SessionPane(QFrame):
    create_requested = pyqtSignal()
    select_requested = pyqtSignal(int)
    delete_requested = pyqtSignal(int)
    retry_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("sessionPane")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 12)
        heading = QLabel("TripMate")
        heading.setObjectName("brand")
        layout.addWidget(heading)
        subheading = QLabel("旅行会话")
        subheading.setObjectName("paneTitle")
        layout.addWidget(subheading)
        self.new_button = QPushButton("新建旅行计划")
        self.new_button.setObjectName("primaryAction")
        self.new_button.setToolTip("创建新的旅行会话")
        self.new_button.clicked.connect(self.create_requested)
        layout.addWidget(self.new_button)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 8, 0, 8)
        self.list_layout.setSpacing(5)
        self.list_layout.addStretch()
        self.scroll.setWidget(self.list_container)
        layout.addWidget(self.scroll, 1)
        self.connection = QLabel()
        self.connection.setObjectName("connection")
        self.connection.setWordWrap(True)
        layout.addWidget(self.connection)
        self.retry_button = QPushButton("重新连接")
        self.retry_button.clicked.connect(self.retry_requested)
        layout.addWidget(self.retry_button)

    def set_sessions(self, sessions: list[Session], active_id: int | None) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not sessions:
            empty = QLabel("暂无旅行会话")
            empty.setObjectName("muted")
            self.list_layout.insertWidget(0, empty)
            return
        for index, session in enumerate(sessions):
            item = SessionItem(session, session.id == active_id)
            item.selected.connect(self.select_requested)
            item.delete_requested.connect(self.delete_requested)
            self.list_layout.insertWidget(index, item)

    def set_connection(self, state: str) -> None:
        labels = {"checking": "正在检查后端连接…", "online": "后端已连接", "offline": "后端离线，无法加载会话"}
        self.connection.setText(labels.get(state, state))
        self.connection.setProperty("state", state)
        self.connection.style().unpolish(self.connection)
        self.connection.style().polish(self.connection)
        self.retry_button.setVisible(state == "offline")

    def set_busy(self, busy: bool) -> None:
        self.new_button.setDisabled(busy)
