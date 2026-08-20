# app.utils.style_manager.py

import json
from pathlib import Path
from typing import Dict, Any


class StyleManager:
    def __init__(self):
        self.data_dir = Path("data")
        self.styles_dir = Path("styles")
        self.current_style = "dark"  # Стиль по умолчанию
        self.styles: Dict[str, Dict[str, Any]] = {}

        self.ensure_directories()
        self.load_styles()

    def ensure_directories(self):
        """Создает необходимые директории"""
        if not self.data_dir.exists():
            self.data_dir.mkdir(parents=True)
        if not self.styles_dir.exists():
            self.styles_dir.mkdir(parents=True)

    def load_styles(self):
        """Загружает все доступные стили"""
        # Стандартные стили
        self.styles = {
            "dark": self.get_dark_style(),
            "light": self.get_light_style(),
            "blue": self.get_blue_style(),
        }

        # Загружаем пользовательские стили из файлов
        self.load_custom_styles()

    def load_custom_styles(self):
        """Загружает пользовательские стили из папки styles"""
        for style_file in self.styles_dir.glob("*.json"):
            try:
                with open(style_file, 'r', encoding='utf-8') as f:
                    style_data = json.load(f)
                    style_name = style_file.stem
                    self.styles[style_name] = style_data
            except Exception as e:
                print(f"Ошибка загрузки стиля {style_file}: {e}")

    def get_dark_style(self) -> Dict[str, Any]:
        """Темная тема по умолчанию"""
        return {
            "name": "Dark",
            "type": "dark",
            "colors": {
                "primary": "#2b2b2b",
                "secondary": "#3c3c3c",
                "accent": "#4CAF50",
                "text": "#ffffff",
                "text_secondary": "#cccccc",
                "border": "#555555",
                "selection": "#3A6EA5aa",
                "selection_inactive": "#505F73aa",
                "hover": "#37474Faa",
                "button_blue": "#1A6A91",
                "button_blue_hover": "#175C80",
                "button_green": "#2f6e13",
                "button_green_hover": "#2b6312",
                "title_bg": "#333",
                "loading_bg": "#333",
                "loading_text": "#FFA500",
                "window_bg": "#1e1e1e", # цвет фона окна
                "gray": "#555",
                "gray_hover": "#4f4f4f",
                "gray_border": "#777",
            },
            "qss": ""
        }

    def get_light_style(self) -> Dict[str, Any]:
        """Светлая тема"""
        return {
            "name": "Light",
            "type": "light",
            "colors": {
                "primary": "#ffffff",
                "secondary": "#f0f0f0",
                "accent": "#2196F3",
                "text": "#000000",
                "text_secondary": "#666666",
                "border": "#cccccc",
                "selection": "#2196F3",
                "selection_inactive": "#e0e0e0",
                "hover": "#e3e3e3",
                "button_blue": "#2196F3",
                "button_blue_hover": "#1976D2",
                "button_green": "#4CAF50",
                "button_green_hover": "#45a049",
                "title_bg": "#f5f5f5",
                "loading_bg": "#f5f5f5",
                "loading_text": "#FF8C00",
            },
            "qss": self.get_dark_style()["qss"]  # Используем тот же QSS
        }

    def get_blue_style(self) -> Dict[str, Any]:
        """Синяя тема"""
        return {
            "name": "Blue",
            "type": "dark",
            "colors": {
                "primary": "#1e2a38",
                "secondary": "#2c3e50",
                "accent": "#3498db",
                "text": "#ecf0f1",
                "text_secondary": "#bdc3c7",
                "border": "#34495e",
                "selection": "#2980b9",
                "selection_inactive": "#34495e",
                "hover": "#2c3e50",
                "button_blue": "#3498db",
                "button_blue_hover": "#2980b9",
                "button_green": "#27ae60",
                "button_green_hover": "#229954",
                "title_bg": "#2c3e50",
                "loading_bg": "#2c3e50",
                "loading_text": "#f39c12",
            },
            "qss": self.get_dark_style()["qss"]
        }

    def get_style(self, style_name: str) -> str:
        """Возвращает QSS для указанного стиля"""
        style = self.styles.get(style_name, self.styles["dark"])
        qss = style["qss"]

        # Заменяем цветовые переменные
        colors = style["colors"]
        for key, value in colors.items():
            qss = qss.replace(f"%{key}%", value)

        return qss

    def set_style(self, style_name: str):
        """Устанавливает текущий стиль"""
        if style_name in self.styles:
            self.current_style = style_name

    def get_widget_style(self, widget_name: str, style_name: str = None) -> str:
        """Возвращает стиль только для указанного виджета"""
        if style_name is None:
            style_name = self.current_style

        style = self.styles.get(style_name, self.styles["dark"])
        qss = ""

        # Определяем стили для разных виджетов
        if widget_name == "Sidebar":
            qss = """
                Sidebar {
                    background-color: %primary%;
                    border: 1px solid %border%;
                    border-radius: 4px;
                    outline: 0;
                }
                Sidebar::item {
                    padding: 8px;
                    border-bottom: 1px solid %border%;
                    color: %text%;
                    background-color: transparent;
                }
                Sidebar::item:hover {
                    background-color: %hover%;
                }
                Sidebar::item:selected {
                    background-color: %hover%;
                    color: white;
                }
                Sidebar::item:selected:!active {
                    background-color: %hover%;
                    color: white;
                }
            """

        elif widget_name == "ContentArea":
            qss = """
                QWidget#ContentArea {
                    background-color: %primary%;
                    border: 1px solid %border%;
                    border-radius: 4px;
                    outline: 0;
                }
            """

        elif widget_name == "CinemaTab":
            qss = """
                /* Стили для списков */
                QListWidget#FoldersList, QListWidget#VideosList {
                    background-color: transparent;
                    border: 1px solid %border%;
                    border-radius: 4px;
                    outline: 0;
                }
                QListWidget#FoldersList::item, QListWidget#VideosList::item {
                    padding: 8px;
                    border-bottom: 1px solid %border%;
                    color: %text%;
                }
                QListWidget#FoldersList::item:hover, QListWidget#VideosList::item:hover {
                    background-color: %hover%;
                    color: %text%;
                }
                QListWidget#FoldersList::item:selected, QListWidget#VideosList::item:selected {
                    background-color: %selection%;
                    color: white;
                }
                QListWidget#FoldersList::item:selected:!active, QListWidget#VideosList::item:selected:!active {
                    background-color: %selection_inactive%;
                    color: %text%;
                }

                /* Стили для кнопок */
                QPushButton#AddFolderButton {
                    background-color: %button_blue%;
                    color: white;
                    padding: 8px;
                    font-weight: bold;
                    border: none;
                    border-radius: 4px;
                    margin-bottom: 10px;
                }
                QPushButton#AddFolderButton:hover {
                    background-color: %button_blue_hover%;
                }

                QPushButton#BackButton {
                    background-color: %button_green%;
                    color: white;
                    padding: 8px;
                    font-weight: bold;
                    border: none;
                    border-radius: 4px;
                    margin-bottom: 10px;
                }
                QPushButton#BackButton:hover {
                    background-color: %button_green_hover%;
                }
                
                QPushButton#HomeButton {
                    background-color: %button_green%;
                    color: white;
                    padding: 8px;
                    font-weight: bold;
                    border: none;
                    border-radius: 4px;
                    margin-bottom: 10px;
                }
                QPushButton#HomeButton:hover {
                    background-color: %button_green_hover%;
                }
                
                QPushButton#ShowHiddenButton {
                    background-color: %gray%;
                    color: white;
                    padding: 8px;
                    font-weight: bold;
                    border: %gray_border%;
                    border-radius: 4px;
                    margin-bottom: 10px;
                }
                QPushButton#ShowHiddenButton:hover {
                    background-color: %gray_hover%;
                }
                
                QPushButton#ShowHiddenButton:pressed {
                    background-color: %gray%;
                }
                
                /* Стили для заголовков */
                QLabel#FolderTitle {
                    color: white;
                    font-size: 16px;
                    font-weight: bold;
                    padding: 10px;
                    background-color: #333;
                    border-radius: 5px;
                    margin-bottom: 10px;
                }

                QLabel#LoadingLabel {
                    color: #FFA500;
                    font-size: 12px;
                    padding: 5px;
                    background-color: #333;
                    border-radius: 3px;
                }
            """

        elif widget_name == "SettingsTab":
            qss = """
                /* Основные стили для SettingsTab */
                SettingsTab {
                    background-color: %primary%;
                    padding: 20px;
                }
                
                /* Стили для заголовков */
                QLabel[title="true"] {
                    font-weight: bold;
                    color: %text%;
                    font-size: 14px;
                    margin-bottom: 5px;
                }
                
                QLabel {
                    color: %text_secondary%;
                    font-size: 13px;
                }
                
                /* Стили для полей ввода */
                QLineEdit {
                    background-color: %secondary%;
                    color: %text%;
                    border: 1px solid %border%;
                    border-radius: 4px;
                    padding: 8px;
                    font-size: 13px;
                }
                
                QLineEdit:focus {
                    border: 1px solid %accent%;
                }
                
                QLineEdit:read-only {
                    background-color: %secondary%;
                    color: %text_secondary%;
                }
                
                /* Стили для SpinBox */
                QSpinBox {
                    background-color: %secondary%;
                    color: %text%;
                    border: 1px solid %border%;
                    border-radius: 4px;
                    padding: 6px;
                    font-size: 13px;
                }
                
                QSpinBox:focus {
                    border: 1px solid %accent%;
                }
                
                QSpinBox::up-button, QSpinBox::down-button {
                    background-color: %button_blue%;
                    border: none;
                    border-radius: 2px;
                    width: 20px;
                }
                
                QSpinBox::up-button:hover, QSpinBox::down-button:hover {
                    background-color: %button_blue_hover%;
                }
                
                QSpinBox::up-arrow, QSpinBox::down-arrow {
                    width: 8px;
                    height: 8px;
                }
                
                /* Стили для кнопок */
                QPushButton {
                    background-color: %button_blue%;
                    color: white;
                    padding: 8px 16px;
                    font-weight: bold;
                    border: none;
                    border-radius: 4px;
                    font-size: 13px;
                }
                
                QPushButton:hover {
                    background-color: %button_blue_hover%;
                }
                
                QPushButton#browseButton {
                    background-color: %button_blue%;
                }
                
                QPushButton#browseButton:hover {
                    background-color: %button_blue_hover%;
                }
                
                QPushButton#saveButton {
                    background-color: %button_green%;
                    padding: 10px 20px;
                    font-size: 14px;
                }
                
                QPushButton#saveButton:hover {
                    background-color: %button_green_hover%;
                }
                
                /* Группы настроек */
                QWidget[group="true"] {
                    background-color: %secondary%;
                    border: 1px solid %border%;
                    border-radius: 6px;
                    padding: 15px;
                    margin-bottom: 15px;
                }
                
                /* Специфичные стили для внутренних layout групп */
                QWidget[group="true"] > QVBoxLayout {
                    margin: 0px;
                    spacing: 10px;
                }
                
                QWidget[group="true"] > QHBoxLayout {
                    margin: 0px;
                    spacing: 15px;
                }
            """

        # Заменяем цветовые переменные
        colors = style["colors"]
        for key, value in colors.items():
            qss = qss.replace(f"%{key}%", value)

        return qss