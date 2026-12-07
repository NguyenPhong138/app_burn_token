"""Khởi động giao diện."""
import sys

from PySide6.QtWidgets import QApplication

from .main_window import MainWindow
from .theme import QSS


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(QSS)
    win = MainWindow()
    win.show()
    if not win.start():
        sys.exit(0)
    sys.exit(app.exec())
