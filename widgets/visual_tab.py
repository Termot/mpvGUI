# app.widgets.visual_tab.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QRadioButton, QButtonGroup, QCheckBox, QMessageBox,
                             QFrame)
from PyQt6.QtCore import Qt
from app.utils.file_manager import FileManager


class VisualTab(QWidget):
    def __init__(self):
        super().__init__()
        self.file_manager = FileManager()
        self.settings = self.file_manager.load_settings()
        self.initUI()
        self.load_settings()

    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)

        # Заголовок
        title_label = QLabel("Настройки визуального отображения видео")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: white;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        # Основной контейнер с двумя колонками
        main_container = QHBoxLayout()
        main_container.setSpacing(30)

        # Левая колонка - режимы отображения
        left_column = QVBoxLayout()

        mode_label = QLabel("Режим отображения:")
        mode_label.setStyleSheet("font-weight: bold; color: white;")
        left_column.addWidget(mode_label)

        # Создаем группу кнопок для режимов
        self.mode_button_group = QButtonGroup(self)

        # Первая радиокнопка - Чистый экран
        self.clean_screen_radio = QRadioButton("Чистый экран")
        self.clean_screen_radio.setStyleSheet("color: white;")
        self.mode_button_group.addButton(self.clean_screen_radio, 1)
        left_column.addWidget(self.clean_screen_radio)

        # Вторая радиокнопка - CRT Effect
        self.crt_effect_radio = QRadioButton("CRT Effect")
        self.crt_effect_radio.setStyleSheet("color: white;")
        self.mode_button_group.addButton(self.crt_effect_radio, 2)
        left_column.addWidget(self.crt_effect_radio)

        # Подключаем обработчик изменения режима
        self.mode_button_group.buttonClicked.connect(self.on_visual_mode_changed)

        left_column.addStretch()
        main_container.addLayout(left_column)

        # Разделитель
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        separator.setStyleSheet("color: #555555;")
        separator.setFixedWidth(1)
        main_container.addWidget(separator)

        # Правая колонка - дополнительные параметры
        right_column = QVBoxLayout()

        params_label = QLabel("Дополнительные параметры:")
        params_label.setStyleSheet("font-weight: bold; color: white;")
        right_column.addWidget(params_label)

        # Чекбокс Full Screen
        self.fullscreen_checkbox = QCheckBox("Full Screen")
        self.fullscreen_checkbox.setStyleSheet("color: white;")
        self.fullscreen_checkbox.stateChanged.connect(self.on_params_changed)
        right_column.addWidget(self.fullscreen_checkbox)

        # Чекбокс No Border
        self.noborder_checkbox = QCheckBox("No Border")
        self.noborder_checkbox.setStyleSheet("color: white;")
        self.noborder_checkbox.stateChanged.connect(self.on_params_changed)
        right_column.addWidget(self.noborder_checkbox)

        right_column.addStretch()
        main_container.addLayout(right_column)

        layout.addLayout(main_container)

        # Описание режимов
        description_label = QLabel(
            "• Чистый экран: стандартный режим без дополнительных эффектов\n"
            "• CRT Effect: режим с эффектом старого ЭЛТ-монитора (шейдер crt-lottes)\n"
            "• Full Screen: полноэкранный режим\n"
            "• No Border: окно без рамки"
        )
        description_label.setStyleSheet("color: #AAAAAA; font-size: 12px;")
        description_label.setWordWrap(True)
        layout.addWidget(description_label)

    def load_settings(self):
        """Загружает настройки визуального режима"""
        launch_params = self.settings.get("launch_params", "")

        # Определяем текущий режим на основе launch_params
        if "--profile=crt-lottes" in launch_params:
            self.crt_effect_radio.setChecked(True)
        else:
            self.clean_screen_radio.setChecked(True)

        # Устанавливаем чекбоксы на основе параметров
        self.fullscreen_checkbox.setChecked("--fs" in launch_params)
        self.noborder_checkbox.setChecked("--no-border" in launch_params)

    def build_launch_params(self):
        """Собирает параметры запуска на основе текущих настроек"""
        params = []

        # Добавляем параметры из чекбоксов
        if self.fullscreen_checkbox.isChecked():
            params.append("--fs")
        if self.noborder_checkbox.isChecked():
            params.append("--no-border")

        # Добавляем параметр профиля
        if self.crt_effect_radio.isChecked():
            params.append("--profile=crt-lottes")
        else:
            params.append("--profile=nothing")

        return " ".join(params)

    def on_visual_mode_changed(self, button):
        """Обработчик изменения визуального режима"""
        self.save_settings()

    def on_params_changed(self, state):
        """Обработчик изменения параметров (чекбоксов)"""
        self.save_settings()

    def save_settings(self):
        """Сохраняет текущие настройки"""
        try:
            settings = self.file_manager.load_settings()

            # Собираем параметры запуска
            settings["launch_params"] = self.build_launch_params()

            # Сохраняем настройки
            self.file_manager.save_settings(settings)

        except Exception as e:
            QMessageBox.warning(
                self,
                "Ошибка",
                f"Не удалось сохранить настройки: {str(e)}"
            )