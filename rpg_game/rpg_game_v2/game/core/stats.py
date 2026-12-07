"""Chỉ số thành viên, trang bị, kỹ năng, quái, thời gian khóa. Chỉ đọc state, không in tin nhắn.

Thành viên (member) là dict: cls, name, lv, exp, hp, mp, points, alloc, skill_up, gear, ko.
State giữ toàn bộ thành viên đã chiêu mộ trong s["roster"] (khóa theo class), đội hình trong s["party"] (danh sách class,
người đầu tiên là nhân vật chính s["main"]).
"""
import math

from .. import config as cfg
from . import dice

CLASSES, AREAS, GEAR, ITEMS, DIFFS = cfg.CLASSES, cfg.AREAS, cfg.GEAR, cfg.ITEMS, cfg.DIFFICULTIES
STAT_LABEL = {"atk": "ATK", "def": "DEF", "res": "RES", "dex": "DEX", "luck": "LUCK", "hp": "HP", "mp": "MP"}
STAT_KEY = {"hp": "max_hp", "mp": "max_mp"}
DTYPE_LABEL = {"phys": "vật lý", "arts": "phép"}
TRAIT_LABEL = {"poison": "Độc", "regen": "Hồi máu", "enrage": "Nổi điên", "phys_immune": "Miễn nhiễm vật lý",
               "fleeting": "Tự tan biến",
               "fear": "Gây sợ hãi (giảm ATK)", "haunt": "Gây ám ảnh (giảm RES)", "daze": "Gây choáng váng (giảm DEX)"}
NUM_SKILLS = 3
GEAR_SLOTS = ("w", "a", "b")
MAX_TIER = len(GEAR["w"]["price"])


def crit_chance(luck):
    return min(cfg.CRIT_CAP, luck * cfg.CRIT_PER_LUCK)


def dodge_chance(dex):
    return min(cfg.DODGE_CAP, max(0, dex) * cfg.DODGE_PER_DEX)


def next_exp(lv):
    return 25 * lv + 5 * lv * lv


def fmt_time(sec):
    sec = max(0, int(sec))
    if sec >= 3600:
        return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"
    return f"{sec // 60:02d}:{sec % 60:02d}"


def area_label(s):
    return f"{AREAS[s['area']]['name']} · {DIFFS[s['diff']]['name']}"


# ---------- đội ----------
def member(s, cls):
    return s["roster"].get(cls)


def main_member(s):
    return s["roster"].get(s["main"]) if s.get("main") else None


def party(s):
    """Thành viên đang trong đội, theo thứ tự đội hình."""
    return [s["roster"][c] for c in s["party"] if c in s["roster"]]


def alive(s):
    return [m for m in party(s) if not m["ko"]]


def rest_cost(s):
    return cfg.REST_COST_PER_LEVEL * sum(m["lv"] for m in party(s))


# ---------- trang bị ----------
def gear_table(slot, cls):
    t = GEAR[slot]["classes"]
    return t.get(cls) or t["_default"]


def gear_item(cls, slot, tier):
    tab, i = gear_table(slot, cls), tier - 1
    st = {k: v[i] for k, v in tab.items() if k != "names"}
    return {"id": f"{slot}{tier}", "slot": slot, "tier": tier, "name": tab["names"][i], "stats": st,
            "price": GEAR[slot]["price"][i]}


def stat_text(st):
    return " ".join(f"+{v} {STAT_LABEL[k]}" for k, v in st.items())


def shop_tier_cap(s):
    cap = s["unlocked_area"] + 1 + (1 if s["best_diff"] >= 2 else 0) + (1 if s["best_diff"] >= 3 else 0)
    return min(MAX_TIER, cap)


def upgrade_cost(m, slot):
    """Giá nâng ô `slot` của thành viên lên bậc kế tiếp, hoặc None nếu đã tối đa."""
    t = m["gear"][slot]
    if t >= MAX_TIER:
        return None
    new = GEAR[slot]["price"][t]
    old = GEAR[slot]["price"][t - 1] if t else 0
    return new - math.floor(old * cfg.SELL_REFUND)


