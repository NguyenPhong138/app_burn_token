"""Toán học của khung cắt avatar. Không phụ thuộc Qt nên test được.

Ảnh có kích thước iw x ih. Khung cắt luôn là hình vuông, nằm gọn trong ảnh.
cx, cy là tâm khung, side là cạnh khung, đều tính theo điểm ảnh của ảnh gốc.
"""


class CropModel:
    def __init__(self, iw, ih, min_side=64):
        self.iw, self.ih = max(1, int(iw)), max(1, int(ih))
        self.max_side = float(min(self.iw, self.ih))
        self.min_side = float(min(min_side, self.max_side))
        self.side = self.max_side              # mở ra là khung lớn nhất, người dùng thu nhỏ dần
        self.cx, self.cy = self.iw / 2, self.ih / 2

    def clamp(self):
        h = self.side / 2
        self.cx = min(max(self.cx, h), self.iw - h)
        self.cy = min(max(self.cy, h), self.ih - h)

    def set_side(self, v):
        self.side = min(max(float(v), self.min_side), self.max_side)
        self.clamp()

    def zoom(self, factor):
        """factor < 1 thu nhỏ khung (phóng to vùng cắt), factor > 1 mở rộng khung."""
        self.set_side(self.side * factor)

    def move(self, dx, dy):
        self.cx += dx
        self.cy += dy
        self.clamp()

    def center_at(self, x, y):
        self.cx, self.cy = x, y
        self.clamp()

    # slider 0..100: 0 = khung nhỏ nhất, 100 = lớn nhất
    @property
    def adjustable(self):
        return self.max_side > self.min_side

    def slider_value(self):
        if not self.adjustable:
            return 100
        return round((self.side - self.min_side) / (self.max_side - self.min_side) * 100)

    def set_from_slider(self, v):
        self.set_side(self.min_side + (self.max_side - self.min_side) * v / 100)

    def rect(self):
        """Hình vuông cắt (x, y, cạnh) bằng số nguyên, luôn nằm trong ảnh."""
        s = max(1, min(int(round(self.side)), self.iw, self.ih))
        x = max(0, min(int(round(self.cx - self.side / 2)), self.iw - s))
        y = max(0, min(int(round(self.cy - self.side / 2)), self.ih - s))
        return x, y, s
