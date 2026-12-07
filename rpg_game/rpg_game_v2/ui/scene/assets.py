"""Đọc sprite PNG trong assets/ (tạo bằng tools/import_sheet.py và tools/draw_extras.py).

Thiếu file nào thì dùng hình lưới ký tự cũ trong sprites.py (phóng 2 lần cho cùng cỡ), nên game vẫn chạy được.

  assets/hero/<class>_<hướng>_<khung>.png   hướng: down, up, left, right; khung: 0, 1, 2...
  assets/hero/<class>_<attack|skill>_<khung>.png  đánh thường / dùng kỹ năng (quay phải), số khung ghi trong frames.json
  assets/mon/<tên>.png                      quái, quay mặt sang trái (hoặc ra phía người xem)
  assets/boss/<tên>_<tư thế>.png            boss có nhiều tư thế: appear, left (đứng), attack, charge, ultimate, cast...
  assets/deco/<tên>.png                     đồ trang trí bản đồ
"""
import json
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from game import config as cfg
from . import qt_images as QI
from . import sprites as SP

FACINGS = ("down", "up", "left", "right")
_cache = {}


def root():
    base = getattr(sys, "_MEIPASS", None)  # bản exe đóng gói bằng PyInstaller
    if base is None:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, "assets")


def image(name):
    """QImage của assets/<name>.png, hoặc None nếu không có."""
    if name not in _cache:
        path = os.path.join(root(), name + ".png")
        img = QImage(path) if os.path.exists(path) else None
        _cache[name] = img if img is not None and not img.isNull() else None
    return _cache[name]


def _from_grid(grid, scale=2):
    img = QI.grid_to_image(grid)
    return img.scaled(img.width() * scale, img.height() * scale, Qt.AspectRatioMode.IgnoreAspectRatio,
                      Qt.TransformationMode.FastTransformation)


def _manifest():
    """assets/hero/frames.json: số khung mỗi hướng của từng class (do tools/import_sprites.py ghi)."""
    if "manifest" not in _cache:
        try:
            with open(os.path.join(root(), "hero", "frames.json"), encoding="utf-8") as f:
                _cache["manifest"] = json.load(f)
        except (OSError, ValueError):
            _cache["manifest"] = {}
    return _cache["manifest"]


def hero_frames(cls):
    """{hướng: [QImage...]} của class; khung 0 là đứng yên."""
    key = ("hero", cls)
    if key not in _cache:
        frames = {}
        counts = _manifest().get(cls, {})
        for f in FACINGS:
            imgs, i = [], 0
            limit = counts.get(f, 99)
            while i < limit and image(f"hero/{cls}_{f}_{i}") is not None:
                imgs.append(image(f"hero/{cls}_{f}_{i}"))
                i += 1
            frames[f] = imgs
        if not all(frames.values()):  # thiếu ảnh: dùng hình lưới
            grid = SP.hero_frames(cls, cfg.SPRITE_PALETTES)
            frames = {f: [_from_grid(g) for g in grid[f][:2]] for f in FACINGS}
        _cache[key] = frames
    return _cache[key]


def hero_pose(cls, move):
    """[QImage...] các khung của động tác (attack, skill), quay phải. Rỗng nếu chưa có ảnh."""
    key = ("hero_pose", cls, move)
    if key not in _cache:
        n = _manifest().get(cls, {}).get(move, 0)
        imgs = [image(f"hero/{cls}_{move}_{i}") for i in range(n)]
        _cache[key] = imgs if imgs and all(i is not None for i in imgs) else []
    return _cache[key]


def hero_icon(cls):
    return hero_frames(cls)["down"][0]


def boss_poses(name):
    """{tư thế: QImage} nếu boss có ảnh nhiều tư thế, không thì {}."""
    key = ("poses", name)
    if key not in _cache:
        _cache[key] = {p: image(f"boss/{name}_{p}") for p in ("appear", "left", "right", "cast", "back", "attack", "charge", "ultimate")
                       if image(f"boss/{name}_{p}") is not None}
    return _cache[key]


def monster(name):
    key = ("mon", name)
    if key not in _cache:
        img = image(f"mon/{name}") or boss_poses(name).get("left")
        _cache[key] = img if img is not None else _from_grid(SP.monster_grid(name))
    return _cache[key]


def monster_pose(name, pose):
    """Hình tư thế riêng của quái (assets/mon/<tên>_<tư thế>.png): attack, charge, ultimate. None nếu không có."""
    return image(f"mon/{name}_{pose}") if pose else None


def deco(name):
    key = ("deco", name)
    if key not in _cache:
        img = image(f"deco/{name}")
        if img is None and name in SP.DECO_ART:
            img = QI.grid_to_image(SP.deco_grid(name))
        _cache[key] = img
    return _cache[key]


def flip(img):
    """Lật ngang (hình quay phải thành quay trái)."""
    try:
        return img.flipped(Qt.Orientation.Horizontal)
    except (AttributeError, TypeError):
        return img.mirrored(True, False)
