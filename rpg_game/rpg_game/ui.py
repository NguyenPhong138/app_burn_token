"""Giao diện PySide6: thanh nhân vật bên trái, chat ở giữa, quái và khu vực bên phải."""
import html
import random
import re
import sys
from string import Template

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QImageReader, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QProgressBar,
                               QPushButton, QScrollArea, QSlider, QTextBrowser, QVBoxLayout, QWidget)

import config as cfg
import engine
import storage
from avatar import CropModel

C = dict(bg="#0e1316", panel="#151c20", panel2="#1b242a", line="#2a373e", fg="#ddd8ca", muted="#8d9998",
         brass="#d3a64b", hp="#c8584f", mp="#5b90d2", exp="#7fb56b", bold="#f0e3bd")
MONO = "Consolas, 'JetBrains Mono', 'Courier New', monospace"

QSS = Template("""
* { color: $fg; font-family: 'Segoe UI', 'Alegreya Sans', sans-serif; font-size: 14px; }
QMainWindow, QWidget#root { background: $bg; }
QFrame#side, QFrame#right { background: $panel; border: 0; }
QFrame#side { border-right: 1px solid $line; }
QFrame#right { border-left: 1px solid $line; }
QFrame#dock { background: $panel2; border-top: 1px solid $line; }
QFrame#title { background: $panel2; border-bottom: 1px solid $line; }
QLabel#titleText { font-family: $mono; font-size: 13px; font-weight: 600; }
QLabel#titleWhere { font-family: $mono; font-size: 12px; color: $muted; }
QLabel#name { font-family: 'Almendra', 'Palatino Linotype', Georgia, serif; font-size: 24px; font-weight: bold; }
QLabel#head { font-family: 'Almendra', 'Palatino Linotype', Georgia, serif; font-size: 15px; color: $brass; }
QLabel#muted, QLabel#barLabel { color: $muted; }
QLabel#barLabel, QLabel#barValue { font-family: $mono; font-size: 12px; }
QLabel#gold { color: $brass; font-family: $mono; }
QLabel#tileCap { color: $muted; font-family: $mono; font-size: 11px; }
QLabel#tileVal { font-family: $mono; font-size: 16px; font-weight: 600; }
QLabel#tileVal[buffed="true"] { color: $brass; }
QFrame#tile { border: 1px solid $line; border-radius: 3px; }
QFrame#enemy { border: 1px solid $hp; border-radius: 4px; background: $panel2; }
QLabel#enemyName { font-family: 'Almendra', 'Palatino Linotype', Georgia, serif; font-size: 18px; }
QLabel#lockOn { color: $hp; font-family: $mono; font-size: 16px; font-weight: 600; }
QLabel#lockOff { color: $exp; font-family: $mono; font-size: 14px; }
QProgressBar { background: $bg; border: 1px solid $line; border-radius: 2px; }
QProgressBar#hp::chunk, QProgressBar#ehp::chunk { background: $hp; }
QProgressBar#mp::chunk { background: $mp; }
QProgressBar#exp::chunk { background: $exp; }
QTextBrowser { background: $panel; border: 0; padding: 8px; font-size: 15px; }
QLineEdit { background: $bg; border: 1px solid $line; border-radius: 4px; padding: 8px 10px; font-family: $mono; font-size: 15px; }
QLineEdit:focus { border: 1px solid $brass; }
QPushButton { background: $panel; border: 1px solid $line; border-radius: 3px; padding: 4px 10px; font-family: $mono; font-size: 12px; }
QPushButton:hover { border-color: $brass; color: $brass; }
QPushButton#send { background: $brass; color: #1a1507; border: 0; padding: 8px 18px; font-family: 'Segoe UI', sans-serif; font-size: 14px; font-weight: bold; }
QPushButton#battle { border-color: $hp; }
QDialog { background: $bg; }
QFrame#card { background: $panel; border: 1px solid $line; border-radius: 4px; }
QFrame#card[current="true"] { border: 1px solid $brass; }
QLabel#cardTitle { font-family: 'Almendra', 'Palatino Linotype', Georgia, serif; font-size: 18px; }
QLabel#typing { color: $muted; font-family: $mono; font-size: 12px; }
QPushButton#slotBtn { padding: 3px 10px; }
QPushButton#danger { border-color: $hp; color: $hp; }
QPushButton#danger:hover { background: $hp; color: $bg; }
QPushButton#primary { background: $brass; color: #1a1507; border: 0; font-weight: bold; padding: 6px 16px; }
QLabel#avatar { border: 1px solid $line; }
QLabel#sideName { font-family: 'Almendra', 'Palatino Linotype', Georgia, serif; font-size: 19px; font-weight: bold; }
QScrollArea { border: 0; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
""").substitute(C, mono=MONO)


