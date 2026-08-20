# app.utils.video_utils.py

import locale
import os
import re
from pathlib import Path

VIDEO_EXTENSIONS = (".mp4", ".mkv", ".avi", ".webm", ".mov")
FOLDER_ICON = "📁 "  # Иконка для папок

def natural_key(s):
    """Ключ для естественной сортировки строк (учитывает числа)."""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', s)]


def get_sorted_videos(folder_path):
    """Возвращает отсортированный список видеофайлов из указанной папки."""
    if not os.path.isdir(folder_path):
        return []

    videos = []
    for f in os.listdir(folder_path):
        if f.lower().endswith(VIDEO_EXTENSIONS):
            videos.append(f)

    return sorted(videos, key=natural_key)


def save_playlist_m3u(video_paths, playlist_path):
    """Сохраняет плейлист в формате M3U."""
    with open(playlist_path, 'w', encoding='utf-8') as f:
        for path in video_paths:
            f.write(path + '\n')


def find_video_index(videos, target_path):
    """Находит индекс видео в отсортированном списке по полному пути"""
    target_name = Path(target_path).name
    for i, video in enumerate(videos):
        if video == target_name:
            return i
    return -1


def is_video_file(filename):
    """Проверяет, является ли файл видеофайлом"""
    return filename.lower().endswith(VIDEO_EXTENSIONS)


def get_windows_sorted_content(folder_path):
    """
    Возвращает содержимое папки, отсортированное как в проводнике Windows:
    сначала папки, потом файлы, все в естественном порядке.
    """
    if not os.path.isdir(folder_path):
        return [], []

    try:
        # Устанавливаем локаль для корректной сортировки
        locale.setlocale(locale.LC_ALL, '')

        folders = []
        videos = []

        for item in os.listdir(folder_path):
            full_path = os.path.join(folder_path, item)
            if os.path.isdir(full_path):
                folders.append(item)
            elif item.lower().endswith(VIDEO_EXTENSIONS):
                videos.append(item)

        # Сортируем папки и видео естественным образом
        folders_sorted = sorted(folders, key=natural_key)
        videos_sorted = sorted(videos, key=natural_key)

        return folders_sorted, videos_sorted

    except Exception:
        # Fallback: обычная сортировка если что-то пошло не так
        folders = []
        videos = []

        for item in os.listdir(folder_path):
            full_path = os.path.join(folder_path, item)
            if os.path.isdir(full_path):
                folders.append(item)
            elif item.lower().endswith(VIDEO_EXTENSIONS):
                videos.append(item)

        return sorted(folders), sorted(videos)


def find_content_index(folders, videos, target_path):
    """
    Находит индекс элемента в объединенном списке (папки + видео)
    по полному пути.
    """
    target_name = Path(target_path).name

    # Сначала ищем в папках
    for i, folder in enumerate(folders):
        if folder == target_name:
            return i

    # Затем ищем в видео (с учетом смещения индекса)
    for i, video in enumerate(videos):
        if video == target_name:
            return len(folders) + i

    return -1


def get_content_type(full_path):
    """
    Определяет тип содержимого по полному пути.
    Возвращает 'folder' или 'video'
    """
    if os.path.isdir(full_path):
        return 'folder'
    elif os.path.isfile(full_path) and full_path.lower().endswith(VIDEO_EXTENSIONS):
        return 'video'
    return None


def get_item_display_name(item_path, status=None):
    """
    Формирует отображаемое имя элемента с учетом статуса просмотра.
    """
    display_name = Path(item_path).name
    content_type = get_content_type(item_path)

    if content_type == 'folder':
        return FOLDER_ICON + display_name

    elif content_type == 'video' and status:
        position = status.get("position", 0)
        duration = status.get("duration", 0)

        if duration > 0:
            mins = int(position // 60)
            secs = int(position % 60)
            time_str = f"{mins:02d}:{secs:02d}"
            dur_mins = int(duration // 60)
            dur_sec = int(duration % 60)
            dur_time_str = f"{dur_mins:02d}:{dur_sec:02d}"
            display_name += f"  [{time_str}/{dur_time_str}]"

    return display_name