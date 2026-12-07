"""Mọi con số cân bằng game nằm ở file này. Sửa số rồi chạy lại game là xong, không cần đụng engine.py."""

# ---------- thời gian chờ ----------
FIGHTS_PER_BREAK = 5        # cứ mỗi 5 trận (hunt hoặc boss) thì phải nghỉ
BREAK_SECONDS = 5 * 60      # thời gian nghỉ sau mỗi đợt
DEATH_LOCK_SECONDS = 30 * 60  # bị khóa hunt/boss khi chết
DEATH_GOLD_LOSS = 0.10      # mất 10% vàng khi chết
# Hệ số nhân cho mọi thời gian chờ. 1.0 = đúng thật, 0.1 = nhanh gấp 10 lần để thử, 0 = tắt hẳn.
TIME_SCALE = 1.0

REST_COST_PER_LEVEL = 5     # nghỉ quán trọ tốn 5 vàng x cấp

# ---------- điểm kỹ năng ----------
POINTS_PER_LEVEL = 1        # mỗi lần lên cấp nhận 1 điểm
SKILL_UPGRADE_COST = 2      # nâng một kỹ năng tốn 2 điểm
SKILL_MAX_UPGRADE = 10      # mỗi kỹ năng nâng tối đa 10 lần
STAT_POINT_VALUE = {"atk": 1, "def": 1, "dex": 1, "luck": 1, "hp": 10, "mp": 10}  # 1 điểm cộng bao nhiêu

# ---------- Luck ----------
CRIT_PER_LUCK = 1.5         # mỗi điểm Luck cộng 1.5% tỉ lệ chí mạng
CRIT_CAP = 50
DODGE_PER_DEX = 0.8         # mỗi điểm DEX cộng 0.8% né đòn
DODGE_CAP = 35
DROP_BASE = 10              # tỉ lệ rớt vật phẩm cơ bản (%)
DROP_PER_LUCK = 1.0         # mỗi điểm Luck cộng 1% rớt đồ
DROP_CAP = 70
DROP_WEIGHTS = {"hp": 45, "mp": 30, "atk": 12, "def": 13}   # tỉ trọng loại vật phẩm rớt
# Trốn thoát (lệnh esc): tỉ lệ = BASE + Luck*PER_LUCK - Luck quái*ENEMY, nhân BOSS_MULT khi gặp boss
FLEE_BASE = 40
FLEE_PER_LUCK = 2
FLEE_ENEMY_LUCK = 1
FLEE_BOSS_MULT = 0.5
FLEE_MIN, FLEE_MAX = 10, 90

SELL_REFUND = 0.75          # nâng cấp trang bị được hoàn 75% giá món cũ

# ---------- độ khó ----------
# hp: nhân máu quái, stat: nhân ATK/DEF/DEX quái, reward: nhân EXP và vàng nhận được
DIFFICULTIES = [
    {"name": "Tân thủ",     "hp": 1.0, "stat": 1.0,  "reward": 1.0},
    {"name": "Bình thường", "hp": 1.5, "stat": 1.25, "reward": 1.6},
    {"name": "Cựu binh",    "hp": 2.0, "stat": 1.5,  "reward": 2.5},
]

# ---------- class ----------
# g = chỉ số tăng thêm mỗi cấp
CLASSES = {
    "knight": {
        "label": "Hiệp sĩ", "hp": 150, "mp": 30, "atk": 10, "def": 8, "dex": 5, "luck": 3,
        "g": {"hp": 18, "mp": 3, "atk": 2, "def": 2, "dex": 1, "luck": 0.5},
        "skills": [
            {"name": "Thủ Thế", "req": 1, "cost": 10, "type": "buff", "stat": "def", "base": 1.5, "per": 0.05, "turns": 3},
            {"name": "Đập Khiên", "req": 10, "cost": 22, "type": "strike", "base": 1.8, "per": 0.10},
            {"name": "Pháo Đài Bất Khuất", "req": 20, "cost": 40, "type": "buff", "stat": "def", "base": 2.0, "per": 0.10, "turns": 4},
        ],
        "blurb": "Trâu bò, chịu đòn tốt, mana ít.",
    },
    "priestess": {
        "label": "Nữ tư tế", "hp": 120, "mp": 80, "atk": 8, "def": 5, "dex": 6, "luck": 5,
        "g": {"hp": 14, "mp": 8, "atk": 2, "def": 1, "dex": 1, "luck": 0.5},
        "skills": [
            {"name": "Ánh Sáng Chữa Lành", "req": 1, "cost": 20, "type": "heal", "base": 0.35, "per": 0.03},
            {"name": "Thánh Quang", "req": 10, "cost": 28, "type": "strike", "base": 2.0, "per": 0.12},
            {"name": "Phúc Lành", "req": 20, "cost": 45, "type": "heal", "base": 0.70, "per": 0.03},
        ],
        "blurb": "Mana dồi dào, tự hồi máu giữa trận.",
    },
    "archer": {
        "label": "Cung thủ", "hp": 100, "mp": 50, "atk": 12, "def": 5, "dex": 9, "luck": 6,
        "g": {"hp": 11, "mp": 5, "atk": 3, "def": 1, "dex": 2, "luck": 0.7},
        "skills": [
            {"name": "Tập Trung", "req": 1, "cost": 12, "type": "buff", "stat": "atk", "base": 1.4, "per": 0.04, "turns": 3},
            {"name": "Mưa Tên", "req": 10, "cost": 26, "type": "strike", "base": 2.2, "per": 0.10},
            {"name": "Ngắm Tử Thần", "req": 20, "cost": 38, "type": "buff", "stat": "atk", "base": 1.8, "per": 0.08, "turns": 4},
        ],
        "blurb": "Sát thương cao, né và chí mạng nhiều, hơi mỏng máu.",
    },
}

