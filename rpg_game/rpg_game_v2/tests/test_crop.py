"""Kiểm thử khung cắt avatar: python tests/test_crop.py"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui.crop_model import CropModel  # noqa: E402

def inside(m):
    x, y, s = m.rect()
    assert s >= 1 and x >= 0 and y >= 0 and x + s <= m.iw and y + s <= m.ih, (m.iw, m.ih, x, y, s)

# ảnh ngang: khung ban đầu là vuông lớn nhất, giữa ảnh
m = CropModel(1000, 500)
assert m.rect() == (250, 0, 500) and m.adjustable
m.move(10_000, 10_000); assert m.rect() == (500, 0, 500)      # kéo quá thì bị chặn trong ảnh
m.move(-10_000, -10_000); assert m.rect() == (0, 0, 500)

# thu nhỏ khung, kéo tới sát mép, rồi mở rộng lại: vẫn nằm trong ảnh
m.set_side(100); m.center_at(990, 495); inside(m); assert m.rect() == (900, 400, 100)
m.zoom(1.5); inside(m); assert m.rect()[2] == 150
m.set_side(10_000); assert m.side == 500 and m.slider_value() == 100
m.set_side(1); assert m.side == 64 and m.slider_value() == 0

# slider ↔ cạnh khung
m.set_from_slider(50); assert abs(m.side - (64 + (500 - 64) / 2)) < 1e-9 and m.slider_value() == 50

# ảnh dọc và ảnh nhỏ hơn 64px
t = CropModel(300, 900); assert t.rect() == (0, 300, 300)
tiny = CropModel(30, 30); assert tiny.rect() == (0, 0, 30) and not tiny.adjustable
tiny.set_from_slider(0); assert tiny.rect() == (0, 0, 30)
assert CropModel(1, 1).rect() == (0, 0, 1)

# fuzz: mọi thao tác ngẫu nhiên đều giữ khung trong ảnh
rnd = random.Random(5)
for _ in range(300):
    m = CropModel(rnd.randint(1, 4000), rnd.randint(1, 4000))
    for _ in range(40):
        op = rnd.choice("mzcs")
        if op == "m": m.move(rnd.uniform(-900, 900), rnd.uniform(-900, 900))
        elif op == "z": m.zoom(rnd.uniform(0.5, 2))
        elif op == "c": m.center_at(rnd.uniform(-500, 5000), rnd.uniform(-500, 5000))
        else: m.set_from_slider(rnd.uniform(-20, 120))
        inside(m)
print("AVATAR OK")
