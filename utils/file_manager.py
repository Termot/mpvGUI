# app.utils.file_manager.py

import json
import os
from pathlib import Path


class FileManager:
    def __init__(self):
        self.data_dir = Path("data")
        self.folders_file = self.data_dir / "folders.json"
        self.settings_file = self.data_dir / "settings.json"
        self.hidden_files_file = self.data_dir / "hidden_files.json"
        self.ensure_data_directory()

    def ensure_data_directory(self):
        """Создает папку data если ее нет"""
        if not self.data_dir.exists():
            self.data_dir.mkdir(parents=True)

    def load_folders(self):
        """Загружает список папок из JSON файла"""
        if not self.folders_file.exists():
            return []

        try:
            with open(self.folders_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def save_folders(self, folders):
        """Сохраняет список папок в JSON файл"""
        with open(self.folders_file, 'w', encoding='utf-8') as f:
            json.dump(folders, f, ensure_ascii=False, indent=2)

    def add_folder(self, folder_path):
        """Добавляет папку в список"""
        folders = self.load_folders()

        # Проверяем, нет ли уже такой папки
        for folder in folders:
            if folder["path"] == folder_path:
                return folders

        folders.append({
            "path": folder_path,
            "name": Path(folder_path).name
        })
        self.save_folders(folders)
        return folders

    def remove_folder(self, folder_path):
        """Удаляет папку из списка"""
        folders = self.load_folders()
        folders = [f for f in folders if f["path"] != folder_path]
        self.save_folders(folders)
        return folders

    def rename_folder(self, folder_path, new_name):
        """Изменяет отображаемое имя папки"""
        folders = self.load_folders()
        for folder in folders:
            if folder["path"] == folder_path:
                folder["name"] = new_name
                break
        self.save_folders(folders)
        return folders

    # В методе load_settings добавляем параметры по умолчанию
    def load_settings(self):
        """Загружает настройки из JSON файла"""
        default_settings = {
            "mpv_path": "",
            "window_width": 800,
            "window_height": 600,
            "playlist_count": 10,
            "launch_params": "--no-border --profile=nothing",
            "style": "dark"
        }

        if not self.settings_file.exists():
            return default_settings

        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                loaded_settings = json.load(f)
                # Объединяем настройки, сохраняя текущие launch_params если они есть
                result = {**default_settings, **loaded_settings}
                # Если в загруженных настройках есть launch_params, используем их
                if "launch_params" in loaded_settings:
                    result["launch_params"] = loaded_settings["launch_params"]
                return result
        except (json.JSONDecodeError, FileNotFoundError):
            return default_settings

    def save_settings(self, settings):
        """Сохраняет настройки в JSON файл"""
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)

    def save_mpv_path(self, mpv_path):
        """Сохраняет путь к mpv.exe"""
        settings = self.load_settings()
        settings["mpv_path"] = mpv_path
        self.save_settings(settings)
        return settings

    # Работа со скрытыми файлами

    def load_hidden_files(self):
        """Загружает список скрытых файлов и папок"""
        try:
            if not self.hidden_files_file.exists():
                return {}

            with open(self.hidden_files_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Убедимся, что это словарь
                return data if isinstance(data, dict) else {}

        except (json.JSONDecodeError, FileNotFoundError):
            return {}
        except Exception as e:
            print(f"Ошибка загрузки hidden_files: {e}")
            return {}

    def save_hidden_files(self, hidden_files):
        """Сохраняет список скрытых файлов и папок"""
        with open(self.hidden_files_file, 'w', encoding='utf-8') as f:
            json.dump(hidden_files, f, ensure_ascii=False, indent=2)

    def add_hidden_item(self, folder_path, item_path):
        """Добавляет элемент в скрытые для конкретной папки"""
        hidden_files = self.load_hidden_files()

        if folder_path not in hidden_files:
            hidden_files[folder_path] = []

        if item_path not in hidden_files[folder_path]:
            hidden_files[folder_path].append(item_path)

        self.save_hidden_files(hidden_files)

    def remove_hidden_item(self, folder_path, item_path):
        """Удаляет элемент из скрытых для конкретной папки"""
        hidden_files = self.load_hidden_files()

        if folder_path in hidden_files and item_path in hidden_files[folder_path]:
            hidden_files[folder_path].remove(item_path)
            # Если список пустой, удаляем запись папки
            if not hidden_files[folder_path]:
                del hidden_files[folder_path]

        self.save_hidden_files(hidden_files)

    def get_hidden_items(self, folder_path):
        """Возвращает список скрытых элементов для папки"""
        try:
            hidden_files = self.load_hidden_files()
            # Убедимся, что folder_path - строка
            folder_path_str = str(folder_path) if folder_path else ""
            return hidden_files.get(folder_path_str, [])
        except Exception as e:
            print(f"Ошибка в get_hidden_items: {e}")
            return []