# ---------- trang bị (5 bậc) ----------
# Bậc 1-3 mở theo khu vực. Bậc 4 mở khi hạ boss ở độ khó Bình thường, bậc 5 khi hạ boss ở độ khó Cựu binh.
GEAR = {
    "w": {  # vũ khí: ATK + chỉ số phụ tùy class
        "slot": "Vũ khí",
        "names": {
            "knight":    ["Kiếm sắt cùn", "Kiếm thép rèn", "Kiếm Dwarf", "Kiếm Mithril", "Kiếm Long Cốt"],
            "priestess": ["Gậy sồi", "Trượng bạc", "Trượng Nguyệt Quang", "Trượng Thánh Dương", "Trượng Tinh Tú"],
            "archer":    ["Cung săn", "Cung thủy tùng", "Cung Elf", "Cung Phong Linh", "Cung Thiên Lang"],
        },
        "atk": [4, 9, 16, 26, 40],
        "sec": {
            "knight":    ("def", [2, 4, 7, 11, 16]),
            "priestess": ("mp",  [10, 20, 35, 55, 80]),
            "archer":    ("dex", [1, 2, 4, 6, 9]),
        },
        "price": [50, 220, 700, 1800, 4000],
    },
    "a": {  # giáp: HP + DEF
        "slot": "Giáp",
        "names": ["Giáp da", "Giáp xích", "Giáp thép", "Giáp Mithril", "Giáp Long Lân"],
        "hp": [25, 60, 110, 180, 280], "def": [2, 5, 9, 15, 23],
        "price": [40, 180, 560, 1500, 3500],
    },
    "b": {  # giày: DEX + DEF
        "slot": "Giày",
        "names": ["Giày vải", "Giày da", "Giày sắt", "Giày Gió", "Giày Phong Vũ"],
        "dex": [1, 2, 4, 6, 9], "def": [1, 2, 3, 5, 8],
        "price": [30, 120, 400, 1000, 2500],
    },
}

# ---------- vật phẩm ----------
ITEMS = {
    "hp":  {"name": "Bình máu",        "price": 25, "desc": "Hồi 40% HP tối đa"},
    "mp":  {"name": "Bình mana",       "price": 30, "desc": "Hồi 40% mana tối đa"},
    "atk": {"name": "Thuốc sức mạnh",  "price": 50, "desc": "+25% ATK trong 3 trận"},
    "def": {"name": "Thuốc bền da",    "price": 50, "desc": "+25% DEF trong 3 trận"},
}

# ---------- khu vực ----------
# Chỉ số dưới đây là độ khó Tân thủ. Độ khó cao hơn nhân theo bảng DIFFICULTIES.
AREAS = [
    {
        "name": "Rừng Sương Mù",
        "monsters": [
            {"name": "Chuột rừng",  "hp": 28, "atk": 6,  "def": 1, "dex": 4,  "exp": 7,  "gold": 5},
            {"name": "Thỏ hung dữ", "hp": 24, "atk": 7,  "def": 1, "dex": 10, "exp": 8,  "gold": 5},
            {"name": "Goblin",      "hp": 42, "atk": 10, "def": 3, "dex": 5,  "exp": 13, "gold": 9},
        ],
        "boss": {"name": "Goblin King", "hp": 160, "atk": 16, "def": 6, "dex": 6, "exp": 60, "gold": 60},
    },
    {
        "name": "Hang Đá Orc",
        "monsters": [
            {"name": "Dơi hang", "hp": 50, "atk": 16, "def": 5, "dex": 14, "exp": 20, "gold": 16},
            {"name": "Orc lính", "hp": 90, "atk": 20, "def": 9, "dex": 5,  "exp": 28, "gold": 22},
            {"name": "Nhện đá",  "hp": 70, "atk": 24, "def": 8, "dex": 9,  "exp": 30, "gold": 24},
        ],
        "boss": {"name": "Orc Chúa Gorak", "hp": 360, "atk": 30, "def": 13, "dex": 7, "exp": 150, "gold": 140},
    },
    {
        "name": "Đầm Lầy Tử Khí",
        "monsters": [
            {"name": "Ma trơi",      "hp": 110, "atk": 32, "def": 14, "dex": 16, "exp": 46, "gold": 38},
            {"name": "Thằn lằn độc", "hp": 170, "atk": 36, "def": 18, "dex": 8,  "exp": 58, "gold": 46},
            {"name": "Xác sống",     "hp": 200, "atk": 40, "def": 20, "dex": 5,  "exp": 66, "gold": 52},
        ],
        "boss": {"name": "Phù thủy Morgra", "hp": 800, "atk": 50, "def": 24, "dex": 12, "exp": 330, "gold": 300},
    },
]

# ---------- slot lưu và nhịp lệnh ----------
SLOT_COUNT = 5
COMMAND_DELAY = (0.5, 1.0)  # GM trả lời sau khoảng ngẫu nhiên từ 0.5 đến 1 giây. (0, 0) = tắt
INSTANT_COMMANDS = ("help", "shop", "reset", "slot", "?")  # lệnh xem thông tin: trả lời ngay, không chờ
MAX_QUEUED_COMMANDS = 5     # gõ dồn quá số này trong lúc GM đang trả lời thì lệnh thừa bị bỏ

# ---------- avatar ----------
AVATAR_SIZE = 256           # ảnh avatar lưu ra là hình vuông 256x256
