# app.widgets.settings_tab.py

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QSpinBox, QFileDialog,
                             QMessageBox)
from PyQt6.QtCore import Qt
from app.utils.file_manager import FileManager
from app.utils.style_manager import StyleManager


class SettingsTab(QWidget):
    def __init__(self):
        super().__init__()
        self.file_manager = FileManager()
        self.style_manager = StyleManager()
        self.settings = self.file_manager.load_settings()

        # Единые отступы для всех групп
        self.group_margins = (15, 15, 15, 30)  # left, top, right, bottom

        self.initUI()
        self.load_settings()
        self.apply_style()

    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(10, 10, 10, 10)

        # 1. Путь к mpv.exe
        self.create_mpv_section(layout)

        # 2. Размер окна
        self.create_window_size_section(layout)

        # 3. Количество видео в плейлисте
        self.create_playlist_section(layout)

        # 4. Кнопка сохранения
        self.create_save_button(layout)

        layout.addStretch()

    def set_group_margins(self, left, top, right, bottom):
        """Устанавливает отступы для всех групп настроек"""
        self.group_margins = (left, top, right, bottom)
        self.update_group_margins()

    def update_group_margins(self):
        """Обновляет отступы для всех групп настроек"""
        left, top, right, bottom = self.group_margins

        # Обновляем отступы для всех контейнеров групп
        if hasattr(self, 'mpv_container'):
            self.mpv_container.layout().setContentsMargins(left, top, right, bottom)

        if hasattr(self, 'size_container'):
            self.size_container.layout().setContentsMargins(left, top, right, bottom)

        if hasattr(self, 'playlist_container'):
            self.playlist_container.layout().setContentsMargins(left, top, right, bottom)

    def apply_style(self):
        """Применяет стиль из StyleManager"""
        settings_style = self.style_manager.get_widget_style("SettingsTab")
        self.setStyleSheet(settings_style)

    def load_settings(self):
        """Загружает настройки в интерфейс"""
        # Путь к mpv.exe
        self.mpv_path_edit.setText(self.settings.get("mpv_path", ""))

        # Размер окна
        self.width_spinbox.setValue(self.settings.get("window_width", 800))
        self.height_spinbox.setValue(self.settings.get("window_height", 600))

        # Количество видео в плейлисте
        self.playlist_spinbox.setValue(self.settings.get("playlist_count", 10))

    def create_mpv_section(self, layout):
        """Создание секции пути к mpv.exe"""
        # Контейнер для группы настроек
        self.mpv_container = QWidget()
        self.mpv_container.setProperty("group", "true")
        mpv_group = QVBoxLayout(self.mpv_container)
        mpv_group.setContentsMargins(*self.group_margins)  # Используем единые отступы
        mpv_group.setSpacing(10)

        mpv_label = QLabel("Путь к mpv.exe:")
        mpv_label.setProperty("title", "true")

        # Поле для ввода пути
        self.mpv_path_edit = QLineEdit()
        self.mpv_path_edit.setReadOnly(True)

        # Кнопка Обзор
        self.browse_button = QPushButton("Обзор")
        self.browse_button.setObjectName("browseButton")
        self.browse_button.setFixedWidth(100)
        self.browse_button.clicked.connect(self.browse_mpv_exe)

        mpv_group.addWidget(mpv_label)
        mpv_group.addWidget(self.mpv_path_edit)
        mpv_group.addWidget(self.browse_button)

        layout.addWidget(self.mpv_container)

    def create_window_size_section(self, layout):
        """Создание секции размера окна"""
        # Контейнер для группы настроек
        self.size_container = QWidget()
        self.size_container.setProperty("group", "true")
        size_group = QVBoxLayout(self.size_container)
        size_group.setContentsMargins(*self.group_margins)  # Используем единые отступы
        size_group.setSpacing(10)

        size_label = QLabel("Размер окна:")
        size_label.setProperty("title", "true")

        # Поля для ширины и высоты
        size_input_layout = QHBoxLayout()
        size_input_layout.setSpacing(15)
        size_input_layout.setContentsMargins(0, 0, 0, 0)

        width_layout = QVBoxLayout()
        width_layout.setSpacing(5)
        width_layout.setContentsMargins(0, 0, 0, 0)
        width_label = QLabel("Ширина:")
        self.width_spinbox = QSpinBox()
        self.width_spinbox.setRange(100, 2000)
        width_layout.addWidget(width_label)
        width_layout.addWidget(self.width_spinbox)

        height_layout = QVBoxLayout()
        height_layout.setSpacing(5)
        height_layout.setContentsMargins(0, 0, 0, 0)
        height_label = QLabel("Высота:")
        self.height_spinbox = QSpinBox()
        self.height_spinbox.setRange(100, 2000)
        height_layout.addWidget(height_label)
        height_layout.addWidget(self.height_spinbox)

        size_input_layout.addLayout(width_layout)
        size_input_layout.addLayout(height_layout)

        size_group.addWidget(size_label)
        size_group.addLayout(size_input_layout)

        layout.addWidget(self.size_container)

    def create_playlist_section(self, layout):
        """Создание секции плейлиста"""
        # Контейнер для группы настроек
        self.playlist_container = QWidget()
        self.playlist_container.setProperty("group", "true")
        playlist_group = QVBoxLayout(self.playlist_container)
        playlist_group.setContentsMargins(*self.group_margins)  # Используем единые отступы
        playlist_group.setSpacing(10)

        playlist_label = QLabel("Количество видео в плейлисте:")
        playlist_label.setProperty("title", "true")

        self.playlist_spinbox = QSpinBox()
        self.playlist_spinbox.setRange(1, 100)

        playlist_group.addWidget(playlist_label)
        playlist_group.addWidget(self.playlist_spinbox)

        layout.addWidget(self.playlist_container)

    def create_save_button(self, layout):
        """Создание кнопки сохранения"""
        # Контейнер для кнопки (чтобы центрировать)
        button_container = QWidget()
        button_layout = QHBoxLayout(button_container)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.addStretch()

        self.save_button = QPushButton("Сохранить настройки")
        self.save_button.setObjectName("saveButton")
        self.save_button.clicked.connect(self.save_settings)
        button_layout.addWidget(self.save_button)

        button_layout.addStretch()

        layout.addWidget(button_container)

    def browse_mpv_exe(self):
        """Открытие диалога выбора файла mpv.exe"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите mpv.exe",
            "",
            "Executable Files (*.exe);;All Files (*)"
        )

        if file_path:
            self.mpv_path_edit.setText(file_path)

    def save_settings(self):
        """Сохранение настроек"""
        mpv_path = self.mpv_path_edit.text()
        width = self.width_spinbox.value()
        height = self.height_spinbox.value()
        playlist_count = self.playlist_spinbox.value()

        # Сохраняем настройки
        settings = {
            "mpv_path": mpv_path,
            "window_width": width,
            "window_height": height,
            "playlist_count": playlist_count
        }

        self.file_manager.save_settings(settings)

        QMessageBox.information(
            self,
            "Сохранение настроек",
            f"Настройки сохранены!\n\n"
            f"Путь к mpv.exe: {mpv_path or 'Не указан'}\n"
            f"Размер окна: {width}x{height}\n"
            f"Видео в плейлисте: {playlist_count}"
        )