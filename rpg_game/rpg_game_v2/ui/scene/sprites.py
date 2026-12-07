"""Hình pixel 8-bit, vẽ bằng lưới ký tự. Không phụ thuộc Qt: mỗi sprite là danh sách hàng, mỗi ô là mã màu "#rrggbb" hoặc None.

Cách vẽ thêm một con quái:
  1. Thêm một lưới 16x16 vào MONSTER_ART (dấu chấm là trong suốt, mỗi chữ cái là một màu trong bảng màu kèm theo).
  2. Đặt "sprite": "<tên>" cho quái đó trong game/config/areas.py.
Quái hình người (goblin, orc...) dùng chung khuôn với nhân vật, chỉ đổi bảng màu và đồ đội đầu, xem HUMANOIDS.

Hướng: "down" (quay mặt ra), "up" (quay lưng), "left", "right" (lật từ left).
"""

OUTLINE = "#1a1a24"
EYE = "#20202a"


def _shade(hex_color, k=0.72):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def parse(rows, palette):
    """Lưới ký tự -> lưới màu. Ký tự không có trong bảng màu (và '.') là trong suốt."""
    pal = {"O": OUTLINE, "E": EYE, **palette}
    return [[pal.get(ch) if ch != "." else None for ch in row] for row in rows]


def overlay(base, top):
    """Đè lưới `top` lên `base` (ô None của top giữ nguyên base)."""
    return [[t if t is not None else b for b, t in zip(rb, rt)] for rb, rt in zip(base, top)]


def mirror(grid):
    return [list(reversed(row)) for row in grid]


def size(grid):
    return (len(grid[0]) if grid else 0), len(grid)


# ======================================================================
# Nhân vật (khuôn 16x16, nhìn từ trên xuống kiểu 3/4)
# Khóa màu: H tóc/mũ, h bóng tóc, S da, s bóng da, B áo, b bóng áo, L quần, W vũ khí, w bóng vũ khí
# ======================================================================
_HEAD_DOWN = [
    "................",
    ".....OOOOOO.....",
    "....OHHHHHHO....",
    "...OHHHHHHHHO...",
    "...OHhHHHHhHO...",
    "...OHSSSSSSHO...",
    "...OSSESSESSO...",
    "....OSSssSSO....",
]
_HEAD_UP = [
    "................",
    ".....OOOOOO.....",
    "....OHHHHHHO....",
    "...OHHHHHHHHO...",
    "...OHhHHHHhHO...",
    "...OHHHHHHHHO...",
    "...OHhHHHHhHO...",
    "....OHHHHHHO....",
]
_BODY_FRONT = [
    "...OOBBBBBBOO...",
    "..OSBBBBBBBBSO..",
    "..OSBbBBBBbBSO..",
    "..OOObbbbbbOOO..",
    "....OBLLLLBO....",
]
_LEGS_FRONT = {
    0: ["....OLLOOLLO....", "....OLLOOLLO....", "....OOO..OOO...."],
    1: ["....OLLOOLLO....", "....OLLO.OOO....", "....OOO........."],
    2: ["....OLLOOLLO....", "....OOO.OLLO....", ".........OOO...."],
}
_HEAD_LEFT = [
    "................",
    ".....OOOOOO.....",
    "....OHHHHHHO....",
    "...OHHHHHHHHO...",
    "...OHHHHHHhHO...",
    "...OSSSSHHHHO...",
    "...OESSSSHHHO...",
    "....OSSSSSSO....",
]
_BODY_LEFT = [
    ".....OBBBBO.....",
    "....OBBBBBBO....",
    "....OSBBBBbO....",
    "....OObbbbOO....",
    ".....OLLLLO.....",
]
_LEGS_LEFT = {
    0: [".....OLLLLO.....", ".....OLOOLO.....", ".....OO..OO....."],
    1: ["....OLLOOLLO....", "...OLLO..OLLO...", "...OOO....OOO..."],
    2: [".....OLLLLO.....", "......OLLO......", "......OOOO......"],
}

