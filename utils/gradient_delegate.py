# app.utils.gradient_delegate.py

from PyQt6.QtWidgets import QStyledItemDelegate
from PyQt6.QtGui import QLinearGradient, QColor
from PyQt6.QtCore import Qt


class GradientDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        percent_watched = index.data(Qt.ItemDataRole.UserRole + 1)

        # 1. Рисуем градиент прогресса как фон
        if percent_watched and percent_watched > 0:
            rect = option.rect
            gradient_width = int(rect.width() * percent_watched / 100)

            if gradient_width > 0:
                painter.save()
                gradient = QLinearGradient(rect.left(), rect.top(),
                                           rect.left() + gradient_width, rect.top())
                gradient.setColorAt(0, QColor(0, 100, 0, 180))
                gradient.setColorAt(1, QColor(0, 150, 0, 150))
                painter.fillRect(rect.left(), rect.top(), gradient_width, rect.height(), gradient)
                painter.restore()

        # 2. Рисуем стандартный элемент (текст, выделение и т.д.)
        # Это гарантирует, что текст будет поверх градиента
        super().paint(painter, option, index)