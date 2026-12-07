"""Khu vực, quái và độ khó. Chỉ số dưới đây là độ khó Tân thủ.

Mỗi quái:
  hp, atk, def, res (kháng phép, %), dex, exp, gold
  dtype:  "phys" hoặc "arts"
  traits: "poison" đòn trúng gây độc, "regen" hồi máu mỗi lượt, "enrage" ATK tăng khi máu thấp,
          "phys_immune" miễn nhiễm hoàn toàn sát thương vật lý, "fleeting" tự tan biến sau FLEETING_TURNS lượt
  weight: tỉ lệ xuất hiện tương đối (mặc định 1)
  sprite: tên hình pixel trong ui/scene/sprites.py
Boss luôn có đòn diện rộng (xem BOSS_AOE_* trong balance.py).
tile: kiểu bản đồ ("forest", "cave", "swamp", "manor")
"""

# hp: nhân máu quái, stat: nhân ATK/DEF/DEX/Luck, res: cộng thêm RES, reward: nhân vàng, exp: nhân EXP
DIFFICULTIES = [
    {"name": "Tân thủ",     "hp": 1.0, "stat": 1.0,  "res": 0,  "reward": 1.0, "exp": 1.0},
    {"name": "Bình thường", "hp": 1.5, "stat": 1.25, "res": 5,  "reward": 1.6, "exp": 1.6},
    {"name": "Cựu binh",    "hp": 2.0, "stat": 1.5,  "res": 10, "reward": 2.5, "exp": 3.75},   # EXP x1.5 thêm ở độ khó 3
]

AREAS = [
    {
        "name": "Rừng Sương Mù", "tile": "forest",
        "monsters": [
            {"name": "Chuột rừng",  "hp": 28, "atk": 6,  "def": 1, "res": 0, "dex": 4,  "exp": 7,  "gold": 5,  "dtype": "phys", "sprite": "rat"},
            {"name": "Thỏ hung dữ", "hp": 24, "atk": 7,  "def": 1, "res": 5, "dex": 10, "exp": 8,  "gold": 5,  "dtype": "phys", "sprite": "rabbit"},
            {"name": "Goblin",      "hp": 42, "atk": 10, "def": 3, "res": 5, "dex": 5,  "exp": 13, "gold": 9,  "dtype": "phys", "sprite": "goblin"},
            {"name": "Slime xanh",  "hp": 34, "atk": 7,  "def": 0, "res": 20, "dex": 3, "exp": 11, "gold": 7,  "dtype": "phys",
             "traits": ["regen"], "sprite": "slime"},
        ],
        "boss": {"name": "Goblin King", "hp": 160, "atk": 16, "def": 6, "res": 10, "dex": 6, "exp": 60, "gold": 60,
                 "dtype": "phys", "traits": ["enrage"], "sprite": "goblin_king"},
    },
    {
        "name": "Hang Đá Orc", "tile": "cave",
        "monsters": [
            {"name": "Dơi hang", "hp": 50, "atk": 16, "def": 5,  "res": 10, "dex": 14, "exp": 20, "gold": 16, "dtype": "phys",
             "traits": ["daze"], "sprite": "bat"},
            {"name": "Orc lính", "hp": 90, "atk": 20, "def": 9,  "res": 5,  "dex": 5,  "exp": 28, "gold": 22, "dtype": "phys", "sprite": "orc"},
            {"name": "Nhện đá",  "hp": 70, "atk": 22, "def": 12, "res": 10, "dex": 9,  "exp": 30, "gold": 24, "dtype": "phys",
             "traits": ["poison"], "sprite": "spider"},
        ],
        "boss": {"name": "Orc Chúa Gorak", "hp": 360, "atk": 30, "def": 13, "res": 10, "dex": 7, "exp": 150, "gold": 140,
                 "dtype": "phys", "traits": ["enrage"], "sprite": "orc_chief"},
    },
    {
        "name": "Đầm Lầy Tử Khí", "tile": "swamp",
        "monsters": [
            {"name": "Ma trơi",      "hp": 100, "atk": 26, "def": 4,  "res": 50, "dex": 16, "exp": 46, "gold": 38, "dtype": "arts",
             "traits": ["haunt"], "sprite": "wisp"},
            {"name": "Thằn lằn độc", "hp": 160, "atk": 32, "def": 14, "res": 15, "dex": 8,  "exp": 58, "gold": 46, "dtype": "phys",
             "traits": ["poison"], "sprite": "lizard"},
            {"name": "Xác sống",     "hp": 190, "atk": 36, "def": 18, "res": 5,  "dex": 5,  "exp": 66, "gold": 52, "dtype": "phys",
             "traits": ["regen"], "sprite": "zombie"},
        ],
        "boss": {"name": "Phù thủy Morgra", "hp": 800, "atk": 50, "def": 12, "res": 40, "dex": 12, "exp": 330, "gold": 300,
                 "dtype": "arts", "traits": ["enrage", "haunt"], "sprite": "witch"},
    },
    {
        "name": "Dinh Thự Ma Ám", "tile": "manor",
        "monsters": [
            {"name": "Bộ xương",  "hp": 240, "atk": 46, "def": 26, "res": 10, "dex": 10, "exp": 90,  "gold": 70, "dtype": "phys",
             "weight": 6, "sprite": "skeleton"},
            {"name": "Xác ướp",   "hp": 300, "atk": 50, "def": 20, "res": 20, "dex": 6,  "exp": 100, "gold": 80, "dtype": "phys",
             "traits": ["poison"], "weight": 6, "sprite": "mummy"},
            {"name": "Bóng ma",   "hp": 180, "atk": 44, "def": 6,  "res": 45, "dex": 18, "exp": 95,  "gold": 75, "dtype": "arts",
             "traits": ["fear"], "weight": 6, "sprite": "ghost"},
            {"name": "Linh hồn",  "hp": 140, "atk": 22, "def": 0,  "res": 30, "dex": 22, "exp": 320, "gold": 20, "dtype": "arts",
             "traits": ["phys_immune", "fleeting"], "weight": 3, "sprite": "soul"},
        ],
        "boss": {"name": "Zombie Orc", "hp": 1500, "atk": 66, "def": 30, "res": 25, "dex": 8, "exp": 700, "gold": 600,
                 "dtype": "phys", "traits": ["regen", "enrage"], "sprite": "dark_knight"},
    },
]
