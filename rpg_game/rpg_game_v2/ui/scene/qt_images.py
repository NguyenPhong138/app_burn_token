"""Đổi lưới màu của sprites.py thành QImage, phóng to giữ nét pixel, nhuộm màu khi trúng đòn; vẽ bản đồ."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter

from . import sprites as SP

_cache = {}


def grid_to_image(grid, tint=None):
    w, h = SP.size(grid)
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c:
                img.setPixelColor(x, y, QColor(c))
    return tint_image(img, tint) if tint else img


def tint_image(img, tint):
    """tint "white": nháy trắng; "#rrggbb": pha 2/3 màu đó lên mọi điểm có màu. Giữ nguyên độ trong suốt."""
    out = img.convertToFormat(QImage.Format.Format_ARGB32)
    t = QColor(255, 255, 255) if tint == "white" else QColor(tint)
    for y in range(out.height()):
        for x in range(out.width()):
            c = out.pixelColor(x, y)
            if c.alpha() == 0:
                continue
            if tint == "white":
                out.setPixelColor(x, y, QColor(255, 255, 255, c.alpha()))
            else:
                out.setPixelColor(x, y, QColor((c.red() + t.red() * 2) // 3, (c.green() + t.green() * 2) // 3,
                                               (c.blue() + t.blue() * 2) // 3, c.alpha()))
    return out


def scaled(key, img, scale, tint=None):
    """Ảnh `img` phóng `scale` lần (nearest neighbor), có nhuộm màu, lưu đệm theo key."""
    k = (key, scale, tint)
    out = _cache.get(k)
    if out is None:
        base = tint_image(img, tint) if tint else img
        out = base.scaled(max(1, round(base.width() * scale)), max(1, round(base.height() * scale)),
                          Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation)
        _cache[k] = out
    return out


def cached(key, grid, scale, tint=None):
    """Như scaled() nhưng nhận lưới màu."""
    k = ("grid", key)
    base = _cache.get(k)
    if base is None:
        base = _cache[k] = grid_to_image(grid)
    return scaled(key, base, scale, tint)


def render_map(tile_kind, width, height, seed=1):
    """Vẽ cả bản đồ ra một QImage ở độ phân giải gốc (16 px mỗi ô). Đồ trang trí đặt chân ở đáy ô."""
    from . import assets
    ts = SP.TILESETS[tile_kind]
    tiles, decos = SP.build_map(tile_kind, width, height, seed)
    img = QImage(width * 16, height * 16, QImage.Format.Format_ARGB32)
    p = QPainter(img)
    for y, row in enumerate(tiles):
        for x, kind in enumerate(row):
            p.drawImage(x * 16, y * 16, grid_to_image(SP.tile_grid(tile_kind, kind, x, y, seed)))
    for x, y, name in sorted(decos, key=lambda d: d[1]):  # vẽ hàng trên trước để đồ hàng dưới đè lên
        d = assets.deco(name)
        if d is None:
            continue
        p.drawImage(x * 16 + 8 - d.width() // 2, max(-d.height() // 2, y * 16 + 16 - d.height()), d)
    r, g, b, a = ts["fog"]
    p.fillRect(img.rect(), QColor(r, g, b, a))
    p.end()
    return img
