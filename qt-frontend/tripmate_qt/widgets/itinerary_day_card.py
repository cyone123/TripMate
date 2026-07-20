from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from tripmate_qt.domain.models import ItineraryDay


class ItineraryDayCard(QFrame):
    """A compact per-day itinerary timeline that tolerates sparse plans."""

    def __init__(self, day: ItineraryDay, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("itineraryDay")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)
        header = QHBoxLayout()
        heading = QLabel(f"第 {day.day} 天  {day.title}")
        heading.setObjectName("dayHeading")
        heading.setWordWrap(True)
        header.addWidget(heading, 1)
        cost = QLabel(f"{day.daily_cost} 元" if day.daily_cost else "未估算")
        cost.setObjectName("dayCost")
        header.addWidget(cost)
        layout.addLayout(header)
        if not day.items:
            empty = QLabel("当天暂无详细安排")
            empty.setObjectName("muted")
            layout.addWidget(empty)
        for item in day.items:
            row = QHBoxLayout()
            time = QLabel(item.time)
            time.setObjectName("itemTime")
            time.setMinimumWidth(54)
            row.addWidget(time, 0, Qt.AlignTop)
            copy = QVBoxLayout()
            name = QLabel(item.name)
            name.setObjectName("itemName")
            name.setWordWrap(True)
            copy.addWidget(name)
            description = QLabel(item.description)
            description.setObjectName("itemDescription")
            description.setWordWrap(True)
            copy.addWidget(description)
            meta = QLabel(f"{item.duration} · {item.estimated_cost} 元" if item.estimated_cost else item.duration)
            meta.setObjectName("itemMeta")
            copy.addWidget(meta)
            row.addLayout(copy, 1)
            layout.addLayout(row)
