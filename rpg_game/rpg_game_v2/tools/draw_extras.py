"""Vẽ các hình không có trong bảng vẽ của bạn (hiện có: Thằn lằn độc) ra assets/: python tools/draw_extras.py

Cần Pillow. Mỗi hình là lưới ký tự, dấu chấm là trong suốt, mỗi chữ là một màu trong bảng màu đi kèm.
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LIZARD_ROWS = [
"..........O.O.O.O...................",
".........OpOpOpOpO.O.O..............",
"......OOOOOOOOOOOOOpOpO.............",
"....OOLLLLLGGGGGGGGOOOOOO...........",
"...OLLLLLLGGGGGPGGGGGGGGGOO.........",
"..OLLROLLGGGGGPPPGGGGGPGGGGO........",
"..OLLRRLGGGGGGGPGGGGGPPPGGGGOO......",
".OLLLLLGGGGGGGGGGGGGGGPGGGGGGGOO....",
"OYLLLLGGGGgGGGGGGGGGGGGGGGGGGGGGO...",
"OYYOOOGGGGgGGGGGPPGGGGGGGGgggggggO..",
"tOOYYYYGGGgGGGGPPPPGGGGGggOOOOOggGO.",
"t.OOYYYYYgGGGGGGPPGGGGGgO....OggGGO.",
"....OOYYYYYYYYYYYYYYYGGgO....OgGGO..",
".....OOgOOOOYYYYYYYYYYOggO..OgGGO...",
"....OggGO..OOOOOOOOOOOggGO.OgGO.....",
"...OgGGO..OggO......OGggO..OOO......",
"...OOOOO.OOOOO.....OOOOOO...........",
]
LIZARD_PAL = {"O": (26,22,30), "G": (86,150,62), "g": (52,102,44), "L": (132,196,92), "P": (168,72,200), "p": (120,50,150),
       "Y": (214,206,110), "R": (220,40,40), "t": (230,60,80)}

EXTRAS = {"mon/lizard": (LIZARD_ROWS, LIZARD_PAL)}


def draw(rows, pal):
    w = max(len(r) for r in rows)
    im = Image.new("RGBA", (w, len(rows)), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                im.putpixel((x, y), pal[ch] + (255,))
    return im.crop(im.getbbox())


if __name__ == "__main__":
    for name, (rows, pal) in EXTRAS.items():
        path = os.path.join(ROOT, "assets", name + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        draw(rows, pal).save(path)
        print("đã vẽ", path)
