# app.widgets.cinema_tab.py

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
                            QPushButton, QFileDialog, QListWidgetItem, QMessageBox,
                            QMenu, QInputDialog, QLabel)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor
from pathlib import Path
import os
import subprocess
from typing import Dict, List
from app.utils.file_manager import FileManager
from app.utils.video_utils import get_sorted_videos, find_video_index, get_windows_sorted_content, FOLDER_ICON, \
    find_content_index, get_content_type, get_item_display_name
from app.utils.mpv_ipc import MPVIPCClient
from app.utils.watched_manager import WatchedManager

from app.utils.gradient_delegate import GradientDelegate
from app.utils.exporer_utils import show_in_explorer
from app.utils.style_manager import StyleManager


class WatchStatusLoader(QThread):
    """Поток для асинхронной загрузки статусов просмотра"""
    finished = pyqtSignal(dict)

    def __init__(self, watched_manager: WatchedManager, video_paths: List[str]):
        super().__init__()
        self.watched_manager = watched_manager
        self.video_paths = video_paths

    def run(self):
        """Загружает статусы просмотра для всех видео"""
        try:
            statuses = self.watched_manager.get_batch_status(self.video_paths)
            self.finished.emit(statuses)
        except Exception as e:
            print(f"Ошибка загрузки статусов: {e}")
            self.finished.emit({})