# ---------- chuyển tin nhắn thành HTML (hàm thuần, không phụ thuộc Qt) ----------
def _inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", rf'<b style="color:{C["bold"]}">\1</b>', t)
    t = re.sub(r"`([^`]+)`", rf'<span style="font-family:{MONO};color:{C["brass"]}">\1</span>', t)
    return t


def fmt_gm(text):
    parts = text.split("```")
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            code = html.escape(part.strip("\n"), quote=False)
            out.append(f'<pre style="font-family:{MONO}; font-size:13px; background-color:{C["bg"]}; margin:4px 0">{code}</pre>')
        else:
            for line in part.split("\n"):
                if line:
                    out.append(f'<p style="margin:0 0 4px 0">{_inline(line)}</p>')
    return "".join(out)


def msg_html(kind, body_html):
    tag, color = ("Tôi", C["muted"]) if kind == "me" else ("GM", C["brass"])
    return (f'<table width="100%" cellspacing="0" cellpadding="4"><tr>'
            f'<td width="40" valign="top" style="color:{color}; font-family:{MONO}; font-size:12px">{tag}</td>'
            f'<td valign="top">{body_html}</td></tr></table>')


def split_command(text):
    t = text.lower().split()
    return t[1:] if t and t[0] == "rpg" else t


def needs_delay(state, text):
    """Lệnh đổi trạng thái game thì GM trả lời sau một khoảng chờ. Lệnh xem thông tin và bước tạo nhân vật trả lời ngay."""
    if state["setup"] or cfg.COMMAND_DELAY[1] <= 0:
        return False
    t = split_command(text)
    if not t or t[0] in cfg.INSTANT_COMMANDS:
        return False
    return not (t[0] == "area" and len(t) == 1)


def pick_delay():
    return random.uniform(*cfg.COMMAND_DELAY)


# ---------- widget nhỏ ----------
class Bar(QWidget):
    def __init__(self, label, kind):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        name = QLabel(label)
        name.setObjectName("barLabel")
        self.value = QLabel("0 / 0")
        self.value.setObjectName("barValue")
        row.addWidget(name)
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
    def __init__(self, cap):
        super().__init__()
        self.setObjectName("tile")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(0)
        c = QLabel(cap)
        c.setObjectName("tileCap")
        self.val = QLabel("0")
        self.val.setObjectName("tileVal")
        lay.addWidget(c)
        lay.addWidget(self.val)

    def set(self, v, buffed=False):
        self.val.setText(str(v))
        self.val.setProperty("buffed", "true" if buffed else "false")
        self.val.style().unpolish(self.val)  # để QSS nhận lại thuộc tính vừa đổi
        self.val.style().polish(self.val)


AVATAR_COLORS = {"knight": "#4f6f8f", "priestess": "#6c8f5a", "archer": "#a8873c", None: "#3a4a52"}


def make_avatar(slot, name, cls, size):
    """Avatar của slot nếu đã có ảnh, nếu chưa thì ô giữ chỗ: chữ cái đầu của tên trên nền màu theo class."""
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


def label(text="", name=None, wrap=False):
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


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


