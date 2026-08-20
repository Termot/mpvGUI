# app.utils.video_player.py

import os
import subprocess
from pathlib import Path
from app.utils.file_manager import FileManager
from app.utils.mpv_ipc import MPVIPCClient


class VideoPlayer:
    def __init__(self):
        self.file_manager = FileManager()
        self.mpv_process = None
        self.ipc_client = MPVIPCClient()
        self.ipc_client.on_update = self._on_mpv_update

    def get_sorted_videos(self, folder_path):
        """Возвращает отсортированный список видеофайлов"""
        video_extensions = {'.mkv', '.avi', '.mp4', '.mov', '.wmv', '.flv', '.webm'}
        videos = []

        try:
            for file_name in os.listdir(folder_path):
                file_path = os.path.join(folder_path, file_name)
                if os.path.isfile(file_path):
                    file_ext = Path(file_name).suffix.lower()
                    if file_ext in video_extensions:
                        videos.append(file_name)
            return sorted(videos)
        except Exception:
            return []

    def num_playlist(self):
        """Возвращает количество видео в плейлисте из настроек"""
        settings = self.file_manager.load_settings()
        return settings.get("playlist_count", 10)

    def play_videos(self, folder_path, start_index=0):
        """Запускает воспроизведение видео"""
        settings = self.file_manager.load_settings()
        mpv_path = settings.get("mpv_path", "")

        if not mpv_path or not os.path.exists(mpv_path):
            raise Exception("Путь к mpv.exe не задан или не найден.")

        videos = self.get_sorted_videos(folder_path)
        if not videos:
            raise Exception("Видеофайлы не найдены.")

        # Определяем диапазон для плейлиста
        end_index = start_index + self.num_playlist()
        if end_index > len(videos):
            end_index = len(videos)

        to_play = videos[start_index:end_index]
        video_paths = [os.path.join(folder_path, v) for v in to_play]

        # Формируем команду
        cmd = [
            mpv_path,
            settings.get("launch_params", ""),
            r"--input-ipc-server=\\.\pipe\mpvsocket",
            *video_paths
        ]

        # Запускаем mpv
        try:
            self.mpv_process = subprocess.Popen(
                cmd,
                cwd=os.path.dirname(mpv_path),
                shell=False
            )

            # Запускаем IPC клиент
            self.ipc_client.start()

            return True

        except Exception as e:
            raise Exception(f"Ошибка запуска mpv: {str(e)}")

    def stop_playback(self):
        """Останавливает воспроизведение"""
        if self.mpv_process:
            try:
                self.mpv_process.terminate()
                self.mpv_process.wait(timeout=5)
            except:
                try:
                    self.mpv_process.kill()
                except:
                    pass
            finally:
                self.mpv_process = None

        self.ipc_client.stop()

    def _on_mpv_update(self, path, position, duration):
        """Обработчик обновления состояния mpv"""
        print(f"MPV Update - Path: {path}, Position: {position}, Duration: {duration}")
        # Здесь можно добавить логику сохранения прогресса просмотра

    def is_playing(self):
        """Проверяет, идет ли воспроизведение"""
        return self.mpv_process and self.mpv_process.poll() is None