# đồ cầm tay / tóc dài, vẽ đè lên thân. Mỗi class: lớp cho hướng down, up, left
_EXTRAS = {
    "knight": {
        "down": [
            "................", "................", "................", "................",
            "................", ".............OWO", ".............OWO", ".............OWO",
            "..OHHO.......OWO", ".OHBBHO......OWO", ".OHBBHO.....OwwO", ".OHBBHO......OwO",
            "..OHHO.......OO.", "................", "................", "................",
        ],
        "up": [
            "................", "................", "................", "................",
            "................", "OWO.............", "OWO.............", "OWO.............",
            "OWO..........OHO", "OWO..........OHO", "wwwO.........OHO", "OwO..........OHO",
            ".OO.............", "................", "................", "................",
        ],
        "left": [
            "................", "................", "................", "................",
            "................", "................", "................", "................",
            ".OHHO...........", "OHBBHO..........", "OHBBHO..........", "OHBBHO..........",
            ".OHHO...........", "................", "................", "................",
        ],
    },
    "priestess": {
        "down": [
            "................", "............OWO.", "...........OWWWO", "............OWO.",
            "............OwO.", "............OwO.", "...OH......HOwO.", "...OH......HOwO.",
            "...OH.......OwO.", "............OwO.", "............OwO.", "............OwO.",
            "............OwO.", "............OwO.", ".............O..", "................",
        ],
        "up": [
            "................", ".OWO............", "OWWWO...........", ".OWO............",
            ".OwO............", ".OwO............", ".OwOOHHHHHHO....", ".OwO.OHHHHO.....",
            ".OwO.OHHHHO.....", ".OwO............", ".OwO............", ".OwO............",
            ".OwO............", ".OwO............", "..O.............", "................",
        ],
        "left": [
            "................", "..OWO...........", ".OWWWO..........", "..OWO...........",
            "..OwO...........", "..OwO...........", "..OwO.....HHO...", "..OwO.....HHO...",
            "..OwO.....HO....", "..OwO...........", "..OwO...........", "..OwO...........",
            "..OwO...........", "..OwO...........", "...O............", "................",
        ],
    },
    "archer": {
        "down": [
            "................", "................", "................", "................",
            "................", "...........OO...", "............OWO.", ".............OWO",
            ".............OwW", ".............OwW", ".............OWO", "............OWO.",
            "...........OO...", "................", "................", "................",
        ],
        "up": [
            "................", "................", "................", "...........OO...",
            "..........OwO...", "..........OwO...", "...OO.....OwO...", "..OWO.....OwO...",
            ".OWO......OO....", "WwO.............", "WwO.............", ".OWO............",
            "..OWO...........", "...OO...........", "................", "................",
        ],
        "left": [
            "................", "................", "................", "................",
            "................", "...OO...........", "..OWO...........", ".OWO............",
            "OWwO............", "OWwO............", ".OWO............", "..OWO...........",
            "...OO...........", "................", "................", "................",
        ],
    },
}


def _hero_rows(facing, step):
    if facing == "up":
        return _HEAD_UP + _BODY_FRONT + _LEGS_FRONT[step]
    if facing == "down":
        return _HEAD_DOWN + _BODY_FRONT + _LEGS_FRONT[step]
    return _HEAD_LEFT + _BODY_LEFT + _LEGS_LEFT[step]


def humanoid(palette, facing="down", step=0, extras=None):
    """Vẽ một nhân vật hình người. palette dùng các khóa H h S B b L W w (và tùy chọn E, s)."""
    pal = dict(palette)
    pal.setdefault("s", _shade(pal["S"], 0.85))
    base_facing = "left" if facing == "right" else facing
    grid = parse(_hero_rows(base_facing, step), pal)
    if extras:
        layer = extras.get(base_facing)
        if layer:
            grid = overlay(grid, parse(layer, pal))
    return mirror(grid) if facing == "right" else grid


HERO_EXTRAS = {"mage": "priestess"}   # class mượn đồ cầm tay của class khác
HERO_HATS = {"mage": "hat"}            # class đội mũ (xem _with_hat)


def hero_frames(cls, palettes):
    """{hướng: [đứng, bước trái, đứng, bước phải]} cho class cls."""
    pal = palettes[cls]
    ex = _EXTRAS.get(HERO_EXTRAS.get(cls, cls))
    hat = HERO_HATS.get(cls)
    frames = {}
    for f in ("down", "up", "left", "right"):
        frames[f] = [_with_hat(humanoid(pal, f, st, ex), hat, pal) for st in (0, 1, 0, 2)]
    return frames


