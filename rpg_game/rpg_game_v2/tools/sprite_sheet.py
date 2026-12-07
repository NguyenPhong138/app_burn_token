"""Xuất toàn bộ sprite đang dùng ra một ảnh PNG để xem nhanh: python tools/sprite_sheet.py [file.png]

Cần Pillow. Gồm ảnh trong assets/ (nhân vật theo hướng, quái, boss, đồ trang trí) và các ô bản đồ của 4 khu.
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

from ui.scene import sprites as SP  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _grid_img(g):
    im = Image.new("RGBA", (len(g[0]), len(g)), (0, 0, 0, 0))
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c:
                im.putpixel((x, y), tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) + (255,))
    return im


def main(path, scale=3):
    groups = []
    for folder in ("hero", "mon", "boss", "deco", "extra"):
        files = sorted(glob.glob(os.path.join(ROOT, "assets", folder, "*.png")))
        groups.append([Image.open(f).convert("RGBA") for f in files])
    tiles = []
    for kind in SP.TILESETS:
        for t in ("ground", "edge_top", "path", "edge_bot"):
            tiles.append(_grid_img(SP.tile_grid(kind, t, 0, 0)))
    groups.append(tiles)
    cols, pad = 12, 6
    cell = max(max(i.width, i.height) for g in groups for i in g) * scale + pad
    cell = min(cell, 80 * scale)
    rows = sum((len(g) + cols - 1) // cols for g in groups)
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (40, 70, 40, 255))
    r = 0
    for g in groups:
        for i, im in enumerate(g):
            big = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
            big.thumbnail((cell - pad, cell - pad))
            x, y = (i % cols) * cell, (r + i // cols) * cell
            sheet.alpha_composite(big, (x + (cell - big.width) // 2, y + cell - pad - big.height))
        r += (len(g) + cols - 1) // cols
    sheet.save(path)
    print("đã lưu", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sprite_sheet.png")
