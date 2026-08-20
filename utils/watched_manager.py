import json
import os
from pathlib import Path
from typing import Dict, List


class WatchedManager:
    def __init__(self):
        self.data_dir = Path("data")
        self.watched_file = self.data_dir / "watched.json"
        self.watched_data: Dict[str, dict] = {}
        self.ensure_data_directory()
        self.load_data()

    def ensure_data_directory(self):
        """Создает папку data если ее нет"""
        if not self.data_dir.exists():
            self.data_dir.mkdir(parents=True)

    def load_data(self):
        """Загружает данные о просмотренных файлах"""
        self.watched_data = {}
        if not self.watched_file.exists():
            return

        try:
            with open(self.watched_file, 'r', encoding='utf-8') as f:
                self.watched_data = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            self.watched_data = {}

    def get_batch_status(self, file_paths: List[str]) -> Dict[str, dict]:
        """Возвращает статусы для нескольких файлов сразу"""
        result = {}
        for file_path in file_paths:
            abs_path = os.path.abspath(file_path)
            result[file_path] = self.watched_data.get(abs_path, {})
        return result

    # Остальные методы без изменений...
    def get_status(self, file_path):
        """Возвращает статус просмотра файла"""
        abs_path = os.path.abspath(file_path)
        return self.watched_data.get(abs_path, {})

    def update_progress(self, file_path, position, duration):
        """Обновляет прогресс просмотра"""
        if not duration or duration <= 0:
            return

        abs_path = os.path.abspath(file_path)
        percent = (position / duration) * 100 if duration > 0 else 0
        watched = percent >= 95  # Считаем просмотренным если >95%

        self.watched_data[abs_path] = {
            "position": position,
            "duration": duration,
            "percent": percent,
            "watched": watched
        }
        self.save_data()

    def save_data(self):
        """Сохраняет данные о просмотренных файлах"""
        with open(self.watched_file, 'w', encoding='utf-8') as f:
            json.dump(self.watched_data, f, ensure_ascii=False, indent=2)

    def mark_watched(self, file_path):
        """Отмечает файл как просмотренный"""
        abs_path = os.path.abspath(file_path)

        if abs_path in self.watched_data:
            self.watched_data[abs_path]["watched"] = True
            self.watched_data[abs_path]["percent"] = 100
        else:
            self.watched_data[abs_path] = {
                "position": 0,
                "duration": 1,
                "percent": 100,
                "watched": True
            }
        self.save_data()

    def mark_unwatched(self, file_path):
        """Отмечает файл как непросмотренный"""
        abs_path = os.path.abspath(file_path)

        if abs_path in self.watched_data:
            self.watched_data[abs_path]["watched"] = False
            self.watched_data[abs_path]["percent"] = 0
            self.watched_data[abs_path]["position"] = 0
        else:
            self.watched_data[abs_path] = {
                "position": 0,
                "duration": 1,
                "percent": 0,
                "watched": False
            }
        self.save_data()

    def cleanup_missing_entries(self, existing_paths):
        """Очищает записи об отсутствующих файлах"""
        abs_existing_paths = {os.path.abspath(p) for p in existing_paths}

        # Удаляем записи для файлов которых нет
        keys_to_remove = [k for k in self.watched_data.keys() if k not in abs_existing_paths]
        for key in keys_to_remove:
            del self.watched_data[key]

        self.save_data()

    def remove_watched_status(self, file_path):
        """Полностью удаляет запись о просмотре файла"""
        abs_path = os.path.abspath(file_path)

        if abs_path in self.watched_data:
            del self.watched_data[abs_path]
            self.save_data()
            return True
        return False

    def remove_batch_status(self, file_paths):
        """Удаляет записи о просмотре для нескольких файлов"""
        removed_count = 0
        for file_path in file_paths:
            abs_path = os.path.abspath(file_path)
            if abs_path in self.watched_data:
                del self.watched_data[abs_path]
                removed_count += 1

        if removed_count > 0:
            self.save_data()

        return removed_count