# ======================================================================
# Quái
# ======================================================================
MONSTER_ART = {
    "rat": ({"G": "#8a6a4a", "g": "#6a4e34", "P": "#e3a0a8", "N": "#3a2020", "T": "#c08890"}, [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "...OO...........",
        "..OPPO..OOOOO...",
        ".OPEGGOOGGGGGO..",
        "ONGGGGGGGGGGGGO.",
        "OOGGGGGGGgGGGGO.",
        "..OGGGGGGggGGO..",
        "...OgOOOOOOgOTO.",
        "...OO.....OO.OTO",
        ".............OTO",
        "..............O.",
    ]),
    "rabbit": ({"G": "#ece6dc", "g": "#bdb5a8", "P": "#e8a0a8", "E": "#c02828"}, [
        "................",
        "..OO.OO.........",
        ".OPGOOPGO.......",
        ".OPGOOPGO.......",
        ".OPGOOPGO.......",
        "..OGGGGGO.......",
        ".OGEGGGGGOOOO...",
        ".OGGGGGGGGGGGO..",
        "OPGGGGGGGGGGGGO.",
        ".OOGGGGGGGGGGGGO",
        "...OGGGGGgGGGGO.",
        "...OGGGGggGGGGO.",
        "....OGgGOOOGgGOO",
        "....OOOO...OOOO.",
        "................",
        "................",
    ]),
    "bat": ({"G": "#5a3a6e", "g": "#3a2448", "E": "#f0d040", "P": "#e8e0f0"}, [
        "................",
        "................",
        "................",
        "....OO....OO....",
        "...OGO....OGO...",
        "..OGGOOOOOOGGO..",
        ".OGGGOGGGGOGGGO.",
        "OGGgGOEGGEOGgGGO",
        "OGgggOGGGGOgggGO",
        "OGg.gOGPPGOg.gGO",
        "OG...OOGGOO...GO",
        "OO....OOOO....OO",
        "................",
        "................",
        "................",
        "................",
    ]),
    "spider": ({"G": "#7a7470", "g": "#55504c", "E": "#e04030", "L": "#3a3632"}, [
        "................",
        "................",
        "................",
        "................",
        "...O........O...",
        "..OLO.OOOO.OLO..",
        "...OLOGGGGOLO...",
        "..O.OGGgGGGO.O..",
        ".OLOOGgGGgGOOLO.",
        "..OLOGGGGGGOLO..",
        ".OLOOOGGGGOOOLO.",
        "OLO.OEGEEGEO.OLO",
        "O..OLOOGGOOLO..O",
        "...OL..OO..LO...",
        "...O........O...",
        "................",
    ]),
    "wisp": ({"G": "#7ae0d0", "g": "#3aa8a0", "W": "#e8fffa", "E": "#1a4a48"}, [
        "................",
        ".......O........",
        "......OGO.......",
        ".....OGGO..O....",
        "....OGGGGOOGO...",
        "...OGGWWGGGGO...",
        "...OGWWWWGGgO...",
        "..OGGWWWWWGgO...",
        "..OGWEWWEWGgO...",
        "..OGWWWWWWGgO...",
        "..OgGWWWWGGgO...",
        "...OgGGGGGgO....",
        "....OggggggO....",
        ".....OOggOO.....",
        ".......OO.......",
        "................",
    ]),
    "lizard": ({"G": "#5a8a3a", "g": "#3e6428", "P": "#b04ad0", "E": "#f0e040", "Y": "#c8d070"}, [
        "................",
        "................",
        "................",
        "................",
        "................",
        "..OOOO..........",
        ".OGEGGO.....O...",
        "OGGGGGGOOOOOPO..",
        "OYYGGGGPGPGGGO..",
        ".OOOGGGGGGGGGGO.",
        "...OYYYYYYYGGGGO",
        "...OGOOOOOOGOOGO",
        "...OO.....OO.OGO",
        "..............OO",
        "................",
        "................",
    ]),
    "ghost": ({"G": "#e8eef4", "g": "#aab4c4", "E": "#1a1a30", "M": "#4a4a70"}, [
        "................",
        ".....OOOOOO.....",
        "....OGGGGGGO....",
        "...OGGGGGGGGO...",
        "..OGGGEGGEGGGO..",
        "..OGGGEGGEGGGO..",
        "..OGGGGGGGGGGO..",
        ".OGGGGGMMGGGGGO.",
        ".OGGGGGGGGGGGgO.",
        ".OGGGGGGGGGGGgO.",
        ".OGGGGGGGGGGggO.",
        ".OgGGGGGGGGgggO.",
        ".OgGOgGGOgGOggO.",
        ".OOO.OOO.OOO.OO.",
        "................",
        "................",
    ]),
    "soul": ({"G": "#b890ff", "g": "#7a50d0", "W": "#f4ecff", "E": "#2a1060"}, [
        "................",
        "................",
        ".......OO.......",
        "......OGGO......",
        ".....OGWWGO.....",
        "....OGWWWWGO....",
        "...OGWEWWEWGO...",
        "...OGWWWWWWGO...",
        "...OGWWEEWWGO...",
        "....OGWWWWGO....",
        ".....OGGGGO..O..",
        "......OggO..OGO.",
        ".......OO....O..",
        "..O.............",
        ".OGO............",
        "..O.............",
    ]),
}

# quái hình người: bảng màu + đồ đội đầu/cầm tay
_CROWN = ["...O.O.OO.O.O...", "...OYOYOOYOYO...", "...OYYYYYYYYO...", "....OOOOOOOO...."]
_HORNS = ["..O..........O..", ".OWO........OWO.", ".OWWO......OWWO.", "..OWWOOOOOOWWO.."]
_HAT = ["......OO........", ".....OPPO.......", "....OPPPPO......", "...OPPPPPPO.....",
        "..OPPPPPPPPO....", ".OOOOOOOOOOOOO.."]
