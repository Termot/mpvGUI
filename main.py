import os
import sys

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
from widgets.main_window import MainWindow


def main():
    app = QApplication(sys.argv)

    # Устанавливаем иконку для приложения
    icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = MainWindow()
    window.show()

    # Обработка закрытия приложения
    def on_app_close():
        if hasattr(window, 'cinema_tab'):
            window.cinema_tab.cleanup()
        sys.exit(0)

    app.aboutToQuit.connect(on_app_close)
    sys.exit(app.exec())


if __name__ == '__main__':
    main()