# app.widgets.main_window.py

from PyQt6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout,
                             QMessageBox, QVBoxLayout, QLabel)
from PyQt6.QtCore import Qt
from .sidebar import Sidebar
from .settings_tab import SettingsTab
from .cinema_tab import CinemaTab
from .visual_tab import VisualTab
from app.utils.file_manager import FileManager
from app.utils.style_manager import StyleManager

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_tab_index = -1
        self.style_manager = StyleManager()
        self.file_manager = FileManager()
        self.initUI()

    def initUI(self):
        # Настройка главного окна
        self.setWindowTitle('Cinema')
        self.setGeometry(100, 100, 800, 500)

        # Загружаем настройки и применяем стиль
        self.load_settings()

        # Создание меню
        self.create_menu()

        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Главный layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # Создание боковой панели
        self.sidebar = Sidebar()

        # Область справа для контента
        self.content_area = QWidget()
        self.content_area.setObjectName("ContentArea")  # Устанавливаем objectName для стилизации
        self.set_content_area_style()

        # Создаем вкладки заранее
        self.cinema_tab = CinemaTab()
        self.settings_tab = SettingsTab()
        self.visual_tab = VisualTab()

        # Добавление виджетов в главный layout
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.content_area)

        # Подключаем обработчик выбора пункта
        self.sidebar.currentRowChanged.connect(self.on_tab_changed)

        # Выбираем первый элемент по умолчанию
        if self.sidebar.count() > 0:
            self.sidebar.setCurrentRow(0)

    def load_settings(self):
        """Загружает настройки из файла"""
        settings = self.file_manager.load_settings()
        style_name = settings.get("style", "dark")
        self.style_manager.set_style(style_name)

    def set_content_area_style(self):
        """Устанавливаем стиль для content_area из StyleManager"""
        content_style = self.style_manager.get_widget_style("ContentArea")
        self.content_area.setStyleSheet(content_style)
        # self.content_area.setAutoFillBackground(True)

    def on_tab_changed(self, row):
        """Обработчик смены вкладки"""
        # Очищаем content_area
        for i in reversed(range(self.content_area.layout().count() if self.content_area.layout() else 0)):
            widget = self.content_area.layout().itemAt(i).widget()
            if widget:
                widget.hide()
                self.content_area.layout().removeWidget(widget)

        # Создаем новый layout если его нет
        if not self.content_area.layout():
            layout = QVBoxLayout(self.content_area)
            layout.setContentsMargins(0, 0, 0, 0)

        # Обработка клика по той же вкладке
        if row == self.current_tab_index and row == 0:  # Кинотеатр
            self.cinema_tab.on_tab_clicked()

        self.current_tab_index = row

        # Показываем соответствующий контент
        if row == 0:  # Вкладка "Кинотеатр"
            self.content_area.layout().addWidget(self.cinema_tab)
            self.cinema_tab.restore_state()
            self.cinema_tab.show()
        elif row == 1:  # Вкладка "Настройки"
            self.content_area.layout().addWidget(self.settings_tab)
            self.settings_tab.show()
        elif row == 2:  # Вкладка "Визуал" - НОВАЯ ВКЛАДКА
            self.content_area.layout().addWidget(self.visual_tab)
            self.visual_tab.show()
        else:
            # Для других вкладок заглушки
            tab_name = self.sidebar.item(row).text()
            placeholder = QLabel(f"Контент для вкладки '{tab_name}' \n(будет реализовано позже)")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            placeholder.setStyleSheet("font-size: 16px; color: #666;")
            self.content_area.layout().addWidget(placeholder)

    def create_menu(self):
        """Создание менюбар"""
        menubar = self.menuBar()

        # Меню Файл
        file_menu = menubar.addMenu("Файл")
        exit_action = file_menu.addAction("Выход")
        exit_action.triggered.connect(self.close)

        # Меню Помощь
        help_menu = menubar.addMenu("Помощь")
        about_action = help_menu.addAction("О программе")
        about_action.triggered.connect(self.show_about)

    def show_about(self):
        """Показать информацию о программе"""
        QMessageBox.about(self, "О программе",
                          "Приложение для просмотра видео, хранящегося на компьютере\n\n"
                          "Версия xyz")