_TUSKS = {7: "....OWSssSWO...."}
_WRAPS = ["...OwwwwwwwwO...", "...OSwSSSSwSO...", "................", "................", "................",
          "..O.wB.BB.Bw.O..", "....BwBBBBwB....", "................", "....wL.LL.Lw...."]


def _head_patch(lines, top=0, width=16):
    """Biến vài dòng thành lớp phủ 16 hàng, đặt từ hàng `top`."""
    rows = ["." * width] * 16
    for i, ln in enumerate(lines):
        rows[top + i] = ln
    return rows


HUMANOIDS = {
    "goblin":      {"pal": {"H": "#3b2a1a", "h": "#2a1d10", "S": "#7fae4a", "B": "#7a5a3a", "b": "#5a4028", "L": "#5a4630",
                            "W": "#c8ccd0", "w": "#6a4a2a", "E": "#e03020"},
                    "extras": "knight", "hat": None},
    "goblin_king": {"pal": {"H": "#3b2a1a", "h": "#2a1d10", "S": "#7fae4a", "B": "#9a2a3a", "b": "#6a1a28", "L": "#5a4630",
                            "W": "#e8d070", "w": "#6a4a2a", "E": "#e03020", "Y": "#f0c838"},
                    "extras": "knight", "hat": ("crown", 0)},
    "orc":         {"pal": {"H": "#2a2a2a", "h": "#1a1a1a", "S": "#7c9a6a", "B": "#8a3a2a", "b": "#5e271c", "L": "#4a3a2a",
                            "W": "#b8bcc0", "w": "#5a3a1a", "E": "#f0d040"},
                    "extras": "knight", "hat": ("tusks", 0)},
    "orc_chief":   {"pal": {"H": "#4a4a50", "h": "#2a2a30", "S": "#6c8a5a", "B": "#5a2a1a", "b": "#3a1a10", "L": "#3a2a1a",
                            "W": "#e8e0d0", "w": "#5a3a1a", "E": "#f04020"},
                    "extras": "knight", "hat": ("horns", 0)},
    "zombie":      {"pal": {"H": "#4a4a3a", "h": "#2e2e24", "S": "#9aae8a", "B": "#4a5a6a", "b": "#2e3a46", "L": "#3a3a40",
                            "W": "#9aae8a", "w": "#7a8a6a", "E": "#c03030"},
                    "extras": None, "hat": None},
    "skeleton":    {"pal": {"H": "#e8e2d2", "h": "#b8b0a0", "S": "#e8e2d2", "B": "#d8d0bc", "b": "#5a564e", "L": "#c8c0ac",
                            "W": "#a8b0b8", "w": "#5a4a3a", "E": "#30d0f0"},
                    "extras": "knight", "hat": None},
    "mummy":       {"pal": {"H": "#d8c8a0", "h": "#a8946a", "S": "#cdbd94", "B": "#d8c8a0", "b": "#a8946a", "L": "#c8b890",
                            "W": "#d8c8a0", "w": "#8a7a58", "E": "#60f060"},
                    "extras": None, "hat": ("wraps", 0)},
    "zombie_orc":  {"pal": {"H": "#3a3a34", "h": "#22221e", "S": "#7a9070", "B": "#4a3434", "b": "#2e2020", "L": "#3a3030",
                            "W": "#c8c0b0", "w": "#4a3a2a", "E": "#ff3020"},
                    "extras": "knight", "hat": ("tusks", 0)},
    "witch":       {"pal": {"H": "#2a2440", "h": "#1a1630", "S": "#d8c8e0", "B": "#5a2a7a", "b": "#3a1a52", "L": "#5a2a7a",
                            "W": "#c060f0", "w": "#4a3020", "E": "#40d060", "P": "#3a1a52"},
                    "extras": "priestess", "hat": ("hat", 0)},
}


def _with_hat(grid, kind, palette):
    """Đội mũ/vương miện/sừng/nanh lên một nhân vật hình người 16x16. kind None thì giữ nguyên."""
    if not kind:
        return grid
    pal = {**palette, "s": _shade(palette["S"], 0.85)}
    if kind == "crown":
        return overlay(grid, parse(_head_patch(_CROWN, 0), pal))
    if kind == "horns":
        return overlay(grid, parse(_head_patch(_HORNS, 0), pal))
    if kind == "hat":  # mũ phù thủy cao hơn đầu: nới khung lên 4 hàng
        tall = [[None] * 16 for _ in range(4)] + grid
        return overlay(tall, parse(_head_patch(_HAT, 0, 16) + ["." * 16] * 4, pal))
    if kind == "tusks":
        rows = ["." * 16] * 16
        for r, ln in _TUSKS.items():
            rows[r] = ln
        return overlay(grid, parse(rows, pal))
    if kind == "wraps":  # băng quấn của xác ướp
        return overlay(grid, parse(_head_patch(_WRAPS, 2), pal))
    return grid


