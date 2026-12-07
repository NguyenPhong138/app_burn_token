"""Màn hình chọn slot lưu."""
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from game import storage
from ..widgets import label, make_avatar


class SlotDialog(QDialog):
    """Sau exec(): chosen là slot được chọn (hoặc None), deleted_current báo slot đang chơi vừa bị xóa."""

    def __init__(self, parent, current=None, last=None):
        super().__init__(parent)
        self.setWindowTitle("Chọn lượt chơi")
        self.setModal(True)
        self.setMinimumWidth(560)
        self.current, self.last = current, last
        self.chosen, self.deleted_current, self._confirm = None, False, None
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(20, 20, 20, 20)
        self.root.setSpacing(10)
        self._build()

    def _clear(self):
        while self.root.count():
            item = self.root.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

    def _build(self):
        self._clear()
        self.root.addWidget(label("Chọn lượt chơi", "name"))
        self.root.addWidget(label("Tiến trình tự lưu theo từng slot, không cần bấm lưu.", "muted"))
        for n, info in enumerate(storage.summaries(), 1):
            self.root.addWidget(self._card(n, info))
        close = QPushButton("Đóng" if self.current else "Thoát game")
        close.clicked.connect(self.reject)
        self.root.addWidget(close)

    def _card(self, n, info):
        card = QFrame()
        card.setObjectName("card")
        card.setProperty("current", "true" if n == self.current else "false")
        row = QHBoxLayout(card)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(10)
        tag = f"Slot {n}"
        if n == self.current:
            tag += " · đang chơi"
        elif n == self.last and self.current is None:
            tag += " · chơi gần nhất"
        thumb = QLabel()
        thumb.setObjectName("avatar")
        thumb.setFixedSize(52, 52)
        thumb.setPixmap(make_avatar(n, info["name"], info["cls"], 52) if info else make_avatar(None, "+", None, 52))
        row.addWidget(thumb)
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(label(info["title"] if info else "Trống", "cardTitle", wrap=True))
        text.addWidget(label(f"{tag} · {info['detail']}" if info else f"{tag} · bấm Tạo mới để bắt đầu", "muted", wrap=True))
        row.addLayout(text, 1)
        play = QPushButton("Chơi" if info else "Tạo mới")
        play.setObjectName("primary")
        play.clicked.connect(lambda _=False, k=n: self._play(k))
        row.addWidget(play)
        if info:
            d = QPushButton("Bấm lại để xóa" if self._confirm == n else "Xóa")
            d.setObjectName("danger")
            d.clicked.connect(lambda _=False, k=n: self._delete(k))
            row.addWidget(d)
        return card

    def _play(self, n):
        self.chosen = n
        self.accept()

    def _delete(self, n):
        if self._confirm == n:  # bấm lần hai mới xóa thật
            storage.delete_slot(n)
            self._confirm = None
            if n == self.current:
                self.deleted_current = True
        else:
            self._confirm = n
        self._build()
