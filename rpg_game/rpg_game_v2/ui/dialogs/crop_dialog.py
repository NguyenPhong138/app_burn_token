"""Hộp cắt ảnh đại diện thành hình vuông."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from game import config as cfg
from ..crop_model import CropModel
from ..theme import C
from ..widgets import label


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
        shade = QColor(0, 0, 0, 150)
        p.fillRect(QRectF(target.left(), target.top(), target.width(), r.top() - target.top()), shade)
        p.fillRect(QRectF(target.left(), r.bottom(), target.width(), target.bottom() - r.bottom()), shade)
        p.fillRect(QRectF(target.left(), r.top(), r.left() - target.left(), r.height()), shade)
        p.fillRect(QRectF(r.right(), r.top(), target.right() - r.right(), r.height()), shade)
        p.setPen(QPen(QColor(255, 255, 255, 70)))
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
    """Sau exec(): nếu bấm Lưu thì result_image là QImage vuông AVATAR_SIZE."""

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
