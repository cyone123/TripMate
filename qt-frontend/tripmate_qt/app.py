"""Qt application bootstrap and conservative Fluent-inspired global styling."""

from __future__ import annotations

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

try:
    from qfluentwidgets import Theme, setTheme
except ImportError:  # Lets a basic PyQt5 install open the offline/recovery UI.
    class Theme:
        LIGHT = "light"
        DARK = "dark"
        AUTO = "auto"

    def setTheme(_: str) -> None:  # noqa: N802 - matches Fluent's public API
        return None

from tripmate_qt.api.client import ApiClient
from tripmate_qt.config import Settings, load_settings
from tripmate_qt.controllers.travel_session import TravelSessionController
from tripmate_qt.views.main_window import MainWindow

STYLE = """
QWidget#workspace { background: #f5f6f8; color: #1f2937; font-family: 'Segoe UI'; }
QFrame#sessionPane, QFrame#chatPane, QFrame#itineraryPane { background: #ffffff; border: 1px solid #d9dde4; border-radius: 6px; }
QLabel#brand { font-size: 22px; font-weight: 700; color: #0f4c81; }
QLabel#paneTitle { font-size: 16px; font-weight: 600; }
QPushButton#primaryAction { background: #1769aa; color: white; border: 0; border-radius: 5px; padding: 8px 12px; }
QPushButton#primaryAction:hover { background: #125a92; }
QWidget#sessionItem, QWidget#activeSession { border-radius: 5px; }
QWidget#activeSession { background: #e8f2fc; }
QPushButton#sessionTitle { text-align: left; font-weight: 600; padding: 0; }
QLabel#sessionDestination, QLabel#muted, QLabel#itemDescription, QLabel#itemMeta { color: #5d6878; }
QPushButton#deleteSession, QPushButton#copyMessage { color: #b42318; border: 0; padding: 4px; }
QFrame#userMessage { background: #e8f2fc; border: 1px solid #bfd6ec; border-radius: 6px; }
QFrame#assistantMessage, QFrame#itineraryDay { background: #fafbfc; border: 1px solid #d9dde4; border-radius: 6px; }
QLabel#messageRole, QLabel#dayHeading, QLabel#itemName { font-weight: 600; }
QLabel#messageContent { padding: 2px 0; }
QLabel#responseType { color: #0b6b3a; background: #ddf6e7; padding: 2px 6px; border-radius: 4px; }
QLabel#destination { font-size: 21px; font-weight: 700; color: #0f4c81; }
QLabel#planMetrics, QLabel#dayCost { color: #a44900; font-weight: 600; }
QLabel#itemTime { color: #1769aa; font-weight: 600; }
QLabel#emptyCopy { color: #5d6878; padding: 24px 10px; }
QLabel#tips { background: #fff5e8; color: #563015; border: 1px solid #f2d3aa; padding: 9px; border-radius: 5px; }
QFrame#errorBanner { background: #fff1f0; color: #8d1b13; border: 1px solid #e8a7a2; border-radius: 5px; padding: 3px; }
QLabel#connection[state='online'] { color: #0b6b3a; } QLabel#connection[state='offline'] { color: #a44900; }
QPushButton:focus, QTextEdit:focus { border: 2px solid #1769aa; }
"""


def create_application(settings: Settings | None = None) -> tuple[QApplication, MainWindow]:
    settings = settings or load_settings()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication.instance() or QApplication(sys.argv)
    setTheme({"light": Theme.LIGHT, "dark": Theme.DARK}.get(settings.theme, Theme.AUTO))
    app.setStyleSheet(STYLE)
    api = ApiClient(settings.api_base_url, settings.request_timeout_ms, app)
    controller = TravelSessionController(api, app)
    window = MainWindow(controller)
    return app, window


def run() -> int:
    app, window = create_application()
    window.show()
    window.controller.initialize()
    return app.exec_()
