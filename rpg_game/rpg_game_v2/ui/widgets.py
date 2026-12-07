"""Widget nhỏ dùng lại nhiều chỗ: thanh máu, ô chỉ số, avatar, nhãn."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from game import storage
from .theme import C


def label(text="", name=None, wrap=False):
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def repolish(w):
    """Bắt QSS đọc lại thuộc tính vừa đổi bằng setProperty."""
    w.style().unpolish(w)
    w.style().polish(w)


def kv_row(key):
    """Một dòng 'tên ... giá trị'. Trả về (widget, label giá trị)."""
    w = QWidget()
    row = QHBoxLayout(w)
    row.setContentsMargins(0, 0, 0, 0)
    k = label(key, "muted")
    v = label("", wrap=True)
    v.setAlignment(Qt.AlignmentFlag.AlignRight)
    row.addWidget(k)
    row.addStretch(1)
    row.addWidget(v)
    return w, v


class Bar(QWidget):
    def __init__(self, text, kind):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.name = label(text, "barLabel")
        self.value = label("0 / 0", "barValue")
        row.addWidget(self.name)
        row.addStretch(1)
        row.addWidget(self.value)
        self.bar = QProgressBar()
        self.bar.setObjectName(kind)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        lay.addLayout(row)
        lay.addWidget(self.bar)

    def set(self, cur, mx):
        mx = max(1, int(mx))
        cur = max(0, min(int(cur), mx))
        self.bar.setRange(0, mx)
        self.bar.setValue(cur)
        self.value.setText(f"{cur} / {mx}")


class Tile(QFrame):
    """Ô chỉ số (ATK, DEF...). Có nút + hiện khi còn điểm kỹ năng."""

    def __init__(self, cap, on_plus=None, tip=""):
        super().__init__()
        self.setObjectName("tile")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 4, 4, 4)
        col = QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(label(cap, "tileCap"))
        self.val = label("0", "tileVal")
        col.addWidget(self.val)
        lay.addLayout(col, 1)
        self.plus = QPushButton("+")
        self.plus.setObjectName("plus")
        self.plus.setFixedSize(22, 22)
        self.plus.setVisible(False)
        if on_plus:
            self.plus.clicked.connect(on_plus)
        lay.addWidget(self.plus, 0, Qt.AlignmentFlag.AlignVCenter)
        if tip:
            self.setToolTip(tip)

    def set(self, v, buffed=False, can_add=False):
        self.val.setText(str(v))
        self.val.setProperty("buffed", "true" if buffed else "false")
        repolish(self.val)
        self.plus.setVisible(can_add)


AVATAR_COLORS = {"knight": "#4f6f8f", "priestess": "#6c8f5a", "archer": "#a8873c", "mage": "#5a3a8a", None: "#3a4a52"}


def make_avatar(slot, name, cls, size):
    """Avatar của slot nếu đã có ảnh; nếu chưa: chữ cái đầu của tên trên nền màu theo class."""
    path = storage.avatar_path(slot) if slot else None
    if path is not None and path.exists():
        img = QImage(str(path))  # đọc qua QImage để không dính bộ nhớ đệm khi ảnh vừa được đổi
        if not img.isNull():
            return QPixmap.fromImage(img.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
    pm = QPixmap(size, size)
    pm.fill(QColor(AVATAR_COLORS.get(cls, AVATAR_COLORS[None])))
    p = QPainter(pm)
    p.setPen(QColor(C["fg"]))
    f = QFont()
    f.setPixelSize(int(size * 0.5))
    f.setBold(True)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, (name.strip()[:1] or "?").upper())
    p.end()
    return pm


def hero_pixmap(cls, scale=1):
    """Hình pixel nhân vật quay mặt ra (assets/hero/<class>_down_0.png) phóng `scale` lần."""
    from .scene import assets, qt_images
    return QPixmap.fromImage(qt_images.scaled(("icon", cls), assets.hero_icon(cls), scale))


class AvatarLabel(QLabel):
    """Ô avatar, bấm vào để đổi ảnh."""

    def __init__(self, size, on_click):
        super().__init__()
        self.setObjectName("avatar")
        self.setFixedSize(size, size)
        self.on_click = on_click
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Bấm để đổi ảnh đại diện")

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.on_click()

