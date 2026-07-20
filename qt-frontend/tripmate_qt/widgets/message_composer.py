from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QKeyEvent
from PyQt5.QtWidgets import QTextEdit


class MessageComposer(QTextEdit):
    """Multi-line composer where Enter sends and Shift+Enter inserts a newline."""

    submit_requested = pyqtSignal(str)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt API name
        if event.key() in (16777220, 16777221) and not event.modifiers() & 0x02000000:
            event.accept()
            self.submit_requested.emit(self.toPlainText())
            return
        super().keyPressEvent(event)