def monster_grid(name):
    """Lưới màu 16x16 của quái `name` (quay mặt sang trái hoặc ra phía người xem)."""
    if name in MONSTER_ART:
        pal, rows = MONSTER_ART[name]
        return parse(rows, pal)
    h = HUMANOIDS.get(name)
    if h is None:  # chưa vẽ: khối tròn đơn giản để game vẫn chạy
        return parse(["................"] * 4 + ["....OOOOOOOO...."] + ["...OGGGGGGGGO..."] * 2 + ["...OGEGGGGEGO..."]
                     + ["...OGGGGGGGGO..."] * 3 + ["....OOOOOOOO...."] + ["................"] * 4, {"G": "#a06060"})
    ex = _EXTRAS.get(h["extras"]) if h["extras"] else None
    grid = humanoid(h["pal"], "down", 0, ex)
    return _with_hat(grid, h["hat"][0] if h["hat"] else None, h["pal"])


def monster_frames(name):
    """Hai khung hình nhún nhẹ cho quái đứng chờ: khung 2 dịch xuống 1 px."""
    g = monster_grid(name)
    w = len(g[0])
    down = [[None] * w] + g[:-1]
    return [g, down]


# ======================================================================
# Bản đồ: ô 16x16. Đồ trang trí dùng ảnh trong assets/deco nếu có, không thì dùng lưới trong DECO_ART.
# ======================================================================
TILESETS = {
    "forest": {"ground": "#4f8a3c", "speck": ["#5f9c48", "#447a33"], "path": "#b08a56", "path_speck": ["#9a7646", "#c29a64"],
               "deco": ["flower", "flower2", "bush", "stone"], "border": "tree", "fog": (220, 230, 235, 30)},
    "cave":   {"ground": "#5a5450", "speck": ["#665f5a", "#4c4642"], "path": "#7a7068", "path_speck": ["#6a6058", "#8a8078"],
               "deco": ["stone", "crystal", "bones"], "border": "rock", "fog": (0, 0, 0, 50)},
    "swamp":  {"ground": "#4a5236", "speck": ["#56603e", "#3e452c"], "path": "#6a6040", "path_speck": ["#5a5034", "#7a704c"],
               "deco": ["puddle", "reed", "skull"], "border": "deadtree", "fog": (120, 200, 120, 35)},
    "manor":  {"ground": "#4a3426", "speck": ["#563e2e", "#3e2a1e"], "path": "#6e2430", "path_speck": ["#7e2e3a", "#5e1c28"],
               "deco": ["torch", "web", "bones"], "border": "pillar", "fog": (40, 20, 60, 60)},
}

