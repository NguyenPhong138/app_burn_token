"""Cắt bảng vẽ (art/sheet.png) thành sprite pixel 32px trong assets/.

  python tools/import_sheet.py                 dùng art/sheet.png
  python tools/import_sheet.py duong/dan.png   dùng ảnh khác cùng bố cục

Cần Pillow (pip install pillow), chỉ dùng khi làm hình, game chạy không cần.

Ảnh gốc là tranh phong cách pixel (nhiều màu, không có lưới pixel đều), nên mỗi hình được:
  1. cắt theo khung trong bảng BOXES bên dưới (toạ độ trên ảnh gốc 1330x1182),
  2. xoá nền xanh, thu nhỏ theo một tỉ lệ chung (nhân vật cao khoảng 32 px),
  3. giảm còn ít màu, thêm viền tối 1 px, căn chân về cùng một đường.
Muốn vẽ lại: giữ bố cục, sửa ảnh, chạy lại lệnh này. Đổi bố cục thì sửa toạ độ trong BOXES.

Thứ tự 10 khung mỗi hàng nhân vật: 1-2 mặt trước (đứng, bước), 3-4 sau lưng, 5 (bỏ), 6-7 đi sang trái, 8-10 đi sang phải.
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = (21, 55, 25)            # màu nền xanh của bảng vẽ
BG_TOL = 40                  # sai khác tối đa (tổng 3 kênh) vẫn tính là nền
HERO_PX = 104                # chiều cao nhân vật trên ảnh gốc ứng với 32 px
COLORS = 20                  # số màu tối đa mỗi hình
OUTLINE = (26, 22, 30, 255)

HEROES = {
    "knight": [(19, 13, 109, 114), (146, 13, 232, 114), (269, 14, 356, 114), (392, 13, 479, 114), (519, 13, 604, 114), (643, 13, 718, 114), (768, 13, 849, 114), (903, 13, 979, 114), (1029, 13, 1100, 114), (1143, 13, 1226, 114)],
    "priestess": [(22, 128, 114, 234), (147, 129, 239, 234), (270, 134, 352, 234), (398, 134, 479, 234), (524, 134, 604, 234), (648, 134, 724, 234), (769, 133, 850, 234), (895, 129, 981, 234), (1021, 129, 1106, 234), (1145, 123, 1234, 234)],
    "archer": [(23, 252, 106, 359), (151, 252, 239, 359), (277, 252, 363, 359), (398, 252, 484, 359), (525, 252, 607, 359), (651, 252, 720, 359), (770, 252, 847, 359), (898, 252, 977, 359), (1026, 252, 1105, 359), (1148, 252, 1230, 359)],
    "mage": [(13, 370, 110, 504), (142, 370, 240, 504), (271, 370, 364, 504), (397, 370, 488, 504), (522, 370, 612, 503), (643, 370, 731, 504), (764, 370, 855, 504), (891, 370, 982, 504), (1017, 370, 1110, 504), (1143, 370, 1235, 504)],
}
# khung số mấy (tính từ 0) ứng với hướng nào
HERO_FRAMES = {"down": [0, 1], "up": [2, 3], "left": [5, 6], "right": [7, 8, 9]}

# quái, boss, đồ trang trí: tên file -> (khung, tỉ lệ so với nhân vật)
BOXES = {
    "mon/rat": ((18, 542, 113, 606), 1), "mon/rabbit": ((154, 527, 240, 606), 1), "mon/bat": ((279, 536, 387, 602), 1),
    "mon/spider": ((433, 538, 547, 606), 1), "mon/wisp": ((629, 524, 697, 619), 1), "mon/slime": ((774, 554, 867, 614), 1),
    "mon/ghost": ((939, 532, 1040, 618), 1), "mon/soul": ((1120, 533, 1206, 614), 1),
    "mon/goblin": ((20, 648, 113, 742), 1), "mon/goblin_king": ((158, 648, 252, 742), 1), "mon/orc": ((310, 648, 401, 742), 1),
    "mon/orc_chief": ((464, 648, 557, 747), 1), "mon/zombie": ((625, 649, 704, 742), 1), "mon/skeleton": ((784, 653, 869, 742), 1),
    "mon/mummy": ((949, 653, 1029, 742), 1), "mon/zombie_orc": ((1124, 647, 1221, 747), 1),
    # Phù thủy Morgra: 1 xuất hiện, 2 quay phải, 3 quay phải vận chiêu, 4 sau lưng, 5 quay trái
    "boss/witch_appear": ((18, 855, 247, 1027), 1.15), "boss/witch_right": ((263, 873, 391, 1017), 1.15),
    "boss/witch_cast": ((407, 873, 530, 1015), 1.15), "boss/witch_back": ((541, 869, 661, 1027), 1.15),
    "boss/witch_left": ((671, 886, 785, 1023), 1.15),
    # hàng bộ xương: chưa dùng, giữ lại cho hoạt cảnh sau này
    "extra/skeleton_1": ((809, 904, 888, 1000), 1), "extra/skeleton_2": ((916, 906, 992, 1000), 1),
    "extra/skeleton_3": ((1017, 908, 1091, 1000), 1), "extra/skeleton_4": ((1114, 904, 1209, 1000), 1),
    "extra/skeleton_5": ((1223, 904, 1301, 1000), 1),
    "deco/deadtree": ((30, 752, 112, 845), 1), "deco/flower": ((151, 779, 200, 836), 1), "deco/flower2": ((215, 780, 253, 836), 1),
    "deco/bush": ((311, 775, 410, 841), 1), "deco/stone": ((477, 783, 548, 838), 0.8), "deco/crystal": ((631, 773, 705, 841), 1),
    "deco/bones": ((782, 792, 862, 827), 0.8), "deco/puddle": ((934, 774, 1052, 845), 1), "deco/reed": ((1111, 779, 1216, 841), 1),
    "deco/pillar": ((76, 1037, 134, 1150), 1), "deco/torch": ((273, 1041, 313, 1147), 0.8),
    "deco/campfire0": ((402, 1045, 496, 1147), 1), "deco/campfire1": ((549, 1040, 652, 1153), 1),
    "deco/tree": ((740, 1026, 865, 1153), 1.3), "deco/rock": ((923, 1046, 1052, 1141), 1.1),
    "extra/chest": ((1138, 1051, 1230, 1136), 1),
}


def _is_bg(c):
    return abs(c[0] - BG[0]) + abs(c[1] - BG[1]) + abs(c[2] - BG[2]) < BG_TOL


def _cut(sheet, box):
    x0, y0, x1, y1 = box
    crop = sheet.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGBA")
    p = crop.load()
    for y in range(crop.height):
        for x in range(crop.width):
            if _is_bg(p[x, y][:3]):
                p[x, y] = (0, 0, 0, 0)
    return crop


def to_pixel(img, scale):
    """Thu nhỏ, giảm màu, thêm viền. Trả về ảnh RGBA đã cắt sát."""
    w, h = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    small = img.resize((w, h), Image.Resampling.BOX)
    alpha = small.getchannel("A").point(lambda v: 255 if v >= 110 else 0)
    rgb = small.convert("RGB").quantize(colors=COLORS, method=Image.Quantize.MEDIANCUT,
                                        dither=Image.Dither.NONE).convert("RGB")
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(Image.merge("RGBA", (*rgb.split(), alpha)), (1, 1))
    p = out.load()
    edge = [(x, y) for y in range(out.height) for x in range(out.width)
            if p[x, y][3] == 0 and any(0 <= x + dx < out.width and 0 <= y + dy < out.height and p[x + dx, y + dy][3] == 255
                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        p[x, y] = OUTLINE
    return out.crop(out.getbbox())


def _canvas(images):
    """Đặt các khung vào cùng một cỡ, căn giữa theo chiều ngang, chân thẳng hàng."""
    w = max(i.width for i in images)
    h = max(i.height for i in images)
    w += w % 2
    out = []
    for i in images:
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        c.alpha_composite(i, ((w - i.width) // 2, h - i.height))
        out.append(c)
    return out


def main(src):
    sheet = Image.open(src).convert("RGB")
    k = 32 / HERO_PX
    os.makedirs(os.path.join(ROOT, "assets", "hero"), exist_ok=True)
    n = 0
    for cls, boxes in HEROES.items():
        frames = [to_pixel(_cut(sheet, b), k) for b in boxes]
        frames = _canvas(frames)
        for facing, idx in HERO_FRAMES.items():
            for j, i in enumerate(idx):
                frames[i].save(os.path.join(ROOT, "assets", "hero", f"{cls}_{facing}_{j}.png"))
                n += 1
    for name, (box, mul) in BOXES.items():
        path = os.path.join(ROOT, "assets", name + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        to_pixel(_cut(sheet, box), k * mul).save(path)
        n += 1
    print(f"Đã ghi {n} hình vào {os.path.join(ROOT, 'assets')}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "art", "sheet.png"))