# ---------- chỉ số tổng của một thành viên ----------
def stats(s, m=None):
    """Chỉ số của thành viên m (mặc định: nhân vật chính), đã tính trang bị, điểm cộng, thuốc và hiệu ứng trong trận."""
    if m is None:
        m = main_member(s)
    c, n = CLASSES[m["cls"]], m["lv"] - 1
    g = c["g"]
    b = {"max_hp": c["hp"] + math.floor(g["hp"] * n), "max_mp": c["mp"] + math.floor(g["mp"] * n),
         "atk": c["atk"] + math.floor(g["atk"] * n), "def": c["def"] + math.floor(g["def"] * n),
         "res": c.get("res", 0) + math.floor(g.get("res", 0) * n),
         "dex": c["dex"] + math.floor(g["dex"] * n), "luck": c["luck"] + math.floor(g["luck"] * n)}
    for slot in GEAR_SLOTS:
        t = m["gear"][slot]
        if t:
            for k, v in gear_item(m["cls"], slot, t)["stats"].items():
                b[STAT_KEY.get(k, k)] += v
    for k, pts in m["alloc"].items():
        b[STAT_KEY.get(k, k)] += pts * cfg.STAT_POINT_VALUE[k]
    mul = {"atk": 1.0, "def": 1.0, "res": 1.0}
    if s["pot_buff"]["atk"] > 0:
        mul["atk"] *= 1.25
    if s["pot_buff"]["def"] > 0:
        mul["def"] *= 1.25
    bt = s.get("battle")
    if bt:
        for k, f in bt["buffs"].get(m["cls"], {}).items():
            st = f.get("stat", k)   # khóa có thể khác tên chỉ số (vd "debuff_atk"), để buff và debuff cùng chỉ số không đè nhau
            mul[st] = mul.get(st, 1.0) * f["mul"]
    b["buffed"] = sorted(k for k, v in mul.items() if v > 1)
    b["debuffed"] = sorted(k for k, v in mul.items() if v < 1)
    for k, v in mul.items():
        b[k] = math.floor(b[k] * v)
    b["atk_type"] = c.get("atk_type", "phys")
    return b


def clamp_vitals(s, m):
    st = stats(s, m)
    m["hp"] = max(0, min(m["hp"], st["max_hp"]))
    m["mp"] = max(0, min(m["mp"], st["max_mp"]))


def enemy_stats(e):
    """Chỉ số quái sau khi bị debuff (Cầu Băng, Dây Leo...)."""
    out = {k: e[k] for k in ("atk", "def", "res", "dex", "luck")}
    out["traits"] = e["traits"]
    for k, d in e.get("debuffs", {}).items():
        out[k] = math.floor(out[k] * d["mul"])
    return out


# ---------- kỹ năng ----------
def skill_value(cls, i, up):
    sk = CLASSES[cls]["skills"][i]
    return sk["base"] + sk["per"] * up


def debuff_mul(sk, up):
    d = sk["debuff"]
    return max(0.2, d["mul"] + d.get("per", 0) * up)


def skill_desc(cls, i, up):
    sk, v = CLASSES[cls]["skills"][i], skill_value(cls, i, up)
    t = sk["type"]
    if t == "buff":
        who = "cả đội" if sk.get("target") == "party" else "bản thân"
        return f"Tăng {round((v - 1) * 100)}% {STAT_LABEL[sk['stat']]} cho {who} trong {sk['turns']} lượt"
    if t == "strike":
        txt = f"Gây {round(v * 100)}% ATK sát thương {DTYPE_LABEL[sk.get('dtype', 'phys')]}"
        if sk.get("debuff"):
            stats_txt = ", ".join(STAT_LABEL[k] for k in sk["debuff"]["stats"])
            txt += f", giảm {round((1 - debuff_mul(sk, up)) * 100)}% {stats_txt} của mục tiêu trong {sk['debuff']['turns']} lượt"
        return txt + ", luôn trúng"
    if t == "heal":
        who = "cả đội" if sk.get("target") == "party" else "đồng đội thấp máu nhất"
        return f"Hồi {round(v * 100)}% HP tối đa cho {who}"
    if t == "hot":
        return f"Cả đội hồi {round(v * 100, 1)}% HP và {sk['mp']} mana mỗi lượt, trong {sk['turns']} lượt"
    if t == "taunt":
        resm = sk["res_base"] + sk["res_per"] * up
        return (f"Ép mục tiêu đánh bạn trong {sk['turns']} lượt, nhận khiên ảo {round(v * 100)}% HP tối đa, "
                f"RES +{round((resm - 1) * 100)}%")
    return ""


def skill_info(s, i, m=None):
    m = m or main_member(s)
    sk, up = CLASSES[m["cls"]]["skills"][i], m["skill_up"][i]
    return {"index": i + 1, "name": sk["name"], "cost": sk["cost"], "req": sk["req"], "up": up, "type": sk["type"],
            "unlocked": m["lv"] >= sk["req"], "desc": skill_desc(m["cls"], i, up)}


def unlocked_skills(s, m=None):
    m = m or main_member(s)
    return [i for i in range(NUM_SKILLS) if m["lv"] >= CLASSES[m["cls"]]["skills"][i]["req"]]


# ---------- khóa thời gian ----------
def lock_remaining(s):
    return max(0, math.ceil(s["locked_until"] - dice.clock()))


def fatigue_left(s):
    return max(0.0, s.get("fatigue_until", 0.0) - dice.clock())


def fatigue_count(s):
    """Số trận đang tính vào thanh mệt (đồng hồ chưa chạy hết)."""
    step = cfg.FATIGUE_PER_FIGHT * cfg.TIME_SCALE
    if step <= 0:
        return 0
    return min(cfg.FIGHTS_PER_BREAK, math.ceil(fatigue_left(s) / step - 1e-9))


def class_unlocked(s, cls):
    u = CLASSES[cls].get("unlock")
    if not u:
        return True
    if u.startswith("boss:"):
        a = int(u[5:]) - 1
        return 0 <= a < len(s["boss_clear"]) and s["boss_clear"][a]
    return False
