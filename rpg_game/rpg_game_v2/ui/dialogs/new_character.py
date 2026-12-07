"""Tạo nhân vật: đặt tên và chọn class khởi đầu (thẻ có hình pixel, mô tả tự xuống dòng)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from game import config as cfg
from ..widgets import label, repolish, hero_pixmap


class ClassCard(QFrame):
    """Thẻ chọn class: bấm vào để chọn. Chữ dài tự xuống dòng."""

    def __init__(self, cls, on_pick):
        super().__init__()
        self.cls, self.on_pick = cls, on_pick
        self.setObjectName("classCard")
        self.setProperty("checked", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        c = cfg.CLASSES[cls]
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)
        pic = QLabel()
        pic.setPixmap(hero_pixmap(cls, 2))
        pic.setAlignment(Qt.AlignmentFlag.AlignTop)
        lay.addWidget(pic, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(4)
        col.addWidget(label(c["label"], "cardHead"))
        col.addWidget(label(f"HP {c['hp']} · MP {c['mp']}\nATK {c['atk']} · DEF {c['def']} · RES {c['res']}\n"
                            f"DEX {c['dex']} · LUCK {c['luck']}", "muted"))
        col.addWidget(label(f"Đánh thường: {'phép' if c.get('atk_type') == 'arts' else 'vật lý'}", "muted"))
        col.addWidget(label(c["blurb"], wrap=True))
        col.addStretch(1)
        lay.addLayout(col, 1)
        self.setMinimumWidth(200)

    def set_checked(self, on):
        self.setProperty("checked", "true" if on else "false")
        repolish(self)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.on_pick(self.cls)


class NewCharacterDialog(QDialog):
    """Sau exec(): name và cls là lựa chọn của người chơi."""

    def __init__(self, parent, name=""):
        super().__init__(parent)
        self.setWindowTitle("Tạo nhân vật")
        self.setModal(True)
        self.setMinimumWidth(760)
        self.name, self.cls = "", None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(12)
        lay.addWidget(label("Chào mừng đến Vương quốc Aldenmere", "name"))
        lay.addWidget(label("Tên của bạn", "head"))
        self.edit = QLineEdit(name)
        self.edit.setMaxLength(16)
        self.edit.setPlaceholderText("Tối đa 16 ký tự")
        self.edit.textChanged.connect(self._check)
        lay.addWidget(self.edit)
        lay.addWidget(label("Chọn class", "head"))
        row = QHBoxLayout()
        row.setSpacing(10)
        self.cards = {}
        for k, c in cfg.CLASSES.items():
            if c.get("unlock"):
                continue
            card = ClassCard(k, self._pick)
            self.cards[k] = card
            row.addWidget(card, 1)
        lay.addLayout(row)
        locked = [c["label"] for c in cfg.CLASSES.values() if c.get("unlock")]
        if locked:
            lay.addWidget(label("Class mở khóa sau, chiêu mộ ở Nhà nghỉ: " + ", ".join(locked) + ".", "muted", wrap=True))
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Để sau")
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("Bắt đầu")
        self.ok.setObjectName("primary")
        self.ok.clicked.connect(self._accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.ok)
        lay.addLayout(buttons)
        self._check()
        self.edit.setFocus(Qt.FocusReason.OtherFocusReason)

    def _pick(self, cls):
        self.cls = cls
        for k, card in self.cards.items():
            card.set_checked(k == cls)
        self._check()

    def _check(self):
        self.ok.setEnabled(bool(self.edit.text().strip()) and self.cls is not None)

    def _accept(self):
        if self.cls is None or not self.edit.text().strip():
            return
        self.name = self.edit.text().strip()
        self.accept()
