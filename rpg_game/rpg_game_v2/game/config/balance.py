"""Số liệu chung: thời gian chờ, party, công thức sát thương, đặc tính quái, Luck/DEX, điểm kỹ năng, slot lưu."""

# ---------- thời gian chờ ----------
# Thanh mệt: mỗi trận (hunt, boss, trốn) cộng FATIGUE_PER_FIGHT giây vào đồng hồ mệt, đồng hồ tự chạy về 0 theo giờ thật.
# Đồng hồ về 0 thì số trận đếm lại từ 0. Đủ FIGHTS_PER_BREAK trận khi đồng hồ chưa về 0 thì phải chờ nó chạy hết.
FIGHTS_PER_BREAK = 5
FATIGUE_PER_FIGHT = 60
DEATH_LOCK_SECONDS = 30 * 60   # cả đội gục: khóa hunt/boss, ngồi quanh lửa trại
DEATH_GOLD_LOSS = 0.10         # mất 10% vàng khi cả đội gục
PARTY_SWAP_SECONDS = 24 * 3600  # đổi hoặc cho thành viên rời đội xong phải chờ 1 ngày mới đổi tiếp
# Hệ số nhân cho mọi thời gian chờ. 1.0 = đúng thật, 0.1 = nhanh gấp 10 lần để thử, 0 = tắt hẳn.
TIME_SCALE = 1.0

REST_COST_PER_LEVEL = 5        # nghỉ nhà nghỉ tốn 5 vàng x tổng cấp của đội

# ---------- party ----------
PARTY_MAX = 3                  # đủ 3 ô ngay từ đầu, chiêu mộ ở Nhà nghỉ
RECRUIT_LEVEL_GAP = 2          # người mới chiêu mộ có cấp = cấp trưởng nhóm - 2 (ít nhất 1)
REVIVE_HP = 0.30               # cuộn hồi sinh: dậy với 30% HP
LOSE_REVIVE_HP = 0.30          # cả đội gục: tỉnh dậy ở lửa trại với 30% HP

# Số quái mỗi lần săn (1, 2 hoặc 3), tỉ trọng theo số thành viên còn đứng. Boss luôn đánh một mình.
ENEMY_COUNT_WEIGHTS = {1: [85, 15, 0], 2: [40, 45, 15], 3: [20, 45, 35]}
# Quái mạnh lên theo số người trong đội (n): HP x (1 + hệ số x (n - 1)). Boss chịu đòn của cả đội nên tăng nhiều hơn.
PARTY_SCALE = {"hp": 0.2, "boss_hp": 0.8, "boss_atk": 0.12}

# ---------- công thức sát thương (kiểu Arknights) ----------
# Vật lý: D = max(MIN_DAMAGE_RATIO * A, A - DEF)
# Phép (Arts): D = max(MIN_DAMAGE_RATIO * A, A * (1 - RES / 100)), RES chặn trong [0, RES_CAP]
MIN_DAMAGE_RATIO = 0.05
RES_CAP = 90
CRIT_MULT = 1.5

# ---------- boss ----------
BOSS_AOE_EVERY = 4             # cứ 4 lượt của boss: lượt thứ 3 lấy đà (báo trước), lượt thứ 4 tung đòn diện rộng
BOSS_AOE_MULT = 0.9            # đòn diện rộng = 90% ATK lên từng người
BOSS_DESPERATE_AT = 0.30       # còn dưới 30% HP: lấy đà tung thêm một đòn diện rộng mạnh (một lần mỗi trận)
BOSS_DESPERATE_MULT = 1.3

# ---------- đặc tính quái (trait) ----------
POISON_RATIO = 0.15            # độc: mỗi lượt mất 15% ATK của quái, bỏ qua DEF/RES
POISON_TURNS = 3
REGEN_RATIO = 0.03             # hồi máu: đầu mỗi lượt quái hồi 3% HP tối đa
ENRAGE_AT = 0.5                # nổi điên khi HP còn dưới 50%
ENRAGE_MULT = 1.3
FLEETING_TURNS = 3             # linh hồn tự tan biến sau 3 lượt của nó

# ---------- điểm kỹ năng ----------
POINTS_PER_LEVEL = 1
SKILL_UPGRADE_COST = 2
SKILL_MAX_UPGRADE = 10
STAT_POINT_VALUE = {"atk": 1, "def": 1, "res": 1, "dex": 1, "luck": 1, "hp": 10, "mp": 10}

# ---------- Luck / DEX ----------
CRIT_PER_LUCK = 1.5
CRIT_CAP = 50
DODGE_PER_DEX = 0.8
DODGE_CAP = 35
DROP_BASE = 10
DROP_PER_LUCK = 1.0            # dùng Luck trung bình của đội
DROP_CAP = 70
DROP_WEIGHTS = {"hp": 45, "mp": 30, "atk": 12, "def": 13}
# Trốn thoát: tỉ lệ (%) = FLEE_BASE + DEX trung bình của đội (người còn đứng), nhân FLEE_BOSS_MULT khi gặp boss
FLEE_BASE = 0
FLEE_BOSS_MULT = 0.5
FLEE_MIN, FLEE_MAX = 10, 90

SELL_REFUND = 0.75             # nâng cấp trang bị: trả giá món mới trừ 75% giá món cũ

# ---------- slot lưu ----------
SLOT_COUNT = 5
AVATAR_SIZE = 256