class CinemaTab(QWidget):
    def __init__(self):
        super().__init__()
        self.file_manager = FileManager()
        self.watched_manager = WatchedManager()
        self.ipc_client = MPVIPCClient()
        self.ipc_client.on_update = self.on_mpv_update
        self.style_manager = StyleManager()

        self.current_folder_path = None
        self.is_in_folder_view = False
        self.mpv_process = None
        self.selected_video_item = None
        self.status_loader = None
        self.pending_video_paths = []

        self.initUI()
        self.show_folder_list()

        self.gradient_delegate = GradientDelegate()
        self.videos_list.setItemDelegate(self.gradient_delegate)

        # Настраиваем множественное выделение
        self.folders_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.videos_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)

        # отслеживаем активность окна
        self.is_window_active = True
        self.installEventFilter(self)

        # Устанавливаем политику клика для всего виджета
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Обрабатываем получение фокуса
        self.focusInEvent = self.on_focus_in

        # История навигации
        self.navigation_history = []
        self.current_navigation_index = -1

        # Показ скрытых файлов
        self.showing_hidden = False

        # Добавляем свойства для хранения выбранных элементов
        self.selected_folder_items = []
        self.selected_video_items = []

    def initUI(self):
        # Инициализация элементов интерфейса
        self.main_layout = QVBoxLayout(self)

        self.add_button = QPushButton("Добавить папку")
        self.add_button.clicked.connect(self.add_folder)

        # Список папок
        self.folders_list = QListWidget()
        self.folders_list.itemDoubleClicked.connect(self.open_folder_content)
        self.folders_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.folders_list.customContextMenuRequested.connect(self.show_folder_context_menu)

        # Список видео файлов
        self.videos_list = QListWidget()
        self.videos_list.itemDoubleClicked.connect(self.on_content_item_double_clicked)
        # self.videos_list.itemDoubleClicked.connect(self.play_selected_video)
        self.videos_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.videos_list.customContextMenuRequested.connect(self.show_content_context_menu)
        # self.videos_list.customContextMenuRequested.connect(self.show_video_context_menu)
        self.videos_list.hide()

        # Заголовок текущей папки
        self.folder_title = QLabel()
        self.folder_title.hide()

        # Индикатор загрузки
        self.loading_label = QLabel("Загрузка информации о просмотре...")
        self.loading_label.hide()

        # Кнопка показа скрытых файлов
        self.show_hidden_button = QPushButton("Показать скрытые")
        self.show_hidden_button.clicked.connect(self.toggle_hidden_files)
        self.show_hidden_button.hide()

        # Панель навигации
        self.navigation_panel = QHBoxLayout()

        self.back_button = QPushButton("← Назад")
        self.back_button.clicked.connect(self.navigate_back)
        self.back_button.hide()

        self.home_button = QPushButton("🏠 Домой")
        self.home_button.clicked.connect(self.navigate_home)
        self.home_button.hide()

        self.navigation_panel.addWidget(self.back_button)
        self.navigation_panel.addWidget(self.home_button)
        self.navigation_panel.addWidget(self.show_hidden_button)
        self.navigation_panel.addStretch()

        # Верхняя панель с кнопками
        self.top_panel = QHBoxLayout()
        self.top_panel.addWidget(self.add_button)
        self.top_panel.addLayout(self.navigation_panel)

        self.main_layout.addLayout(self.top_panel)
        self.main_layout.addWidget(self.folder_title)
        self.main_layout.addWidget(self.loading_label)
        self.main_layout.addWidget(self.folders_list)
        self.main_layout.addWidget(self.videos_list)

        # Стиль для выделенных элементов
        self.set_object_names()
        self.apply_styles()

    # No name for next functions

    def set_object_names(self):
        """Устанавливает имена объектов для стилизации"""
        self.folders_list.setObjectName("FoldersList")
        self.videos_list.setObjectName("VideosList")
        self.folder_title.setObjectName("FolderTitle")
        self.loading_label.setObjectName("LoadingLabel")
        self.add_button.setObjectName("AddFolderButton")
        self.back_button.setObjectName("BackButton")
        self.home_button.setObjectName("HomeButton")
        self.show_hidden_button.setObjectName("ShowHiddenButton")

    def apply_styles(self):
        """Применяет стили ко всем элементам виджета"""
        cinema_tab_style = self.style_manager.get_widget_style("CinemaTab")

        # Применяем стили ко всем виджетам
        widgets = [
            self,  # главный виджет
            self.folders_list,
            self.videos_list,
            self.add_button,
            self.back_button,
            self.home_button,
            self.show_hidden_button,
            self.folder_title,
            self.loading_label
        ]

        for widget in widgets:
            widget.setStyleSheet(cinema_tab_style)

    def on_focus_in(self, event):
        """При получении фокуса виджетом снимаем выделение со списков"""
        # Снимаем выделение только если кликнули не по спискам
        if not self.folders_list.hasFocus() and not self.videos_list.hasFocus():
            self.folders_list.clearSelection()
            self.videos_list.clearSelection()

        super().focusInEvent(event)

    def restore_state(self):
        """Восстанавливает предыдущее состояние"""
        if self.is_in_folder_view and self.current_folder_path:
            # Показываем содержимое последней открытой папки
            folder_name = Path(self.current_folder_path).name
            self.show_folder_content(self.current_folder_path, folder_name)
        else:
            # Показываем список папок
            self.show_folder_list()

    def on_tab_clicked(self):
        """Обработчик клика по вкладке"""
        if self.is_in_folder_view:
            # Если мы в режиме просмотра папки, возвращаемся к списку
            self.show_folder_list()
        else:
            # Если уже в списке, просто обновляем
            self.load_folders()

    def show_folder_list(self):
        """Показывает список папок"""
        try:
            self.is_in_folder_view = False
            self.current_folder_path = None
            self.showing_hidden = False

            # Очищаем историю навигации при возврате на главный экран
            self.navigation_history = []
            self.current_navigation_index = -1

            self.add_button.show()
            self.update_navigation_buttons()

            # Безопасное скрытие кнопки
            if hasattr(self, 'show_hidden_button') and self.show_hidden_button:
                self.show_hidden_button.hide()

            self.folder_title.hide()
            self.folders_list.show()
            self.videos_list.hide()

            self.load_folders()

        except Exception as e:
            print(f"Ошибка в show_folder_list: {e}")

    # Add/Added Folders

    def open_folder_content(self, item):
        """Открывает содержимое папки по двойному клику"""
        folder_data = item.data(Qt.ItemDataRole.UserRole)
        folder_path = folder_data["path"]
        display_name = folder_data["name"]

        self.show_folder_content(folder_path, display_name)

    def load_folders(self):
        """Загружает список папок из файла"""
        folders = self.file_manager.load_folders()
        hidden_folders = self.file_manager.get_hidden_items("")  # Скрытые папки из главного списка

        self.folders_list.clear()

        for folder_data in folders:
            folder_path = folder_data["path"]
            # Пропускаем скрытые папки, если не показываем скрытые
            if folder_path not in hidden_folders or self.showing_hidden:
                item = QListWidgetItem(folder_data["name"])
                item.setData(Qt.ItemDataRole.UserRole, folder_data)

                # Если папка скрыта и мы показываем скрытые - делаем ее тусклой
                if folder_path in hidden_folders and self.showing_hidden:
                    item.setBackground(QColor(0, 0, 0, 20))

                self.folders_list.addItem(item)

    def add_folder(self):
        """Открывает диалог выбора папки с возможностью просмотра видеофайлов"""
        # Создаем кастомный диалог выбора папки
        dialog = QFileDialog(self)
        dialog.setWindowTitle("Выберите папку с фильмами")
        dialog.setFileMode(QFileDialog.FileMode.Directory)
        dialog.setOption(QFileDialog.Option.ShowDirsOnly, False)  # Показываем файлы тоже
        dialog.setOption(QFileDialog.Option.DontResolveSymlinks)

        # Устанавливаем фильтр для отображения видеофайлов
        video_filter = "Видео файлы (*.mp4 *.mkv *.avi *.mov *.wmv *.flv *.webm)"
        dialog.setNameFilter(video_filter)
        dialog.selectNameFilter(video_filter)

        # Настраиваем view mode для лучшего отображения
        dialog.setViewMode(QFileDialog.ViewMode.List)

        if dialog.exec() == QFileDialog.DialogCode.Accepted:
            selected_files = dialog.selectedFiles()
            if selected_files:
                folder_path = selected_files[0]

                # Проверяем, что выбрана именно папка, а не файл
                if os.path.isdir(folder_path):
                    self.process_selected_folder(folder_path)
                else:
                    # Если выбран файл, берем его родительскую папку
                    folder_path = os.path.dirname(folder_path)
                    self.process_selected_folder(folder_path)

    def process_selected_folder(self, folder_path):
        """Обрабатывает выбранную папку"""
        # Проверяем, нет ли уже такой папки
        folders = self.file_manager.load_folders()
        for folder in folders:
            if folder["path"] == folder_path:
                QMessageBox.information(self, "Уже добавлено", "Эта папка уже есть в списке.")
                return

        # Добавляем папку
        name = os.path.basename(folder_path.rstrip("/\\"))
        self.file_manager.add_folder(folder_path)

        # Обновляем список
        self.load_folders()

        QMessageBox.information(
            self,
            "Папка добавлена",
            f"Папка '{name}' успешно добавлена!"
        )

    # When In Folder

    def show_folder_content(self, folder_path, display_name, from_navigation=False):
        """Показывает содержимое папки с асинхронной загрузкой статусов"""
        try:
            self.is_in_folder_view = True
            self.current_folder_path = folder_path
            self.showing_hidden = False  # Сбрасываем флаг при открытии новой папки

            # Добавляем в историю навигации, если это не навигация назад
            if not from_navigation:
                self.add_to_navigation_history(folder_path, display_name)

            self.add_button.hide()
            self.update_navigation_buttons()

            # Безопасное обновление кнопки скрытых файлов
            if hasattr(self, 'show_hidden_button') and self.show_hidden_button:
                self.update_show_hidden_button()

            self.folder_title.show()
            self.folder_title.setText(f"Папка: {display_name}\nПуть: {folder_path}")

            self.folders_list.hide()
            self.videos_list.show()
            self.loading_label.show()

            # Останавливаем предыдущую загрузку если есть
            if self.status_loader and self.status_loader.isRunning():
                self.status_loader.terminate()
                self.status_loader.wait()

            # Сначала показываем список без статусов
            self.load_folder_content_basic()

            # Запускаем асинхронную загрузку статусов
            self.load_watch_statuses_async()

        except Exception as e:
            print(f"Ошибка в show_folder_content: {e}")

    def load_video_files_basic(self):
        """Быстрая загрузка списка видео без статусов"""
        self.videos_list.clear()
        self.pending_video_paths = []

        video_extensions = {'.mkv', '.avi', '.mp4', '.mov', '.wmv', '.flv', '.webm'}

        try:
            for file_name in os.listdir(self.current_folder_path):
                file_path = os.path.join(self.current_folder_path, file_name)
                if os.path.isfile(file_path):
                    file_ext = Path(file_name).suffix.lower()
                    if file_ext in video_extensions:
                        item = QListWidgetItem(file_name)
                        item.setData(Qt.ItemDataRole.UserRole, file_path)
                        self.videos_list.addItem(item)
                        self.pending_video_paths.append(file_path)

            if self.videos_list.count() == 0:
                item = QListWidgetItem("Видеофайлы не найдены")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.videos_list.addItem(item)

        except PermissionError:
            item = QListWidgetItem("Нет доступа к папке")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.videos_list.addItem(item)
        except Exception as e:
            item = QListWidgetItem(f"Ошибка: {str(e)}")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.videos_list.addItem(item)

    def load_folder_content_basic(self):
        """Загрузка содержимого папки с учетом статусов просмотра и скрытых элементов"""
        self.videos_list.clear()
        self.pending_video_paths = []

        if not self.current_folder_path:
            return

        video_extensions = {'.mkv', '.avi', '.mp4', '.mov', '.wmv', '.flv', '.webm'}
        hidden_items = self.file_manager.get_hidden_items(self.current_folder_path)

        try:
            # Получаем отсортированное содержимое
            folders, videos = get_windows_sorted_content(self.current_folder_path)

            # Добавляем папки
            for folder_name in folders:
                full_path = os.path.join(self.current_folder_path, folder_name)
                if os.path.isdir(full_path):
                    # Проверяем, не скрыта ли папка
                    if full_path not in hidden_items or self.showing_hidden:
                        item = QListWidgetItem(FOLDER_ICON + folder_name)
                        item.setData(Qt.ItemDataRole.UserRole, full_path)
                        item.setForeground(QColor(100, 150, 255))

                        # Если элемент скрыт и мы показываем скрытые - добавляем визуальное затемнение
                        if full_path in hidden_items and self.showing_hidden:
                            item.setBackground(QColor(255, 255, 255, 80))  # Полупрозрачный белый
                            item.setData(Qt.ItemDataRole.UserRole + 2, "hidden")  # Флаг скрытого элемента

                        self.videos_list.addItem(item)

            # Добавляем видео
            for video_name in videos:
                full_path = os.path.join(self.current_folder_path, video_name)
                if os.path.isfile(full_path):
                    file_ext = Path(video_name).suffix.lower()
                    if file_ext in video_extensions:
                        # Проверяем, не скрыто ли видео
                        if full_path not in hidden_items or self.showing_hidden:
                            display_text = video_name
                            item = QListWidgetItem(display_text)
                            item.setData(Qt.ItemDataRole.UserRole, full_path)
                            self.pending_video_paths.append(full_path)

                            # Загружаем статус просмотра
                            status = self.watched_manager.get_status(full_path)

                            if status:
                                position = status.get("position", 0)
                                percent = status.get("percent", 0)
                                duration = status.get("duration", 0)

                                # Добавляем информацию о прогрессе
                                if duration > 0:
                                    mins = int(position // 60)
                                    secs = int(position % 60)
                                    time_str = f"{mins:02d}:{secs:02d}"
                                    dur_mins = int(duration // 60)
                                    dur_sec = int(duration % 60)
                                    dur_time_str = f"{dur_mins:02d}:{dur_sec:02d}"
                                    display_text += f"  [{time_str}/{dur_time_str}]"
                                    item.setText(display_text)

                                # Изменяем цвет в зависимости от прогресса
                                if percent >= 95:
                                    item.setBackground(QColor(204, 255, 204))
                                elif percent > 0:
                                    item.setBackground(QColor(224, 224, 224))

                                # Устанавливаем процент для делегата
                                item.setData(Qt.ItemDataRole.UserRole + 1, percent)

                            # Если элемент скрыт и мы показываем скрытые - добавляем визуальное затемнение
                            if full_path in hidden_items and self.showing_hidden:
                                # Накладываем полупрозрачный белый поверх существующего фона
                                current_bg = item.background()
                                if current_bg.style() != Qt.BrushStyle.NoBrush:
                                    # Если уже есть фон, смешиваем цвета
                                    base_color = current_bg.color()
                                    overlay_color = QColor(255, 255, 255, 80)
                                    blended_color = QColor(
                                        (base_color.red() + overlay_color.red()) // 2,
                                        (base_color.green() + overlay_color.green()) // 2,
                                        (base_color.blue() + overlay_color.blue()) // 2,
                                        (base_color.alpha() + overlay_color.alpha()) // 2
                                    )
                                    item.setBackground(blended_color)
                                else:
                                    item.setBackground(QColor(255, 255, 255, 80))

                                item.setData(Qt.ItemDataRole.UserRole + 2, "hidden")  # Флаг скрытого элемента

                            self.videos_list.addItem(item)

            if self.videos_list.count() == 0:
                item = QListWidgetItem("Папки и видеофайлы не найдены")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.videos_list.addItem(item)

        except PermissionError:
            item = QListWidgetItem("Нет доступа к папке")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.videos_list.addItem(item)
        except Exception as e:
            item = QListWidgetItem(f"Ошибка: {str(e)}")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.videos_list.addItem(item)

    def load_watch_statuses_async(self):
        """Асинхронно загружает статусы просмотра"""
        if not self.pending_video_paths:
            self.loading_label.hide()
            return

        self.status_loader = WatchStatusLoader(self.watched_manager, self.pending_video_paths)
        self.status_loader.finished.connect(self.on_statuses_loaded)
        self.status_loader.start()

    def on_statuses_loaded(self, statuses: Dict[str, dict]):
        """Обработчик завершения загрузки статусов"""
        self.loading_label.hide()

        # Для массовой загрузки обновляем все элементы
        # self.update_all_video_items()  # Без параметра - обновляем все

    def on_content_item_double_clicked(self, item):
        """Обработчик двойного клика по элементу содержимого"""
        full_path = item.data(Qt.ItemDataRole.UserRole)

        if os.path.isdir(full_path):
            # Если это папка - открываем её
            folder_name = Path(full_path).name
            self.show_folder_content(full_path, folder_name)
        elif os.path.isfile(full_path):
            # Если это видео - воспроизводим
            self.play_selected_video(item)

    def update_video_display(self, path=None):
        """Обновляет отображение видео. Если указан path - только этот элемент, иначе все"""
        if not self.current_folder_path or not self.is_in_folder_view:
            return

        if path:
            # Обновляем только один элемент
            self.update_single_video_item(path)
        else:
            # Обновляем все элементы (старая логика)
            # self.update_all_video_items()
            pass

    def update_single_video_item(self, video_path):
        """Обновляет только один элемент (папку или видео) по полному пути"""
        if not self.current_folder_path:
            return

        # Получаем отсортированное содержимое папки
        folders, videos = get_windows_sorted_content(self.current_folder_path)

        # Находим индекс элемента в объединенном списке
        index = find_content_index(folders, videos, video_path)
        if index == -1:
            return  # Элемент не найден

        # Получаем элемент и обновляем его
        item = self.videos_list.item(index)
        if not item:
            return

        # Определяем тип содержимого
        content_type = get_content_type(video_path)

        if content_type == 'video':
            # Для видео обновляем статус просмотра
            status = self.watched_manager.get_status(video_path)
            display_text = get_item_display_name(video_path, status)

            item.setText(display_text)
            item.setData(Qt.ItemDataRole.UserRole + 1, status.get("percent", 0) if status else 0)

        elif content_type == 'folder':
            # Для папок просто обновляем текст (на случай переименования)
            display_text = get_item_display_name(video_path)
            item.setText(display_text)

            # Обновляем отображение
            self.videos_list.viewport().update()

    # Navigate

    def add_to_navigation_history(self, folder_path, display_name):
        """Добавляет путь в историю навигации"""
        # Если мы не в начале истории, обрезаем историю
        if self.current_navigation_index < len(self.navigation_history) - 1:
            self.navigation_history = self.navigation_history[:self.current_navigation_index + 1]

        self.navigation_history.append({
            'path': folder_path,
            'name': display_name,
        })
        self.current_navigation_index = len(self.navigation_history) - 1

        # Обновляем состояние кнопки "Назад"
        self.update_navigation_buttons()

    def update_navigation_buttons(self):
        """Обновляет состояние кнопок навигации"""
        # Показываем кнопки навигации только когда мы не на главном экране
        is_not_home = self.is_in_folder_view
        self.back_button.setVisible(is_not_home)
        self.home_button.setVisible(is_not_home)

        # Активируем кнопку "Назад" только если есть куда возвращаться
        can_go_back = self.current_navigation_index > 0
        self.back_button.setEnabled(can_go_back)

    def navigate_back(self):
        """Возвращает на предыдущий шаг в навигации"""
        if self.current_navigation_index > 0:
            self.current_navigation_index -= 1
            previous_state = self.navigation_history[self.current_navigation_index]
            self.show_folder_content(previous_state['path'], previous_state['name'], from_navigation=True)
            self.update_navigation_buttons()

    def navigate_home(self):
        """Возвращает на главный экран с добавленными папками"""
        self.show_folder_list()

    def update_show_hidden_button(self):
        """Обновляет состояние кнопки показа скрытых файлов"""
        try:
            # Проверяем, что кнопка существует и инициализирована
            if not hasattr(self, 'show_hidden_button') or self.show_hidden_button is None:
                print("Кнопка show_hidden_button не инициализирована")
                return

            if self.is_in_folder_view and self.current_folder_path:
                try:
                    hidden_items = self.file_manager.get_hidden_items(self.current_folder_path)
                    has_hidden = len(hidden_items) > 0

                    # Безопасное обновление видимости
                    if has_hidden:
                        self.show_hidden_button.show()
                    else:
                        self.show_hidden_button.hide()

                    # Обновляем текст
                    if self.showing_hidden:
                        self.show_hidden_button.setText("Скрыть скрытые")
                    else:
                        self.show_hidden_button.setText("Показать скрытые")

                except Exception as e:
                    print(f"Ошибка при получении скрытых элементов: {e}")
                    self.show_hidden_button.hide()
            else:
                print("Не в режиме просмотра папки или нет текущей папки")
                self.show_hidden_button.hide()

        except Exception as e:
            print(f"Критическая ошибка в update_show_hidden_button: {e}")

    # On Video Play

    def play_selected_video(self, item):
        """Запускает воспроизведение выбранного видео"""
        if not item.flags() & Qt.ItemFlag.ItemIsEnabled:
            return

        # Получаем полный путь к выбранному элементу
        selected_path = item.data(Qt.ItemDataRole.UserRole)

        # Если это папка, а не видео - выходим
        if os.path.isdir(selected_path):
            return

        # Получаем все элементы из списка (папки + видео)
        all_items = []
        for i in range(self.videos_list.count()):
            list_item = self.videos_list.item(i)
            if list_item.flags() & Qt.ItemFlag.ItemIsEnabled:
                item_path = list_item.data(Qt.ItemDataRole.UserRole)
                # Добавляем только видеофайлы (не папки)
                if os.path.isfile(item_path):
                    all_items.append(item_path)

        # Находим индекс выбранного видео в списке только видео
        try:
            start_index = all_items.index(selected_path)
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Видео не найдено в списке.")
            return

        # Получаем настройки
        settings = self.file_manager.load_settings()
        mpv_path = settings.get("mpv_path", "")
        launch_params = settings.get("launch_params", "")
        playlist_count = settings.get("playlist_count", 10)

        # Проверяем путь к mpv
        if not mpv_path or not os.path.exists(mpv_path):
            QMessageBox.critical(self, "Ошибка", "Путь к mpv.exe не задан или не найден.")
            return

        # Определяем диапазон плейлиста
        end_index = start_index + playlist_count
        if end_index > len(all_items):
            end_index = len(all_items)

        to_play = all_items[start_index:end_index]

        # Формируем команду
        cmd = [
            mpv_path,
            *launch_params.split(),
            r"--input-ipc-server=\\.\pipe\mpvsocket",
            *to_play
        ]

        # Добавляем стартовую позицию если есть
        first_video_path = os.path.abspath(to_play[0])
        status = self.watched_manager.get_status(first_video_path)
        if status and not status.get("watched", False):
            position = status.get("position", 0)
            if position > 0:
                cmd.append(f"--start={position}")

        print("Запуск команды:", " ".join(cmd))

        try:
            # Останавливаем предыдущий процесс
            if self.mpv_process and self.mpv_process.poll() is None:
                self.mpv_process.terminate()

            # Запускаем mpv
            self.mpv_process = subprocess.Popen(
                cmd,
                cwd=os.path.dirname(mpv_path),
                shell=False
            )

            # Запускаем IPC клиент
            self.ipc_client.start()

        except Exception as e:
            QMessageBox.critical(
                self,
                "Ошибка запуска",
                f"Не удалось запустить mpv:\n{str(e)}"
            )

    def on_mpv_update(self, path, position, duration):
        """Обработчик обновлений от mpv"""
        if path:
            self.watched_manager.update_progress(path, position, duration)
            self.update_video_display(path)  # Только один элемент

    def cleanup(self):
        """Очистка ресурсов при закрытии"""
        # Останавливаем загрузчик статусов
        if self.status_loader and self.status_loader.isRunning():
            self.status_loader.terminate()
            self.status_loader.wait()

        # Останавливаем mpv и IPC
        if self.mpv_process and self.mpv_process.poll() is None:
            self.mpv_process.terminate()
        self.ipc_client.stop()

    # Folder/Video Context Menu

    def show_folder_context_menu(self, position):
        """Показывает контекстное меню для папок с поддержкой множественного выбора"""
        selected_items = self.folders_list.selectedItems()
        if not selected_items:
            return

        context_menu = QMenu(self)
        is_multiple = len(selected_items) > 1
        self.selected_folder_items = selected_items

        # Добавляем пункт "Показать в проводнике" (только для одиночного выбора)
        if not is_multiple:
            show_action = context_menu.addAction("Показать в проводнике")
            show_action.triggered.connect(self.show_folder_in_explorer)
            context_menu.addSeparator()

        # Добавляем пункт скрытия для папок
        hide_action = context_menu.addAction("Скрыть папку" + ("ы" if is_multiple else ""))
        hide_action.triggered.connect(self.hide_selected_folders)

        if not is_multiple:
            # Одиночный выбор
            item = selected_items[0]
            rename_action = context_menu.addAction("Переименовать")
            rename_action.triggered.connect(lambda: self.rename_folder(item))
            delete_action = context_menu.addAction("Удалить")
            delete_action.triggered.connect(lambda: self.delete_folder(item))
        else:
            # Множественный выбор
            delete_action = context_menu.addAction("Удалить папки")
            delete_action.triggered.connect(self.delete_folders)

        context_menu.exec(self.folders_list.mapToGlobal(position))
        context_menu.deleteLater()

    def show_content_context_menu(self, position):
        """Показывает контекстное меню для содержимого с поддержкой множественного выбора"""
        selected_items = self.videos_list.selectedItems()
        if not selected_items:
            return

        context_menu = QMenu(self)
        is_multiple = len(selected_items) > 1
        self.selected_video_items = selected_items

        # Проверяем, есть ли среди выбранных скрытые элементы
        has_hidden = any(self.is_item_hidden(item) for item in selected_items)

        if has_hidden:
            # Если есть скрытые - показываем опцию показа
            show_action = context_menu.addAction("Показать" + (" все" if is_multiple else ""))
            show_action.triggered.connect(self.show_selected_items)
        else:
            # Если все видимые - показываем опцию скрытия
            hide_action = context_menu.addAction("Скрыть" + (" все" if is_multiple else ""))
            hide_action.triggered.connect(self.hide_selected_items)

        context_menu.addSeparator()

        # Добавляем стандартные опции в зависимости от типа элементов
        if not is_multiple:
            item = selected_items[0]
            full_path = item.data(Qt.ItemDataRole.UserRole)

            if os.path.isdir(full_path):
                show_action = context_menu.addAction("Показать в проводнике")
                show_action.triggered.connect(self.show_folder_in_explorer)
            elif os.path.isfile(full_path):
                show_action = context_menu.addAction("Показать в проводнике")
                show_action.triggered.connect(self.show_video_in_explorer)

                status = self.watched_manager.get_status(full_path)
                is_watched = status.get("watched", False) if status else False

                if is_watched:
                    mark_action = context_menu.addAction("Отметить как не просмотренное")
                    mark_action.triggered.connect(self.mark_videos_unwatched)
                else:
                    mark_action = context_menu.addAction("Отметить как просмотренное")
                    mark_action.triggered.connect(self.mark_videos_watched)

                context_menu.addAction("Очистить историю просмотра", self.clear_videos_history)
                context_menu.addSeparator()
                context_menu.addAction("Переименовать файл", self.rename_video_file)
                context_menu.addAction("Удалить файл", self.delete_videos)
        else:
            # Для множественного выбора
            context_menu.addAction("Отметить как просмотренные", self.mark_videos_watched)
            context_menu.addAction("Отметить как не просмотренные", self.mark_videos_unwatched)
            context_menu.addAction("Очистить историю просмотра", self.clear_videos_history)
            context_menu.addSeparator()
            context_menu.addAction("Удалить файлы", self.delete_videos)

        context_menu.exec(self.videos_list.mapToGlobal(position))
        context_menu.deleteLater()

    def toggle_hidden_files(self):
        """Переключает отображение скрытых файлов"""
        try:
            self.showing_hidden = not self.showing_hidden

            # Обновляем текст кнопки
            if self.showing_hidden:
                self.show_hidden_button.setText("Скрыть скрытые")
            else:
                self.show_hidden_button.setText("Показать скрытые")

            # Перезагружаем содержимое
            if self.current_folder_path:
                self.load_folder_content_basic()

        except Exception as e:
            print(f"Ошибка в toggle_hidden_files: {e}")

    def is_item_hidden(self, item):
        """Проверяет, скрыт ли элемент"""
        if not self.current_folder_path:
            return False

        item_path = item.data(Qt.ItemDataRole.UserRole)
        hidden_items = self.file_manager.get_hidden_items(self.current_folder_path)
        return item_path in hidden_items

    def hide_selected_items(self):
        """Скрывает выбранные элементы"""
        if not hasattr(self, 'selected_content_items') or not self.selected_content_items:
            return

        for item in self.selected_content_items:
            item_path = item.data(Qt.ItemDataRole.UserRole)
            self.file_manager.add_hidden_item(self.current_folder_path, item_path)

        # Обновляем отображение
        self.load_folder_content_basic()
        self.update_show_hidden_button()

    def show_selected_items(self):
        """Показывает выбранные скрытые элементы"""
        if not hasattr(self, 'selected_content_items') or not self.selected_content_items:
            return

        for item in self.selected_content_items:
            item_path = item.data(Qt.ItemDataRole.UserRole)
            self.file_manager.remove_hidden_item(self.current_folder_path, item_path)

        # Обновляем отображение
        self.load_folder_content_basic()
        self.update_show_hidden_button()

    def hide_selected_folders(self):
        """Скрывает выбранные папки из главного списка"""
        if not hasattr(self, 'selected_folder_items') or not self.selected_folder_items:
            return

        for item in self.selected_folder_items:
            folder_data = item.data(Qt.ItemDataRole.UserRole)
            folder_path = folder_data["path"]
            self.file_manager.add_hidden_item("", folder_path)  # Используем пустую строку для главного списка

        # Обновляем список
        self.load_folders()

    def rename_folder(self, item):
        """Изменяет отображаемое имя папки"""
        folder_data = item.data(Qt.ItemDataRole.UserRole)
        folder_path = folder_data["path"]
        current_name = folder_data["name"]

        new_display_name, ok = QInputDialog.getText(
            self,
            "Переименовать папку",
            "Введите новое отображаемое имя:",
            text=current_name
        )

        if ok and new_display_name and new_display_name != current_name:
            item.setText(new_display_name)
            self.file_manager.rename_folder(folder_path, new_display_name)
            folder_data["name"] = new_display_name
            item.setData(Qt.ItemDataRole.UserRole, folder_data)

    def rename_video_file(self):
        """Переименовывает видеофайл"""
        if not self.selected_video_item:
            return

        video_path = self.selected_video_item.data(Qt.ItemDataRole.UserRole)
        current_name = Path(video_path).name

        new_name, ok = QInputDialog.getText(
            self,
            "Переименовать файл",
            "Введите новое имя файла:",
            text=current_name
        )

        if ok and new_name and new_name != current_name:
            try:
                new_path = os.path.join(os.path.dirname(video_path), new_name)
                os.rename(video_path, new_path)

                # Обновляем отображение
                self.show_folder_content(self.current_folder_path, Path(self.current_folder_path).name)

                QMessageBox.information(
                    self,
                    "Переименование",
                    f"Файл успешно переименован:\n{current_name} → {new_name}"
                )

            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    f"Не удалось переименовать файл:\n{str(e)}"
                )

    def show_folder_in_explorer(self):
        """Показывает выбранную папку в проводнике"""
        if not hasattr(self, 'selected_folder_items') or not self.selected_folder_items:
            return

        # Берем первый выбранный элемент
        item = self.selected_folder_items[0]
        folder_data = item.data(Qt.ItemDataRole.UserRole)

        if folder_data and "path" in folder_data:
            folder_path = folder_data["path"]
            if os.path.exists(folder_path):
                success = show_in_explorer(folder_path)
                if not success:
                    QMessageBox.warning(self, "Ошибка", "Не удалось открыть проводник")
            else:
                QMessageBox.warning(self, "Ошибка", "Папка не найдена")

    def show_video_in_explorer(self):
        """Показывает выбранное видео в проводнике"""
        if not hasattr(self, 'selected_video_items') or not self.selected_video_items:
            return

        # Берем первый выбранный элемент (для множественного выбора)
        item = self.selected_video_items[0]
        video_path = item.data(Qt.ItemDataRole.UserRole)

        if video_path and os.path.exists(video_path):
            success = show_in_explorer(video_path)
            if not success:
                QMessageBox.warning(self, "Ошибка", "Не удалось открыть проводник")
        else:
            QMessageBox.warning(self, "Ошибка", "Файл не найден")

    def mark_videos_watched(self):
        """Отмечает выбранные видео как просмотренные"""
        if not hasattr(self, 'selected_video_items') or not self.selected_video_items:
            return

        for item in self.selected_video_items:
            video_path = item.data(Qt.ItemDataRole.UserRole)
            if video_path:
                self.watched_manager.mark_watched(video_path)
                self.update_single_video_item(video_path)

        count = len(self.selected_video_items)
        QMessageBox.information(self, "Статус", f"{count} видео отмечены как просмотренные")

    def mark_videos_unwatched(self):
        """Отмечает выбранные видео как не просмотренные"""
        if not hasattr(self, 'selected_video_items') or not self.selected_video_items:
            return

        for item in self.selected_video_items:
            video_path = item.data(Qt.ItemDataRole.UserRole)
            if video_path:
                self.watched_manager.mark_unwatched(video_path)
                self.update_single_video_item(video_path)

        count = len(self.selected_video_items)
        QMessageBox.information(self, "Статус", f"{count} видео отмечены как не просмотренные")

    def clear_videos_history(self):
        """Очищает историю просмотра выбранных видео - полностью удаляет записи"""
        if not hasattr(self, 'selected_video_items') or not self.selected_video_items:
            return

        video_paths = []
        for item in self.selected_video_items:
            video_path = item.data(Qt.ItemDataRole.UserRole)
            if video_path:
                video_paths.append(video_path)

        if not video_paths:
            return

        # Подтверждение для множественного удаления
        if len(video_paths) > 1:
            reply = QMessageBox.question(
                self,
                "Очистка истории",
                f"Вы уверены, что хотите полностью удалить историю просмотра для {len(video_paths)} видео?\n\n"
                "Это действие невозможно отменить!",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        removed_count = self.watched_manager.remove_batch_status(video_paths)

        # Обновляем отображение для всех затронутых видео
        for video_path in video_paths:
            self.update_single_video_item(video_path)

        if removed_count > 0:
            QMessageBox.information(
                self,
                "История",
                f"История просмотра полностью удалена для {removed_count} из {len(video_paths)} видео"
            )
        else:
            QMessageBox.information(
                self,
                "История",
                "Не найдено истории просмотра для выбранных видео"
            )

    def delete_folder(self, item):
        """Удаляет папку из списка"""
        folder_data = item.data(Qt.ItemDataRole.UserRole)
        folder_path = folder_data["path"]
        display_name = folder_data["name"]

        reply = QMessageBox.question(
            self,
            "Удаление папки",
            f"Вы уверены, что хотите удалить папку '{display_name}' из списка?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.file_manager.remove_folder(folder_path)
            row = self.folders_list.row(item)
            self.folders_list.takeItem(row)

    def delete_folders(self):
        """Удаляет выбранные папки из списка"""
        if not hasattr(self, 'selected_folder_items') or not self.selected_folder_items:
            return

        folders_to_remove = []
        for item in self.selected_folder_items:
            folder_data = item.data(Qt.ItemDataRole.UserRole)
            if folder_data and "path" in folder_data:
                folders_to_remove.append(folder_data["path"])

        count = len(folders_to_remove)
        reply = QMessageBox.question(
            self,
            "Удаление папок",
            f"Вы уверены, что хотите удалить {count} папок из списка?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            for folder_path in folders_to_remove:
                self.file_manager.remove_folder(folder_path)

            # Обновляем список
            self.load_folders()

            QMessageBox.information(
                self,
                "Удаление",
                f"{count} папок удалены из списка"
            )

    def delete_videos(self):
        """Удаляет выбранные видеофайлы"""
        if not hasattr(self, 'selected_video_items') or not self.selected_video_items:
            return

        count = len(self.selected_video_items)
        reply = QMessageBox.question(
            self,
            "Удаление файлов",
            f"Вы уверены, что хотите удалить {count} файлов?\n\n"
            "Это действие невозможно отменить!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            deleted_count = 0
            for item in self.selected_video_items:
                video_path = item.data(Qt.ItemDataRole.UserRole)
                if video_path and os.path.exists(video_path):
                    try:
                        os.remove(video_path)
                        deleted_count += 1
                    except Exception as e:
                        print(f"Ошибка удаления файла {video_path}: {e}")

            # Удаляем историю просмотра для этих видео
            self.clear_videos_history()

            # Обновляем весь список после удаления
            self.show_folder_content(self.current_folder_path, Path(self.current_folder_path).name)

            QMessageBox.information(
                self,
                "Удаление",
                f"Удалено {deleted_count} из {count} файлов"
            )

    def delete_video_file(self):
        """Удаляет видеофайл"""
        if not self.selected_video_item:
            return

        video_path = self.selected_video_item.data(Qt.ItemDataRole.UserRole)
        file_name = Path(video_path).name

        reply = QMessageBox.question(
            self,
            "Удаление файла",
            f"Вы уверены, что хотите удалить файл '{file_name}'?\n\n"
            "Это действие невозможно отменить!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                os.remove(video_path)

                # Удаляем историю просмотра
                self.clear_videos_history()

                # Обновляем отображение
                self.show_folder_content(self.current_folder_path, Path(self.current_folder_path).name)

                QMessageBox.information(
                    self,
                    "Удаление",
                    f"Файл '{file_name}' успешно удален"
                )

            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    f"Не удалось удалить файл:\n{str(e)}"
                )
