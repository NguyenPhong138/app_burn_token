"""Chọn khu vực và độ khó."""
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QPushButton, QVBoxLayout

from game import core
from ..widgets import label


class AreaDialog(QDialog):
    """Sau exec(): choice là (khu, độ khó) tính từ 1, hoặc None."""

    def __init__(self, parent, s):
        super().__init__(parent)
        self.setWindowTitle("Khu vực")
        self.setModal(True)
        self.setMinimumWidth(560)
        self.choice = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)
        lay.addWidget(label("Chọn nơi farm", "name"))
        lay.addWidget(label("Hạ boss khu N mở khu N+1, độ khó kế tiếp của khu N và nút Tự động đánh ở khu N.", "muted", wrap=True))
        for a in core.town.area_options(s):
            card = QFrame()
            card.setObjectName("card")
            here = a["index"] == s["area"]
            card.setProperty("current", "true" if here else "false")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            title = a["name"] if a["unlocked"] else f"??? (hạ boss khu {a['index']} để mở)"
            if a["auto"]:
                title += " · có Tự động"
            row.addWidget(label(f"{a['index'] + 1}. {title}", "cardTitle"), 1)
            for j, (dname, ok) in enumerate(a["diffs"]):
                b = QPushButton(dname)
                b.setEnabled(ok)
                b.setObjectName("primary" if here and j == s["diff"] else "small")
                b.clicked.connect(lambda _=False, n=a["index"] + 1, d=j + 1: self._pick(n, d))
                row.addWidget(b)
            lay.addWidget(card)
        close = QPushButton("Đóng")
        close.clicked.connect(self.reject)
        lay.addWidget(close)

    def _pick(self, n, d):
        self.choice = (n, d)
        self.accept()
