"""Tạo state mới, thành viên mới, nâng cấp save cũ, tóm tắt cho màn hình chọn slot. State là dict thuần (lưu JSON được)."""
from .. import config as cfg
from .stats import AREAS, CLASSES, NUM_SKILLS, area_label, stats

SAVE_VERSION = 5
_MEMBER_KEYS = ("lv", "exp", "hp", "mp", "points", "alloc", "skill_up", "gear")


def new_member(cls, name, lv=1):
    return {"cls": cls, "name": name, "lv": lv, "exp": 0, "hp": 1, "mp": 1, "points": max(0, lv - 1) * cfg.POINTS_PER_LEVEL,
            "alloc": {k: 0 for k in cfg.STAT_POINT_VALUE}, "skill_up": [0] * NUM_SKILLS,
            "gear": {"w": 0, "a": 0, "b": 0}, "ko": False}


def new_game():
    return {
        "v": SAVE_VERSION, "setup": "name", "name": "", "main": None,
        "roster": {},                                   # mọi thành viên đã có, khóa theo class
        "party": [],                                    # đội hình hiện tại (class), người đầu là nhân vật chính
        "party_lock_until": 0.0,                        # sau khi đổi đội phải chờ tới mốc này
        "gold": 30,
        "area": 0, "diff": 0,
        "unlocked_area": 0,
        "diff_unlocked": [1] * len(AREAS),
        "boss_clear": [False] * len(AREAS),             # đã hạ boss khu này ở độ khó bất kỳ (mở Tự động đánh)
        "best_diff": 0,
        "inv": {k: 0 for k in cfg.ITEMS} | {"hp": 3, "mp": 1},
        "pot_buff": {"atk": 0, "def": 0},
        "battle": None,
        "journey": {"events": {}, "alarm": 0, "check": 0, "adv": 0, "opening": None, "next": []},  # tới lần ghé nhà nghỉ kế
        "fork": None,                                   # ngã ba đang chờ chọn hướng: [loại đường x3]
        "event": None,                                  # sự kiện đang chờ chọn phương án: {"id": ...}
        "fatigue_until": 0.0,
        "locked_until": 0.0, "lock_reason": "",
        "cleared": False, "kills": 0, "deaths": 0,
    }


def _fill(base, s):
    for k, v in s.items():
        if isinstance(base.get(k), dict) and isinstance(v, dict) and k not in ("roster",):
            base[k].update(v)
        else:
            base[k] = v
    return base


def migrate(s):
    """Nhận một save bất kỳ (v2 đến v5), trả về state v5 hoặc None nếu không dùng được."""
    if not isinstance(s, dict) or s.get("v") not in (2, 3, 4, SAVE_VERSION):
        return None
    if s["v"] == SAVE_VERSION:
        base = _fill(new_game(), s)
        for cls, m in list(base["roster"].items()):
            nm = new_member(cls, m.get("name", cls))
            for k, v in m.items():
                if isinstance(nm.get(k), dict) and isinstance(v, dict):
                    nm[k].update(v)
                else:
                    nm[k] = v
            nm["skill_up"] = (list(nm["skill_up"]) + [0] * NUM_SKILLS)[:NUM_SKILLS]
            base["roster"][cls] = nm
    else:
        base = _from_single(s)
    n = len(AREAS)
    base["diff_unlocked"] = (list(base["diff_unlocked"]) + [1] * n)[:n]
    base["boss_clear"] = (list(base["boss_clear"]) + [False] * n)[:n]
    base["v"] = SAVE_VERSION
    return base


def _from_single(s):
    """Save bản 1 nhân vật (v2-v4) thành v5: nhân vật cũ là nhân vật chính, đội 1 người."""
    old_v = s["v"]
    base = new_game()
    for k in ("setup", "name", "gold", "area", "diff", "unlocked_area", "diff_unlocked", "best_diff", "cleared",
              "kills", "deaths", "locked_until", "lock_reason"):
        if k in s:
            base[k] = s[k]
    for k in ("inv", "pot_buff"):
        if isinstance(s.get(k), dict):
            base[k].update(s[k])
    cls = s.get("cls")
    if cls in CLASSES:
        m = new_member(cls, s.get("name") or cls)
        for k in _MEMBER_KEYS:
            if k in s:
                if isinstance(m[k], dict) and isinstance(s[k], dict):
                    m[k].update(s[k])
                else:
                    m[k] = s[k]
        m["skill_up"] = (list(m["skill_up"]) + [0] * NUM_SKILLS)[:NUM_SKILLS]
        if old_v == 2:  # save chưa có điểm kỹ năng: tặng bù mỗi cấp 1 điểm
            m["points"] = max(0, m["lv"] - 1) * cfg.POINTS_PER_LEVEL
        base["roster"] = {cls: m}
        base["party"] = [cls]
        base["main"] = cls
    n = len(AREAS)
    clear = [base["unlocked_area"] > a for a in range(n)]
    if base.get("cleared") and n >= 3:
        clear[2] = True
    base["boss_clear"] = clear
    if base["unlocked_area"] >= 2 and base.get("cleared"):
        base["unlocked_area"] = 3  # hạ Morgra ở bản cũ: mở luôn khu 4 mới
    base["battle"] = None          # trận đang dở của bản cũ được kết thúc
    return base


def slot_summary(s):
    if s["setup"] == "name" or not s["name"]:
        return {"title": "Chưa đặt tên", "detail": "Đang tạo nhân vật", "name": "", "cls": None}
    if s["setup"] == "class" or not s.get("main"):
        return {"title": s["name"], "detail": "Chưa chọn class", "name": s["name"], "cls": None}
    m = s["roster"][s["main"]]
    extra = f" · đội {len(s['party'])} người" if len(s["party"]) > 1 else ""
    return {"title": s["name"], "detail": f"{CLASSES[m['cls']]['label']} · cấp {m['lv']}{extra} · {area_label(s)}",
            "name": s["name"], "cls": m["cls"]}


def full_heal(s, m):
    st = stats(s, m)
    m["hp"], m["mp"], m["ko"] = st["max_hp"], st["max_mp"], False