class CmdInput(QLineEdit):
    """Ô nhập lệnh, phím mũi tên lên xuống để gọi lại lệnh cũ."""

    def __init__(self):
        super().__init__()
        self.history, self.idx = [], 0

    def remember(self, text):
        self.history.append(text)
        self.idx = len(self.history)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Up and self.history:
            self.idx = max(0, self.idx - 1)
            self.setText(self.history[self.idx])
        elif e.key() == Qt.Key.Key_Down and self.history:
            self.idx = min(len(self.history), self.idx + 1)
            self.setText(self.history[self.idx] if self.idx < len(self.history) else "")
        else:
            super().keyPressEvent(e)


class CropView(QWidget):
    """Hiện ảnh gốc với một khung vuông. Kéo để di chuyển khung, lăn chuột để đổi cỡ."""

    def __init__(self, image, on_change):
        super().__init__()
        self.img, self.on_change = image, on_change
        self.model = CropModel(image.width(), image.height())
        self.drag = None
        self.setMinimumSize(460, 360)
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    def _fit(self):
        """Tỉ lệ thu phóng và góc trên trái để ảnh vừa khung hiển thị."""
        k = max(0.01, min((self.width() - 24) / self.img.width(), (self.height() - 24) / self.img.height()))
        return k, (self.width() - self.img.width() * k) / 2, (self.height() - self.img.height() * k) / 2

    def _crop_rect(self):
        k, ox, oy = self._fit()
        m = self.model
        return QRectF(ox + (m.cx - m.side / 2) * k, oy + (m.cy - m.side / 2) * k, m.side * k, m.side * k)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor(C["bg"]))
        k, ox, oy = self._fit()
        target = QRectF(ox, oy, self.img.width() * k, self.img.height() * k)
        p.drawImage(target, self.img)
        r = self._crop_rect()
        shade = QColor(0, 0, 0, 150)  # phủ tối phần ngoài khung
        p.fillRect(QRectF(target.left(), target.top(), target.width(), r.top() - target.top()), shade)
        p.fillRect(QRectF(target.left(), r.bottom(), target.width(), target.bottom() - r.bottom()), shade)
        p.fillRect(QRectF(target.left(), r.top(), r.left() - target.left(), r.height()), shade)
        p.fillRect(QRectF(r.right(), r.top(), target.right() - r.right(), r.height()), shade)
        thin = QPen(QColor(255, 255, 255, 70))
        p.setPen(thin)
        for i in (1, 2):  # lưới chia ba
            p.drawLine(QPointF(r.left() + r.width() * i / 3, r.top()), QPointF(r.left() + r.width() * i / 3, r.bottom()))
            p.drawLine(QPointF(r.left(), r.top() + r.height() * i / 3), QPointF(r.right(), r.top() + r.height() * i / 3))
        edge = QPen(QColor(C["brass"]))
        edge.setWidth(2)
        p.setPen(edge)
        p.drawRect(r)
        p.end()

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        pos = e.position()
        if not self._crop_rect().contains(pos):  # bấm ngoài khung thì đưa khung tới đó
            k, ox, oy = self._fit()
            self.model.center_at((pos.x() - ox) / k, (pos.y() - oy) / k)
            self.update()
            self.on_change()
        self.drag = pos

    def mouseMoveEvent(self, e):
        if self.drag is None:
            return
        k, _, _ = self._fit()
        pos = e.position()
        self.model.move((pos.x() - self.drag.x()) / k, (pos.y() - self.drag.y()) / k)
        self.drag = pos
        self.update()
        self.on_change()

    def mouseReleaseEvent(self, e):
        self.drag = None

    def wheelEvent(self, e):
        self.model.zoom(1 / 1.08 if e.angleDelta().y() > 0 else 1.08)
        self.update()
        self.on_change()

    def result(self):
        x, y, s = self.model.rect()
        return self.img.copy(x, y, s, s)


