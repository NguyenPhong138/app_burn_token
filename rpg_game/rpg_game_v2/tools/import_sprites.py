"""Cắt bộ ảnh trong thư mục Sprite thành sprite pixel trong assets/.

  python tools/import_sprites.py                       đọc ../Sprite (cạnh thư mục game)
  python tools/import_sprites.py D:/duong/dan/Sprite   đọc thư mục khác

Cần Pillow, numpy, scipy (pip install pillow numpy scipy), chỉ dùng khi làm hình.

Ảnh nhân vật (<tên>_sprite.png): 8 khung một hàng, theo thứ tự
  1-2 mặt trước (đứng, bước), 3-4 sau lưng, 5-6 đi sang trái, 7-8 đi sang phải.
Ảnh quái (Monster.png): bảng có nhãn chữ. Toạ độ các ô ghi trong MONSTER_GRID bên dưới.
  Quái nhỏ: hàng Idle, Attack. Quái hình người: hàng Idle, Charge, Attack, Ultimate.
Mọi quái được lật (nếu cần) để quay mặt sang trái, về phía đội.
Ảnh bổ sung (Bổ sung.png): đánh thường và kỹ năng của 4 nhân vật (3 khung mỗi loại), Thằn lằn độc, Bộ xương
(đứng, tấn công), Phù thủy (đứng, tấn công, vận sức, tuyệt chiêu). Toạ độ ghi trong EXTRA_* bên dưới.
Các khung của một động tác được căn theo tâm thân người và chân, nên hiệu ứng (mũi tên, nhát chém, hào quang)
lấn ra ngoài mà nhân vật không bị xê dịch.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from import_sheet import to_pixel  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SRC = os.path.join(os.path.dirname(ROOT), "Sprite")

# file ảnh nhân vật -> (khóa, chiều cao muốn có của khung đầu tiên, tính bằng pixel game)
HEROES = {
    "Kiếm sĩ_sprite.png": ("knight", 34),
    "Tư tế_sprite.png": ("priestess", 34),
    "Cung thủ_sprite.png": ("archer", 34),
    "Pháp sư_Sprite.png": ("mage", 44),
    "Phù thủy_Sprite.png": ("witch", 54),     # boss Phù thủy Morgra
}
HERO_ORDER = {"down": [0, 1], "up": [2, 3], "left": [4, 5], "right": [6, 7]}

MONSTER_FILE = "Monster.png"
MONSTER_BG_TOL = 55
MONSTER_SCALE = 32 / 97          # quái hình người cao ~97 px trên ảnh -> 32 px
SMALL = ["rat", "rabbit", "bat", "spider", "wisp", "slime", "ghost", "soul"]
SMALL_X = [100, 258, 428, 604, 777, 953, 1136, 1319, 1536]           # ranh giới cột
SMALL_ROWS = {"": (124, 220), "_attack": (230, 331)}
BIG = ["goblin", "goblin_king", "orc", "orc_chief", "zombie", "mummy", "dark_knight"]
BIG_X = [100, 272, 473, 682, 892, 1100, 1310, 1536]
BIG_ROWS = {"": (471, 574), "_charge": (577, 697), "_attack": (703, 820), "_ultimate": (821, 981)}
# quái nào trên ảnh đang quay sang phải thì lật lại
FLIP = {"spider", "wisp", "slime", "ghost", "soul", *BIG}


def _bg(img):
    w, h = img.size
    px = img.load()
    pts = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
    return tuple(sorted(p[i] for p in pts)[1] for i in range(3))


def _clear_bg(crop, bg, tol):
    crop = crop.convert("RGBA")
    p = crop.load()
    for y in range(crop.height):
        for x in range(crop.width):
            c = p[x, y]
            if abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2]) < tol:
                p[x, y] = (0, 0, 0, 0)
    bbox = crop.getbbox()
    return crop.crop(bbox) if bbox else crop


def _frames(img, bg, tol=45, gap=12):
    """Tách các khung xếp một hàng theo khoảng trống giữa các cột."""
    w, h = img.size
    px = img.load()
    fg_col = []
    for x in range(w):
        n = 0
        for y in range(0, h, 2):
            c = px[x, y]
            if abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2]) >= tol:
                n += 1
                if n > 1:
                    break
        fg_col.append(n > 1)
    groups, start, last = [], None, -99
    for x, on in enumerate(fg_col):
        if on:
            if start is None or x - last > gap:
                if start is not None:
                    groups.append((start, last))
                start = x
            last = x
    if start is not None:
        groups.append((start, last))
    groups = [g for g in groups if g[1] - g[0] > 15]
    return [_clear_bg(img.crop((a, 0, b + 1, h)), bg, tol) for a, b in groups]


def _canvas(images):
    w = max(i.width for i in images)
    h = max(i.height for i in images)
    w += w % 2
    out = []
    for i in images:
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        c.alpha_composite(i, ((w - i.width) // 2, h - i.height))
        out.append(c)
    return out


def import_heroes(src, manifest):
    for fname, (key, target) in HEROES.items():
        path = os.path.join(src, fname)
        if not os.path.exists(path):
            print("thiếu", fname)
            continue
        img = Image.open(path).convert("RGB")
        raw = _frames(img, _bg(img))
        if len(raw) != 8:
            print(f"{fname}: tách được {len(raw)} khung, cần 8. Kiểm tra khoảng trống giữa các khung.")
            continue
        scale = target / raw[0].height
        frames = _canvas([to_pixel(f, scale) for f in raw])
        if key == "witch":  # boss: dùng làm tư thế. Trên ảnh, khung 5-6 của Phù thủy cũng quay phải nên lật khung 5 làm tư thế quay trái
            poses = {"appear": frames[0], "back": frames[2], "right": frames[6],
                     "left": frames[4].transpose(Image.Transpose.FLIP_LEFT_RIGHT)}
            for pose, im in poses.items():
                im.save(os.path.join(ROOT, "assets", "boss", f"witch_{pose}.png"))
            print("witch: 4 tư thế")
            continue
        manifest[key] = {}
        for facing, idx in HERO_ORDER.items():
            for j, i in enumerate(idx):
                frames[i].save(os.path.join(ROOT, "assets", "hero", f"{key}_{facing}_{j}.png"))
            manifest[key][facing] = len(idx)
        print(f"{key}: 8 khung")


def import_monsters(src):
    path = os.path.join(src, MONSTER_FILE)
    if not os.path.exists(path):
        print("thiếu", MONSTER_FILE)
        return
    img = Image.open(path).convert("RGB")
    bg = _bg(img)
    for names, xs, rows in ((SMALL, SMALL_X, SMALL_ROWS), (BIG, BIG_X, BIG_ROWS)):
        for c, name in enumerate(names):
            for suffix, (y0, y1) in rows.items():
                crop = _clear_bg(img.crop((xs[c], y0, xs[c + 1], y1)), bg, MONSTER_BG_TOL)
                px = to_pixel(crop, MONSTER_SCALE)
                if name in FLIP:
                    px = px.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                px.save(os.path.join(ROOT, "assets", "mon", f"{name}{suffix}.png"))
        print(f"quái: {len(names)} con")


# ---------- ảnh bổ sung ----------
EXTRA_FILE = "Bổ sung.png"
EXTRA_BG = (3, 55, 22)
EXTRA_TOL = 40
# ô chữ (nhãn) nằm chồng lên vùng hình: xoá trước khi cắt
EXTRA_LABELS = [(1001, 540, 1129, 581), (88, 758, 207, 795), (491, 758, 612, 795), (864, 718, 982, 754),
                (1204, 756, 1326, 794)]
# mỗi động tác: (dải y0, y1), danh sách khung (x0, x1, cách tìm tâm thân)
#   "c" tâm khung cắt;  "l" thân nằm sát trái, hiệu ứng lấn sang phải (tâm = mép trái + nửa bề rộng khung đầu)
EXTRA_HERO = {
    "attack": {"band": (99, 236), "frames": {
        "archer": [(13, 94, "c"), (94, 175, "c"), (175, 386, "l")],
        "knight": [(406, 503, "c"), (507, 597, "c"), (597, 758, "l")],
        "priestess": [(793, 871, "c"), (871, 968, "c"), (968, 1156, "l")],
        "mage": [(1182, 1270, "c"), (1270, 1360, "c"), (1360, 1530, "l")]}},
    "skill": {"band": (332, 490), "frames": {
        "archer": [(16, 106, "c"), (106, 231, "c"), (231, 386, "c")],
        "knight": [(409, 500, "c"), (500, 613, "c"), (613, 750, "c")],
        "priestess": [(775, 853, "c"), (853, 999, "c"), (999, 1160, "c")],
        "mage": [(1175, 1279, "l"), (1282, 1388, "l"), (1388, 1534, "l")]}},
}
EXTRA_MON = {   # tên: [(tư thế, x0, y0, x1, y1, cách tìm tâm)], khung đầu là dáng đứng
    "lizard": [("", 220, 579, 372, 659, "c"), ("_attack", 420, 579, 712, 659, "l")],
    "skeleton": [("", 883, 549, 1003, 659, "c"), ("_attack", 1097, 537, 1318, 659, "l")],
}
EXTRA_WITCH = [("left", 29, 750, 292, 1000, "c"), ("attack", 312, 750, 726, 1000, "l"),
               ("charge", 734, 700, 1102, 1013, "c"), ("ultimate", 1128, 700, 1536, 1013, "c")]


def _cut(arr, box):
    """Cắt vùng, xoá nền: nền nối với mép khung (sai khác < EXTRA_TOL) và túi nền nhỏ bên trong (rất sát màu nền)."""
    x0, y0, x1, y1 = box
    a = arr[y0:y1, x0:x1].astype(int)
    diff = np.abs(a - np.array(EXTRA_BG)).sum(2)
    bgish = diff < EXTRA_TOL
    lab, _ = ndimage.label(bgish)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    edge.discard(0)
    clear = np.isin(lab, list(edge)) | (diff < 14)
    rgba = np.dstack([a.astype(np.uint8), np.where(clear, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def _pixel_keep(img, scale):
    """Như to_pixel nhưng giữ nguyên khung (không cắt sát), để căn các khung theo cùng một mốc. Lệch 1 px do viền."""
    w, h = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    small = img.resize((w, h), Image.Resampling.BOX)
    alpha = small.getchannel("A").point(lambda v: 255 if v >= 110 else 0)
    rgb = small.convert("RGB").quantize(colors=24, method=Image.Quantize.MEDIANCUT,
                                        dither=Image.Dither.NONE).convert("RGB")
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(Image.merge("RGBA", (*rgb.split(), alpha)), (1, 1))
    p = out.load()
    edge = [(x, y) for y in range(out.height) for x in range(out.width)
            if p[x, y][3] == 0 and any(0 <= x + dx < out.width and 0 <= y + dy < out.height and p[x + dx, y + dy][3] == 255
                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        p[x, y] = (26, 22, 30, 255)
    return out


def _group(arr, boxes, scale, flip=False):
    """Cắt một nhóm khung, thu nhỏ, đặt vào cùng cỡ: tâm thân ở giữa ảnh, chân ở đáy ảnh."""
    raw = [_cut(arr, b[:4]) for b in boxes]
    w1 = raw[0].getbbox()
    w1 = (w1[2] - w1[0]) if w1 else raw[0].width
    items = []
    for img, b in zip(raw, boxes):
        bb = img.getbbox() or (0, 0, img.width, img.height)
        cx = (bb[0] + bb[2]) / 2 if b[4] == "c" else bb[0] + w1 / 2
        a = np.array(img)[:, :, 3] > 0
        c0, c1 = int(max(0, cx - w1 / 4)), int(min(img.width, cx + w1 / 4))
        rows = np.where(a[:, c0:c1].any(1))[0]
        foot = (rows[-1] + 1) if len(rows) else bb[3]
        px = _pixel_keep(img, scale)
        cxs, fys = cx * scale + 1, foot * scale + 1
        if flip:
            px = px.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            cxs = px.width - cxs
        items.append((px, cxs, fys))
    half = int(max(max(c, px.width - c) for px, c, _ in items) + 1)
    up = int(max(f for _, _, f in items) + 0.5)
    out = []
    for px, c, f in items:
        cv = Image.new("RGBA", (half * 2, up), (0, 0, 0, 0))
        cv.alpha_composite(px.crop((0, 0, px.width, min(px.height, int(f + 0.5)))), (int(round(half - c)), int(round(up - f))))
        out.append(cv.crop((0, (cv.getbbox() or (0, 0, 0, 0))[1], cv.width, cv.height)))
    return out


def import_extras(src, manifest):
    path = os.path.join(src, EXTRA_FILE)
    if not os.path.exists(path):
        print("thiếu", EXTRA_FILE)
        return
    arr = np.array(Image.open(path).convert("RGB"))
    for x0, y0, x1, y1 in EXTRA_LABELS:
        arr[y0:y1, x0:x1] = EXTRA_BG
    hero_dir = os.path.join(ROOT, "assets", "hero")
    for move, spec in EXTRA_HERO.items():
        y0, y1 = spec["band"]
        for cls, frames in spec["frames"].items():
            boxes = [(a, y0, b, y1, mode) for a, b, mode in frames]
            first = _cut(arr, boxes[0][:4])
            bb = first.getbbox()
            ref = os.path.join(hero_dir, f"{cls}_right_0.png")
            target = Image.open(ref).height - 2 if os.path.exists(ref) else 34
            scale = target / (bb[3] - bb[1])
            for i, im in enumerate(_group(arr, boxes, scale)):
                im.save(os.path.join(hero_dir, f"{cls}_{move}_{i}.png"))
            manifest.setdefault(cls, {})[move] = len(frames)
        print(f"nhân vật: {move} x3")
    k = os.path.join(hero_dir, "knight_right_0.png")
    mon_scale = (Image.open(k).height - 2) / 108 if os.path.exists(k) else 0.31   # cùng tỉ lệ với nhân vật trên ảnh này
    for name, frames in EXTRA_MON.items():
        imgs = _group(arr, [f[1:] for f in frames], mon_scale, flip=True)
        for (suffix, *_), im in zip(frames, imgs):
            im.save(os.path.join(ROOT, "assets", "mon", f"{name}{suffix}.png"))
    print("quái: lizard, skeleton")
    old = os.path.join(ROOT, "assets", "boss", "witch_appear.png")
    witch_h = Image.open(old).height if os.path.exists(old) else 57
    imgs = _group(arr, [f[1:] for f in EXTRA_WITCH], witch_h / 190, flip=True)
    for (pose, *_), im in zip(EXTRA_WITCH, imgs):
        im.save(os.path.join(ROOT, "assets", "boss", f"witch_{pose}.png"))
    print("witch: đứng, tấn công, vận sức, tuyệt chiêu")


def main(src):
    for d in ("hero", "mon", "boss"):
        os.makedirs(os.path.join(ROOT, "assets", d), exist_ok=True)
    manifest_path = os.path.join(ROOT, "assets", "hero", "frames.json")
    try:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}
    import_heroes(src, manifest)
    import_monsters(src)
    import_extras(src, manifest)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC)