DECO_ART = {
    "pillar": ({"G": "#7a7480", "g": "#56505c", "Y": "#9a94a0"}, [
        "................", "...OOOOOOOOOO...", "...OYYGGGGGgO...", "....OYGGGGgO....", "....OYGGGGgO....",
        "....OYGGGGgO....", "....OYGGGGgO....", "....OYGGGGgO....", "....OYGGGGgO....", "....OYGGGGgO....",
        "....OYGGGGgO....", "...OYYGGGGGgO...", "...OOOOOOOOOO...", "................", "................", "................"]),
    "candle": ({"Y": "#ffd860", "R": "#ff8a30", "W": "#f0ead8", "w": "#c8c0a8"}, [
        "................", "................", "................", "................", "................",
        "................", ".......Y........", "......YRY.......", ".......R........", "......OWO.......",
        "......OWO.......", "......OwO.......", ".....OOOOO......", "................", "................", "................"]),
    "web": ({"W": "#c8c8d0"}, [
        "W...W...W.......", ".W..W..W........", "..W.W.W.........", "WWWWWWWWW.......", "..W.W.W.........",
        ".W..W..W........", "W...W...W.......", "................", "................", "................",
        "................", "................", "................", "................", "................", "................"]),
    "campfire0": ({"Y": "#ffe070", "R": "#ff7a20", "D": "#d0401a", "T": "#6a4424", "t": "#4a2e18"}, [
        "................", "................", ".......Y........", "......YY........", "......YRY.......",
        ".....YRRY.Y.....", ".....YRDRYY.....", "....YRDDDRY.....", "....YRDDDRY.....", ".....RDDDR......",
        "..OTTTRDRTTTO...", ".OtTTTTTTTTtO...", "..OOttOOttOO....", "................", "................", "................"]),
    "campfire1": ({"Y": "#ffe070", "R": "#ff7a20", "D": "#d0401a", "T": "#6a4424", "t": "#4a2e18"}, [
        "................", "................", "........Y.......", "........YY......", ".......YRY......",
        "....Y.YRRY......", ".....YYRDRY.....", ".....YRDDDRY....", ".....YRDDDRY....", "......RDDDR.....",
        "..OTTTRDRTTTO...", ".OtTTTTTTTTtO...", "..OOttOOttOO....", "................", "................", "................"]),
    "tree": ({"G": "#2f6a2a", "g": "#245020", "Y": "#3f8a36", "T": "#6a4a2a"}, [
        "....OOOOOOOO....", "..OOYYGGGGGGOO..", ".OYYGGGGGGGGGgO.", "OYGGGGGGGGGGGGgO",
        "OGGGGGGGGGGGGggO", "OGGGGGGGGGGGgggO", "OgGGGGGGGGGGgggO", ".OgggGGGGGggggO.",
        "..OOggggggggOO..", "....OOOTTOOO....", "......OTTO......", "......OTTO......",
        ".....OTTTTO.....", "................", "................", "................"]),
    "rock": ({"G": "#4a4440", "g": "#34302c", "Y": "#6a625c"}, [
        "................", "....OOOOOO......", "...OYYGGGGOO....", "..OYGGGGGGGGO...",
        ".OYGGGGGGGGGgO..", ".OGGGGGGGGGggOO.", "OYGGGGGGGGgggGO.", "OGGGGGGGGgggggO.",
        "OGGGGGGGgggggggO", "OgGGGGGggggggggO", ".OggggggggggggO.", "..OOOOOOOOOOOO..",
        "................", "................", "................", "................"]),
    "deadtree": ({"T": "#4a3a2a", "t": "#2e241a"}, [
        "................", "..O.......O.....", ".OTO..O..OTO....", "..OTOOTOOTO.....",
        "...OTTTTTO..O...", "....OTTTOOOOTO..", ".....OTTTTTTO...", ".....OTTtO......",
        "......OTtO......", "......OTtO......", "......OTtO......", ".....OTTttO.....",
        "....OTOOOOTO....", "................", "................", "................"]),
    "flower": ({"R": "#e05a6a", "Y": "#f0d040", "G": "#3a7a2e"}, [
        "................", "................", "................", "................",
        "................", "................", "................", "....R...........",
        "...RYR......Y...", "....R......YRY..", "....G.......Y...", "....G.......G...",
        "................", "................", "................", "................"]),
    "bush": ({"G": "#3a7a30", "g": "#2a5a22", "Y": "#4f9a40"}, [
        "................", "................", "................", "................",
        "................", "................", ".....OOOOOO.....", "...OOYYGGGGOO...",
        "..OYGGGGGGGGgO..", "..OGGGGGGGGggO..", "..OgGGGGGGgggO..", "...OOggggggOO...",
        ".....OOOOOO.....", "................", "................", "................"]),
    "stone": ({"G": "#8a8680", "g": "#64605a"}, [
        "................", "................", "................", "................",
        "................", "................", "................", "................",
        "................", "......OOOO......", ".....OGGGgO.....", ".....OGggggO....",
        "......OOOOO.....", "................", "................", "................"]),
    "crystal": ({"C": "#7ac8f0", "c": "#3a88c0", "W": "#e8f8ff"}, [
        "................", "................", "................", "................",
        "................", "........O.......", ".......OWO......", "...O...OCcO.....",
        "..OWO..OCcO.....", "..OCcO.OCcO.....", "..OCcO.OCcO.....", "...OOOOOOOO.....",
        "................", "................", "................", "................"]),
    "bones": ({"W": "#e0d8c8", "w": "#a8a090"}, [
        "................", "................", "................", "................",
        "................", "................", "................", "................",
        "...OO......OO...", "..OWWOOOOOOWWO..", "...OwWWWWWWwO...", "..OWWOOOOOOWWO..",
        "...OO......OO...", "................", "................", "................"]),
    "puddle": ({"W": "#3a6a64", "w": "#2a4e4a", "Y": "#6aa098"}, [
        "................", "................", "................", "................",
        "................", "................", "................", "....OOOOOOO.....",
        "..OOwWWWWWWOO...", ".OwWWYYWWWWWwO..", ".OwWWWWWWYYWwO..", "..OOwwwwwwwOO...",
        "....OOOOOOO.....", "................", "................", "................"]),
    "reed": ({"G": "#6a7a3a", "T": "#7a5a30"}, [
        "................", "................", "................", "....T......T....",
        "....T...T..T....", "....G...T..G....", "....G...G..G....", "...GG...G..G....",
        "...G...GG..GG...", "...G...G....G...", "...G...G....G...", "................",
        "................", "................", "................", "................"]),
    "skull": ({"W": "#d8d0c0", "w": "#9a9284"}, [
        "................", "................", "................", "................",
        "................", "................", "................", "................",
        "......OOOO......", ".....OWWWWO.....", ".....OEWWEO.....", ".....OWwwWO.....",
        "......OWWO......", "................", "................", "................"]),
}