class CropDialog(QDialog):
    """Cắt ảnh thành hình vuông. Sau exec() nếu bấm Lưu thì result_image là QImage vuông AVATAR_SIZE."""

    def __init__(self, parent, image):
        super().__init__(parent)
        self.setWindowTitle("Cắt ảnh đại diện")
        self.setModal(True)
        self.result_image = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)
        lay.addWidget(label("Chọn vùng làm ảnh đại diện", "name"))
        lay.addWidget(label("Kéo để di chuyển khung, lăn chuột hoặc kéo thanh trượt để đổi cỡ khung.", "muted", wrap=True))
        self.view = CropView(image, self._changed)
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        row.setSpacing(12)
        self.preview = QLabel()
        self.preview.setObjectName("avatar")
        self.preview.setFixedSize(96, 96)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setEnabled(self.view.model.adjustable)
        self.slider.valueChanged.connect(self._slider)
        row.addWidget(self.preview)
        row.addWidget(label("Cỡ khung", "muted"))
        row.addWidget(self.slider, 1)
        lay.addLayout(row)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Hủy")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Lưu ảnh")
        ok.setObjectName("primary")
        ok.clicked.connect(self._accept)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        lay.addLayout(buttons)
        self._changed()

    def _slider(self, v):
        self.view.model.set_from_slider(v)
        self.view.update()
        self._update_preview()

    def _changed(self):  # khung đổi do kéo hoặc lăn chuột: đồng bộ thanh trượt, không kích hoạt lại _slider
        self.slider.blockSignals(True)
        self.slider.setValue(self.view.model.slider_value())
        self.slider.blockSignals(False)
        self._update_preview()

    def _update_preview(self):
        img = self.view.result().scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
        self.preview.setPixmap(QPixmap.fromImage(img))

    def _accept(self):
        size = cfg.AVATAR_SIZE
        self.result_image = self.view.result().scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.accept()


class SlotDialog(QDialog):
    """Chọn slot để chơi. Sau exec(): chosen là slot được chọn (hoặc None), deleted_current báo slot đang chơi vừa bị xóa."""

    def __init__(self, parent, current=None, last=None):
        super().__init__(parent)
        self.setWindowTitle("Chọn lượt chơi")
        self.setModal(True)
        self.setMinimumWidth(540)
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


