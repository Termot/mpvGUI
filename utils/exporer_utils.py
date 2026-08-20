import os
import subprocess
import platform


def show_in_explorer(path):
    """
    Открывает проводник и выделяет файл или папку.
    Работает на Windows, macOS и Linux.
    """
    if not path or not os.path.exists(path):
        return False

    try:
        if platform.system() == "Windows":
            # Windows: открываем проводник и выделяем файл/папку
            if os.path.isfile(path):
                subprocess.run(['explorer', '/select,', os.path.normpath(path)])
            else:
                subprocess.run(['explorer', os.path.normpath(path)])
            return True

        elif platform.system() == "Darwin":  # macOS
            if os.path.isfile(path):
                subprocess.run(['open', '-R', path])
            else:
                subprocess.run(['open', path])
            return True

        elif platform.system() == "Linux":
            # Попробуем разные файловые менеджеры для Linux
            file_managers = ['nautilus', 'dolphin', 'thunar', 'pcmanfm']
            for manager in file_managers:
                try:
                    if os.path.isfile(path):
                        # Для файлов открываем папку (не все менеджеры поддерживают выделение)
                        subprocess.run([manager, os.path.dirname(path)])
                    else:
                        subprocess.run([manager, path])
                    return True
                except FileNotFoundError:
                    continue
            return False

    except Exception as e:
        print(f"Ошибка открытия проводника: {e}")
        return False

    return False


def reveal_file(file_path):
    """Алиас для show_in_explorer"""
    return show_in_explorer(file_path)


def open_folder(folder_path):
    """Алиас для открытия папки"""
    return show_in_explorer(folder_path)