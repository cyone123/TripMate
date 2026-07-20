from __future__ import annotations

from PyQt5.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

from tripmate_qt.domain.models import TravelPlan
from tripmate_qt.widgets.itinerary_day_card import ItineraryDayCard


class ItineraryPane(QFrame):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("itineraryPane")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        title = QLabel("行程")
        title.setObjectName("paneTitle")
        layout.addWidget(title)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(2, 4, 2, 4)
        self.content_layout.setSpacing(9)
        self.content_layout.addStretch()
        self.scroll.setWidget(self.content)
        layout.addWidget(self.scroll, 1)

    def set_plan(self, plan: TravelPlan | None) -> None:
        while self.content_layout.count() > 1:
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if plan is None:
            empty = QLabel("行程会出现在这里")
            empty.setObjectName("emptyCopy")
            self.content_layout.insertWidget(0, empty)
            return
        destination = QLabel(plan.destination)
        destination.setObjectName("destination")
        self.content_layout.insertWidget(0, destination)
        summary = QLabel(plan.summary)
        summary.setObjectName("planSummary")
        summary.setWordWrap(True)
        self.content_layout.insertWidget(1, summary)
        metrics = QLabel(f"{plan.travel_days} 天 · " + (f"预算约 {plan.budget_estimate} 元" if plan.budget_estimate else "预算未估算"))
        metrics.setObjectName("planMetrics")
        self.content_layout.insertWidget(2, metrics)
        index = 3
        for day in plan.days:
            self.content_layout.insertWidget(index, ItineraryDayCard(day))
            index += 1
        if plan.tips:
            tips = QLabel("出行提示\n" + "\n".join(f"• {tip}" for tip in plan.tips))
            tips.setObjectName("tips")
            tips.setWordWrap(True)
            self.content_layout.insertWidget(index, tips)
