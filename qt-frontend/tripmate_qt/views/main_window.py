from __future__ import annotations

from PyQt5.QtCore import QByteArray, QSettings, Qt
from PyQt5.QtWidgets import QFrame, QMainWindow, QMessageBox, QSplitter, QVBoxLayout, QWidget

from tripmate_qt.controllers.travel_session import TravelSessionController
from tripmate_qt.views.chat_pane import ChatPane
from tripmate_qt.views.itinerary_pane import ItineraryPane
from tripmate_qt.views.session_pane import SessionPane


class MainWindow(QMainWindow):
    """TripMate's desktop workspace with independently scrolling three-column layout."""

    def __init__(self, controller: TravelSessionController):
        super().__init__()
        self.controller = controller
        self.settings = QSettings("TripMate", "TripMateQt")
        self.setWindowTitle("TripMate 智能旅行规划")
        self.setMinimumSize(960, 640)
        self.resize(1440, 900)
        self._build_ui()
        self._connect_controller()
        self._restore_window()
        self._render_all()

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("workspace")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)
        self.error_banner = QFrame()
        self.error_banner.setObjectName("errorBanner")
        self.error_banner.setVisible(False)
        layout.addWidget(self.error_banner)
        self.splitter = QSplitter(Qt.Horizontal)
        self.session_pane = SessionPane()
        self.chat_pane = ChatPane()
        self.itinerary_pane = ItineraryPane()
        self.splitter.addWidget(self.session_pane)
        self.splitter.addWidget(self.chat_pane)
        self.splitter.addWidget(self.itinerary_pane)
        self.splitter.setSizes([270, 700, 430])
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)
        layout.addWidget(self.splitter, 1)
        self.setCentralWidget(central)
        self.session_pane.create_requested.connect(self.controller.create_new_session)
        self.session_pane.select_requested.connect(self.controller.select_session)
        self.session_pane.delete_requested.connect(self._confirm_delete)
        self.session_pane.retry_requested.connect(self.controller.retry)
        self.chat_pane.send_requested.connect(self._send)

    def _connect_controller(self) -> None:
        self.controller.sessions_changed.connect(self._render_sessions)
        self.controller.messages_changed.connect(self._render_messages)
        self.controller.plan_changed.connect(self._render_plan)
        self.controller.connection_changed.connect(self.session_pane.set_connection)
        self.controller.busy_changed.connect(self._render_busy)
        self.controller.activity_changed.connect(self.chat_pane.set_activity)
        self.controller.error_changed.connect(self._render_error)
        self.controller.state_changed.connect(self._render_active)

    def _render_all(self) -> None:
        self._render_sessions()
        self._render_messages()
        self._render_plan()
        self._render_active()
        self.session_pane.set_connection(self.controller.connection_state)
        self._render_busy()
        self.chat_pane.set_activity(self.controller.agent_activity)
        self._render_error(self.controller.error)

    def _render_sessions(self) -> None:
        self.session_pane.set_sessions(self.controller.sessions, self.controller.active_session_id)

    def _render_messages(self) -> None:
        self.chat_pane.set_messages(self.controller.messages)

    def _render_plan(self) -> None:
        self.itinerary_pane.set_plan(self.controller.current_plan)

    def _render_active(self) -> None:
        self.chat_pane.set_active_session(self.controller.active_session)

    def _render_busy(self) -> None:
        self.session_pane.set_busy(self.controller.is_busy)
        self.chat_pane.set_busy(self.controller.is_busy, self.controller.sending)
        self.chat_pane.set_activity(self.controller.agent_activity)

    def _render_error(self, error: object) -> None:
        self.error_banner.setVisible(error is not None)
        if error is not None:
            self.error_banner.setToolTip(str(error))
            self.error_banner.setAccessibleName(str(error))
            self.error_banner.setLayout(QVBoxLayout()) if self.error_banner.layout() is None else None
            label = self.error_banner.layout().itemAt(0)
            if label is None:
                from PyQt5.QtWidgets import QLabel
                label = QLabel(str(error))
                label.setWordWrap(True)
                self.error_banner.layout().addWidget(label)
            else:
                label.widget().setText(str(error))

    def _send(self, content: str) -> None:
        if content.strip() and not self.controller.is_busy:
            self.chat_pane.clear_composer()
        self.controller.send_message(content)

    def _confirm_delete(self, session_id: int) -> None:
        session = next((item for item in self.controller.sessions if item.id == session_id), None)
        if session is None:
            return
        answer = QMessageBox.question(
            self, "删除旅行会话", f"确定删除“{session.title}”吗？此操作无法撤销。",
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel,
        )
        if answer == QMessageBox.Yes:
            self.controller.remove_session(session_id)

    def _restore_window(self) -> None:
        geometry = self.settings.value("geometry")
        state = self.settings.value("splitter")
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)
        if isinstance(state, QByteArray):
            self.splitter.restoreState(state)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API name
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("splitter", self.splitter.saveState())
        self.controller.shutdown()
        super().closeEvent(event)
