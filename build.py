import os
import sys
import PyInstaller.__main__
import shutil


def add_paths():
    """Добавляем пути к модулям в sys.path"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.append(os.path.join(current_dir, 'widgets'))
    sys.path.append(os.path.join(current_dir, 'utils'))


def build_app():
    add_paths()

    # Очищаем предыдущие сборки
    if os.path.exists('dist'):
        shutil.rmtree('dist')
    if os.path.exists('build'):
        shutil.rmtree('build')

    # Параметры сборки
    params = [
        'main.py',
        '--name=VideoPlayer',
        '--windowed',
        '--onefile',
        '--add-data=icon.ico;.',
        '--add-data=data;data',
        '--add-data=widgets;widgets',
        '--add-data=utils;utils',
        '--clean',
        '--noconfirm',
    ]

    # Скрытые импорты
    hidden_imports = [
        'widgets.cinema_tab',
        'widgets.gradient_delegate',
        'widgets.main_window',
        'widgets.settings_tab',
        'widgets.sidebar',
        'widgets.visual_tab',
        'utils.explorer_utils',
        'utils.file_manager',
        'utils.mpv_ipc',
        'utils.style_manager',
        'utils.video_utils',
        'utils.watched_manager',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        'win32pipe',
        'win32file',
        'pywintypes',
    ]

    for imp in hidden_imports:
        params.append(f'--hidden-import={imp}')

    # Добавляем иконку если есть
    if os.path.exists('icon.ico'):
        params.append('--icon=icon.ico')

    PyInstaller.__main__.run(params)


if __name__ == '__main__':
    build_app()