# ---------- cửa sổ chính ----------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("rpg.exe")
        self.resize(1120, 700)
        self.setMinimumSize(900, 560)
        self.slot = None            # slot đang chơi, chọn trong start()
        self.state = engine.new_game()
        self._was_locked = False
        self._avatar_key = None
        self.queue, self.busy, self.gen = [], False, 0   # hàng chờ lệnh, đang chờ GM trả lời, số thế hệ (đổi slot thì tăng)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        title = QFrame()
        title.setObjectName("title")
        tl = QHBoxLayout(title)
        tl.setContentsMargins(14, 7, 14, 7)
        tl.addWidget(label("rpg.exe", "titleText"))
        tl.addStretch(1)
        self.where = label("Aldenmere", "titleWhere")
        tl.addWidget(self.where)
        self.slot_lbl = label("", "titleWhere")
        tl.addWidget(self.slot_lbl)
        slot_btn = QPushButton("Đổi slot")
        slot_btn.setObjectName("slotBtn")
        slot_btn.clicked.connect(self._open_slots)
        tl.addWidget(slot_btn)
        outer.addWidget(title)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_side())
        body.addLayout(self._build_center(), 1)
        body.addWidget(self._build_right())
        outer.addLayout(body, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)

        self._refresh()

    # --- dựng giao diện ---
    def _build_side(self):
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(280)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(16, 16, 16, 16)
        col.setSpacing(14)

        self.s_name = label("Lữ khách", "sideName", wrap=True)
        self.s_class = label("", "muted")
        self.avatar = AvatarLabel(72, self._pick_avatar)
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addStretch(1)
        names.addWidget(self.s_name)
        names.addWidget(self.s_class)
        names.addStretch(1)
        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(self.avatar)
        head.addLayout(names, 1)
        col.addLayout(head)

        self.b_hp, self.b_mp, self.b_exp = Bar("HP", "hp"), Bar("MP", "mp"), Bar("EXP", "exp")
        bars = QVBoxLayout()
        bars.setSpacing(9)
        for b in (self.b_hp, self.b_mp, self.b_exp):
            bars.addWidget(b)
        col.addLayout(bars)

        tiles = QHBoxLayout()
        tiles.setSpacing(6)
        self.t_atk, self.t_def, self.t_dex, self.t_luck = Tile("ATK"), Tile("DEF"), Tile("DEX"), Tile("LUCK")
        for tile in (self.t_atk, self.t_def, self.t_dex, self.t_luck):
            tiles.addWidget(tile)
        col.addLayout(tiles)

        w, self.s_gold = kv_row("Vàng")
        self.s_gold.setObjectName("gold")
        col.addWidget(w)
        w, self.s_points = kv_row("Điểm kỹ năng")
        self.s_points.setTextFormat(Qt.TextFormat.RichText)
        col.addWidget(w)
        w, self.s_status = kv_row("Trạng thái")
        col.addWidget(w)

        col.addWidget(label("Kỹ năng", "head"))
        self.s_skills = []
        for _ in range(engine.NUM_SKILLS):
            lb = label("", wrap=True)
            lb.setTextFormat(Qt.TextFormat.RichText)
            self.s_skills.append(lb)
            col.addWidget(lb)

        col.addWidget(label("Trang bị", "head"))
        self.s_gear = {}
        for slot, text in (("w", "Vũ khí"), ("a", "Giáp"), ("b", "Giày")):
            w, v = kv_row(text)
            self.s_gear[slot] = v
            col.addWidget(w)

        col.addWidget(label("Túi đồ", "head"))
        self.s_inv = {}
        for k, it in engine.ITEMS.items():
            w, v = kv_row(it["name"])
            self.s_inv[k] = v
            col.addWidget(w)
        col.addStretch(1)
        scroll.setWidget(inner)
        lay.addWidget(scroll)
        return side

    def _build_right(self):
        right = QFrame()
        right.setObjectName("right")
        right.setFixedWidth(250)
        col = QVBoxLayout(right)
        col.setContentsMargins(16, 16, 16, 16)
        col.setSpacing(14)

        col.addWidget(label("Khu vực", "head"))
        self.r_area = label("", wrap=True)
        self.r_diff = label("", "muted")
        col.addWidget(self.r_area)
        col.addWidget(self.r_diff)

        col.addWidget(label("Đối thủ", "head"))
        self.r_idle = label("Chưa có trận nào. Gõ hunt để tìm quái.", "muted", wrap=True)
        col.addWidget(self.r_idle)
        self.enemy = QFrame()
        self.enemy.setObjectName("enemy")
        el = QVBoxLayout(self.enemy)
        el.setContentsMargins(12, 10, 12, 10)
        el.setSpacing(8)
        self.e_name = label("", "enemyName", wrap=True)
        self.e_bar = Bar("HP", "ehp")
        self.e_stats = label("", "muted")
        for wdg in (self.e_name, self.e_bar, self.e_stats):
            el.addWidget(wdg)
        col.addWidget(self.enemy)

        col.addWidget(label("Nghỉ ngơi", "head"))
        self.r_fights = label("", "muted")
        self.r_lock = label("", "lockOff")
        col.addWidget(self.r_fights)
        col.addWidget(self.r_lock)
        col.addStretch(1)
        return right

    def _build_center(self):
        center = QVBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(0)
        self.log = QTextBrowser()
        self.log.setOpenLinks(False)
        center.addWidget(self.log, 1)

        dock = QFrame()
        dock.setObjectName("dock")
        dl = QVBoxLayout(dock)
        dl.setContentsMargins(16, 10, 16, 12)
        dl.setSpacing(8)
        self.chips_rows = []
        for _ in range(2):
            r = QHBoxLayout()
            r.setSpacing(6)
            dl.addLayout(r)
            self.chips_rows.append(r)
        self.typing = label("GM đang trả lời...", "typing")
        self.typing.setVisible(False)
        dl.addWidget(self.typing)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(label("rpg", "gold"))
        self.input = CmdInput()
        self.input.setPlaceholderText("hunt, shop, help...")
        self.input.returnPressed.connect(self._submit)
        send = QPushButton("Gửi")
        send.setObjectName("send")
        send.clicked.connect(self._submit)
        row.addWidget(self.input, 1)
        row.addWidget(send)
        dl.addLayout(row)
        center.addWidget(dock)
        return center

    # --- hiển thị ---
    def _add(self, kind, body_html):
        self.log.append(msg_html(kind, body_html))
        bar = self.log.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _gm(self, lines):
        for t in lines:
            self._add("gm", fmt_gm(t))

    def _chip_rows(self):
        """Danh sách chip theo hàng: mỗi chip là (chữ hiện, lệnh, có phải lệnh trận đánh)."""
        s = self.state
        if s["setup"] == "class":
            return [[(k, k, False) for k in engine.CLASSES]]
        if s["setup"]:
            return []
        if s["battle"]:
            row = [("atk", "atk", True)]
            for i in engine.unlocked_skills(s):
                info = engine.skill_info(s, i)
                row.append((f"{info['name']} ({info['cost']})", f"skill {i + 1}", True))
            row += [(f"item hp ({s['inv']['hp']})", "item hp", True), (f"item mp ({s['inv']['mp']})", "item mp", True), ("esc", "esc", True)]
            return [row]
        rows = [[(c, c, False) for c in ("hunt", "boss", "area", "shop", "rest", "help")]]
        if s["points"] > 0:
            row = [(f"add {k}", f"add {k}", False) for k in ("atk", "def", "dex", "luck", "hp", "mp")]
            if s["points"] >= cfg.SKILL_UPGRADE_COST:
                row += [(f"upgrade {i + 1}", f"upgrade {i + 1}", False) for i in engine.unlocked_skills(s)]
            rows.append(row)
        return rows

    def _render_chips(self):
        data = self._chip_rows()
        for n, lay in enumerate(self.chips_rows):
            while lay.count():
                item = lay.takeAt(0)
                w = item.widget()
                if w:
                    w.deleteLater()
            for text, cmd, battle in (data[n] if n < len(data) else []):
                b = QPushButton(text)
                if battle:
                    b.setObjectName("battle")
                b.clicked.connect(lambda _=False, c=cmd: self._run(c))
                lay.addWidget(b)
            lay.addStretch(1)

    def _refresh_avatar(self):
        """Vẽ lại avatar khi slot, tên, class hoặc file ảnh đổi."""
        path = storage.avatar_path(self.slot) if self.slot else None
        try:
            stamp = path.stat().st_mtime_ns if path is not None and path.exists() else 0
        except OSError:
            stamp = 0
        key = (self.slot, self.state["name"], self.state["cls"], stamp)
        if key != self._avatar_key:
            self._avatar_key = key
            self.avatar.setPixmap(make_avatar(self.slot, self.state["name"], self.state["cls"], 72))

    def _pick_avatar(self):
        if self.slot is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Chọn ảnh đại diện", "", "Ảnh (*.jpg *.jpeg *.png *.bmp *.webp *.gif);;Tất cả (*)")
        if not path:
            return
        reader = QImageReader(path)
        reader.setAutoTransform(True)  # xoay đúng chiều theo thông tin EXIF của ảnh chụp từ điện thoại
        size = reader.size()
        if size.isValid() and max(size.width(), size.height()) > 3000:  # ảnh quá lớn thì thu nhỏ khi đọc cho nhẹ
            k = 3000 / max(size.width(), size.height())
            reader.setScaledSize(QSize(int(size.width() * k), int(size.height() * k)))
        img = reader.read()
        if img.isNull():
            self._gm(["Không đọc được ảnh này. Hãy chọn file jpg, png, bmp hoặc webp."])
            return
        dlg = CropDialog(self, img)
        if dlg.exec() and dlg.result_image is not None:
            storage.avatars_dir().mkdir(parents=True, exist_ok=True)
            if dlg.result_image.save(str(storage.avatar_path(self.slot)), "PNG"):
                self._refresh_avatar()
            else:
                self._gm(["Không lưu được ảnh đại diện. Kiểm tra quyền ghi vào thư mục lưu."])

    def _refresh(self):
        s = self.state
        left = engine.lock_remaining(s)
        self._refresh_avatar()
        if not s["cls"]:
            self.s_name.setText(s["name"] or "Lữ khách")
            self.s_class.setText("Chưa chọn class")
            self._render_chips()
            return
        st = engine.stats(s)
        self.s_name.setText(s["name"])
        self.s_class.setText(f"{engine.CLASSES[s['cls']]['label']} · cấp {s['lv']}")
        self.b_hp.set(s["hp"], st["max_hp"])
        self.b_mp.set(s["mp"], st["max_mp"])
        self.b_exp.set(s["exp"], engine.next_exp(s["lv"]))
        self.t_atk.set(st["atk"], st["atk_buffed"])
        self.t_def.set(st["def"], st["def_buffed"])
        self.t_dex.set(st["dex"])
        self.t_luck.set(st["luck"])
        self.s_points.setText(f'<span style="color:{C["brass"]}"><b>{s["points"]}</b></span>' if s["points"] else "0")
        for i, lb in enumerate(self.s_skills):
            info = engine.skill_info(s, i)
            name, desc = html.escape(info["name"]), html.escape(info["desc"])
            if info["unlocked"]:
                lb.setText(f'<b style="color:{C["bold"]}">{name}</b> <span style="color:{C["muted"]}">· bậc {info["up"]}/{cfg.SKILL_MAX_UPGRADE} · {info["cost"]} mana</span>'
                           f'<br><span style="color:{C["muted"]}">{desc}</span>')
            else:
                lb.setText(f'<span style="color:{C["muted"]}"><b>{name}</b><br>Mở ở cấp {info["req"]}</span>')
        self.s_gold.setText(str(s["gold"]))

        buffs = []
        if s["pot_buff"]["atk"] > 0:
            buffs.append(f"Sức mạnh {s['pot_buff']['atk']} trận")
        if s["pot_buff"]["def"] > 0:
            buffs.append(f"Bền da {s['pot_buff']['def']} trận")
        if s["battle"]:
            buffs += [f"{f['label']} {f['turns']} lượt" for f in s["battle"]["buffs"].values()]
        self.s_status.setText(", ".join(buffs) if buffs else "bình thường")
        for slot, lb in self.s_gear.items():
            t = s["gear"][slot]
            lb.setText(engine.gear_item(s["cls"], slot, t)["name"] if t else "chưa có")
        for k, lb in self.s_inv.items():
            lb.setText(str(s["inv"][k]))

        self.r_area.setText(engine.AREAS[s["area"]]["name"])
        self.r_diff.setText(f"Độ khó: {engine.DIFFS[s['diff']]['name']}")
        self.where.setText(engine.area_label(s) + (" · đang chiến đấu" if s["battle"] else ""))
        if s["battle"]:
            e = s["battle"]["enemy"]
            self.e_name.setText(e["name"] + (" (boss)" if s["battle"]["boss"] else ""))
            self.e_bar.set(e["hp"], e["max_hp"])
            self.e_stats.setText(f"ATK {e['atk']} · DEF {e['def']} · DEX {e['dex']} · LUCK {e.get('luck', 0)}")
        self.enemy.setVisible(bool(s["battle"]))
        self.r_idle.setVisible(not s["battle"])
        self._render_lock(left)
        self._render_chips()

    def _render_lock(self, left):
        s = self.state
        self.r_fights.setText(f"Trận liên tiếp: {s['fights']}/{cfg.FIGHTS_PER_BREAK}")
        if left > 0:
            reason = "Hồi phục" if s["lock_reason"] == "death" else "Nghỉ"
            self.r_lock.setObjectName("lockOn")
            self.r_lock.setText(f"{reason}: {engine.fmt_time(left)}")
        else:
            self.r_lock.setObjectName("lockOff")
            self.r_lock.setText("Sẵn sàng chiến đấu")
        self.r_lock.style().unpolish(self.r_lock)
        self.r_lock.style().polish(self.r_lock)

    def _tick(self):
        if not self.state["cls"]:
            return
        left = engine.lock_remaining(self.state)
        self._render_lock(left)
        if self._was_locked and left == 0:
            self._gm(["Bạn đã hồi sức xong, có thể đánh tiếp. Gõ `rpg hunt`."])
        self._was_locked = left > 0

    # --- xử lý lệnh ---
    def _submit(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.input.remember(text)
            self._run(text)

    def _run(self, text):
        text = text.strip()
        if not text or self.slot is None:
            return
        s = self.state
        shown = text if (s["setup"] or text.lower().startswith("rpg")) else "rpg " + text
        self._add("me", f'<span style="font-family:{MONO}">{html.escape(shown, quote=False)}</span>')
        t = split_command(text)
        if not s["setup"] and t and t[0] in ("slot", "slots"):
            self._open_slots()
            return
        if len(self.queue) >= cfg.MAX_QUEUED_COMMANDS:
            self._gm(["Bạn gõ nhanh quá, lệnh này bị bỏ qua."])
            return
        self.queue.append(text)
        self._pump()

    def _pump(self):
        """Xử lý lệnh trong hàng chờ theo thứ tự. Mỗi lệnh đổi trạng thái cách nhau 0.5-1 giây."""
        if self.busy or not self.queue:
            return
        text = self.queue.pop(0)
        if needs_delay(self.state, text):
            self.busy = True
            self.typing.setVisible(True)
            gen = self.gen
            QTimer.singleShot(int(pick_delay() * 1000), lambda: self._finish(text, gen))
        else:
            self._execute(text)
            self._pump()

    def _finish(self, text, gen):
        if gen != self.gen:  # đã đổi slot trong lúc chờ, bỏ lệnh này
            return
        self.busy = False
        self.typing.setVisible(False)
        self._execute(text)
        self._pump()

    def _execute(self, text):
        s = self.state
        self._gm(engine.exec_command(s, text))
        self._was_locked = engine.lock_remaining(s) > 0
        self._save()
        self._refresh()
        self.input.setFocus()

    # --- slot ---
    def start(self):
        """Gọi một lần sau khi hiện cửa sổ: phải chọn slot rồi mới chơi. Trả về False nếu người chơi thoát."""
        storage.migrate_legacy()
        dlg = SlotDialog(self, current=None, last=storage.last_slot())
        dlg.exec()
        if dlg.chosen is None:
            self.close()
            return False
        self._load_slot(dlg.chosen)
        return True

    def _open_slots(self):
        if self.slot is None:
            return
        dlg = SlotDialog(self, current=self.slot)
        dlg.exec()
        if dlg.chosen is not None:
            self._switch(dlg.chosen, discard_current=dlg.deleted_current)
        elif dlg.deleted_current:
            self._switch(self.slot, discard_current=True)

    def _switch(self, n, discard_current=False):
        if self.slot is not None and not discard_current:
            self._save()
        self._load_slot(n)

    def _load_slot(self, n):
        self.gen += 1  # hủy mọi lệnh đang chờ của slot cũ
        self.queue, self.busy = [], False
        self.typing.setVisible(False)
        self.slot = n
        self.state = storage.load_slot(n) or engine.new_game()
        storage.set_last_slot(n)
        self._was_locked = engine.lock_remaining(self.state) > 0
        self.log.clear()
        self.slot_lbl.setText(f"Slot {n}")
        self._gm(engine.greeting(self.state))
        self._refresh()
        self.input.setFocus()

    def _save(self):
        if self.slot is not None:
            storage.save_slot(self.slot, self.state)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(QSS)
    win = MainWindow()
    win.show()
    if not win.start():
        sys.exit(0)
    sys.exit(app.exec())