def deco_grid(name):
    pal, rows = DECO_ART[name]
    return parse(rows, pal)


# ---------- ô nền và đường đi ----------
# Mỗi khu có 4 loại ô: "ground" (nền hai bên), "edge_top" / "edge_bot" (mép trên/dưới của đường), "path" (giữa đường).
# Ô được sinh tất định từ toạ độ nên bản đồ luôn giống nhau, và các ô liền nhau nối liền mạch.
def _rnd(*key):
    import random
    return random.Random("|".join(str(k) for k in key))


def _wave(wx, seed, amp=2):
    """Độ lệch mép lởm chởm theo toạ độ thế giới, liền mạch giữa các ô."""
    import math
    return round(amp * (math.sin(wx * 0.9 + seed) * 0.6 + math.sin(wx * 0.37 + seed * 2.1) * 0.4))


def _fill(c):
    return [[c] * 16 for _ in range(16)]


def _speck(g, r, colors, n):
    for _ in range(n):
        g[r.randrange(16)][r.randrange(16)] = r.choice(colors)


def _forest(kind, tx, ty, seed):
    r = _rnd("forest", kind, tx, ty, seed)
    grass, g_dark, g_light = "#4f8a3c", "#3e7430", "#6aa850"
    dirt, d_dark, d_light, shade = "#b08a56", "#9a7646", "#c8a06a", "#8a6a40"
    if kind == "ground":
        g = _fill(grass)
        _speck(g, r, ["#5a9644", "#46803a"], 18)
        for _ in range(3):                                    # túm cỏ hình chữ v
            x, y = r.randrange(1, 15), r.randrange(2, 15)
            g[y][x] = g_light
            g[y - 1][x - 1] = g_light
            g[y - 1][x + 1] = g_dark
        if r.random() < 0.15:
            g[r.randrange(2, 14)][r.randrange(2, 14)] = r.choice(["#f0e080", "#f08aa0"])
        return g
    g = _fill(dirt)
    _speck(g, r, [d_dark, d_light], 16)
    for _ in range(2):                                        # sỏi
        x, y = r.randrange(1, 14), r.randrange(1, 15)
        g[y][x], g[y][x + 1] = "#8a8076", "#a89e92"
    if kind in ("edge_top", "edge_bot"):
        for x in range(16):
            depth = 5 + _wave(tx * 16 + x, seed + (0 if kind == "edge_top" else 7))
            for i in range(depth):
                y = i if kind == "edge_top" else 15 - i
                g[y][x] = grass if i < depth - 1 else g_dark
            y = depth if kind == "edge_top" else 15 - depth
            if 0 <= y < 16:
                g[y][x] = shade
            if r.random() < 0.25:                             # ngọn cỏ chìa ra mép đường
                y = depth if kind == "edge_top" else 15 - depth
                if 0 <= y < 16:
                    g[y][x] = g_light
    return g


def _cave(kind, tx, ty, seed):
    r = _rnd("cave", kind, tx, ty, seed)
    if kind == "ground":
        g = _fill("#4a4440")
        _speck(g, r, ["#544d48", "#403a36"], 22)
        if r.random() < 0.5:                                  # vết nứt
            x, y = r.randrange(2, 12), r.randrange(2, 14)
            for i in range(r.randrange(3, 6)):
                g[min(15, y + (i % 2))][min(15, x + i)] = "#2e2a26"
        return g
    mortar, stone, hi, lo = "#3a3430", "#7a7068", "#90877e", "#625a52"
    g = _fill(mortar)
    rows = [(0, 5), (5, 10), (10, 16)]
    for n, (y0, y1) in enumerate(rows):                      # đá cuội xếp so le như gạch
        off = (n * 4 + (tx * 16) % 8) % 8
        x = -off
        while x < 16:
            w = r.choice([6, 7, 8])
            base = r.choice([stone, "#726860", "#827870"])
            for yy in range(y0 + 1 if n else y0, y1 - 1 + (1 if n == 2 else 0)):
                for xx in range(max(0, x + 1), min(16, x + w - 1)):
                    g[yy][xx] = base
            for xx in range(max(0, x + 1), min(16, x + w - 1)):
                if y0 + 1 < 16:
                    g[y0 + 1 if n else y0][xx] = hi
                if 0 <= y1 - 2 < 16:
                    g[y1 - 2][xx] = lo
            x += w
    if kind in ("edge_top", "edge_bot"):
        for x in range(16):
            for i in range(3):
                y = i if kind == "edge_top" else 15 - i
                g[y][x] = "#4a4440" if i < 2 else "#2a2622"
    return g


