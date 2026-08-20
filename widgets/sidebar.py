# app.widgets.sidebar.py

from PyQt6.QtWidgets import QListWidget
from app.utils.style_manager import StyleManager


class Sidebar(QListWidget):
    def __init__(self):
        super().__init__()
        self.style_manager = StyleManager()  # ДОБАВЛЯЕМ
        self.initUI()

    def initUI(self):
        self.setObjectName("Sidebar")  # Устанавливаем имя для стилизации
        self.apply_styles()  # Применяем стили

        # Добавляем пункты меню
        self.addItem("🎬 Кинотеатр")
        self.addItem("⚙️ Настройки")
        self.addItem("📺 Визуал")

        # Настройки внешнего вида
        self.setFixedWidth(200)

    def apply_styles(self):
        """Применяет стили к боковой панели"""
        sidebar_style = self.style_manager.get_widget_style("Sidebar")
        self.setStyleSheet(sidebar_style)