def _swamp(kind, tx, ty, seed):
    r = _rnd("swamp", kind, tx, ty, seed)
    if kind == "ground":
        g = _fill("#4a5236")
        _speck(g, r, ["#56603e", "#3e452c"], 18)
        for _ in range(2):                                    # rêu
            x, y = r.randrange(1, 13), r.randrange(1, 13)
            for dx in range(3):
                g[y][x + dx] = "#5e6e3a"
            g[y + 1][x + 1] = "#5e6e3a"
        return g
    g = _fill("#7a5c3a")
    for x in range(16):                                       # ván gỗ dọc, mỗi tấm rộng 4 px
        plank = (tx * 16 + x) // 4
        col = "#8a6a44" if plank % 2 else "#7a5c3a"
        for y in range(16):
            g[y][x] = "#3a2a1a" if (tx * 16 + x) % 4 == 3 else col
    _speck(g, r, ["#6a4e30", "#9a7a52"], 10)
    for x in range(16):
        if (tx * 16 + x) % 4 == 1 and r.random() < 0.5:     # đinh
            g[3][x] = "#c8c0a0"
            g[12][x] = "#c8c0a0"
    if kind in ("edge_top", "edge_bot"):
        for x in range(16):
            for i in range(4):
                y = i if kind == "edge_top" else 15 - i
                g[y][x] = "#2f4a44" if i < 3 else "#2a1e12"
            y = 1 if kind == "edge_top" else 14
            if (tx * 16 + x + seed) % 7 < 2:                  # gợn nước
                g[y][x] = "#4a7a70"
    return g


def _manor(kind, tx, ty, seed):
    r = _rnd("manor", kind, tx, ty, seed)
    if kind == "ground":
        g = _fill("#4a3426")
        for y in range(16):                                   # sàn gỗ nằm ngang, đường nối so le
            plank = (ty * 16 + y) // 4
            col = "#55402e" if plank % 2 else "#4a3426"
            for x in range(16):
                g[y][x] = col
            if (ty * 16 + y) % 4 == 3:
                for x in range(16):
                    g[y][x] = "#2e2018"
        for y0 in range(0, 16, 4):
            x = ((ty * 16 + y0) // 4 * 7 + tx * 5) % 16
            for y in range(y0, min(16, y0 + 3)):
                g[y][x] = "#2e2018"
        _speck(g, r, ["#5e4836", "#3e2c20"], 8)
        return g
    g = _fill("#7a2a30")
    for y in range(16):                                       # hoa văn thảm
        for x in range(16):
            wx, wy = tx * 16 + x, ty * 16 + y
            if (wx + wy) % 8 == 0 or (wx - wy) % 8 == 0:
                g[y][x] = "#8e3a3e"
    _speck(g, r, ["#6a2228"], 6)
    if kind in ("edge_top", "edge_bot"):
        floor = _manor("ground", tx, ty, seed)
        for x in range(16):
            for i in range(6):
                y = i if kind == "edge_top" else 15 - i
                g[y][x] = floor[y][x] if i < 4 else ("#c8a040" if i == 4 else "#4a1418")
            y = 4 if kind == "edge_top" else 11
            if (tx * 16 + x) % 6 == 0:
                g[y][x] = "#f0d070"
    return g


_TILE_FUNCS = {"forest": _forest, "cave": _cave, "swamp": _swamp, "manor": _manor}


def tile_grid(tile_kind, kind, tx, ty, seed=1):
    """Lưới màu 16x16 của một ô bản đồ."""
    return _TILE_FUNCS.get(tile_kind, _forest)(kind, tx, ty, seed)


def path_rows(height):
    """Bốn hàng giữa bản đồ là đường đi: (mép trên, [hàng giữa], mép dưới)."""
    top = height // 2 - 2
    return top, [top + 1, top + 2], top + 3


def build_map(tile_kind, width, height, seed=1):
    """Trả về (lưới tên ô, danh sách đồ trang trí (x_ô, y_ô, tên))."""
    ts = TILESETS[tile_kind]
    r = _rnd(tile_kind, "map", seed)
    top, mids, bot = path_rows(height)
    names = {top: "edge_top", bot: "edge_bot", **{m: "path" for m in mids}}
    tiles, decos = [], []
    for y in range(height):
        row = []
        for x in range(width):
            row.append(names.get(y, "ground"))
            if y in names:
                continue
            if y in (0, height - 1) or (y in (1, height - 2) and r.random() < 0.4):
                if x % 2 == 0 or r.random() < 0.3:
                    decos.append((x, y, ts["border"]))
            elif r.random() < 0.10:
                decos.append((x, y, r.choice(ts["deco"])))
        tiles.append(row)
    return tiles, decos
