"""Đội hình và nhà nghỉ: chiêu mộ, cho vào đội, rời đội, đổi người.

- Đủ PARTY_MAX ô ngay từ đầu; Pháp sư mở khi hạ Phù thủy (boss khu 3).
- Mỗi class chỉ có một người. Người đã chiêu mộ ở lại danh sách (s["roster"]) với cấp và trang bị của họ.
- Cho người vào ô trống: không mất gì. Rời đội hoặc đổi người: xong phải chờ PARTY_SWAP_SECONDS mới đổi tiếp.
- Nhân vật chính không rời đội được.
"""
from .. import config as cfg
from . import dice
from .state import full_heal, new_member
from .stats import CLASSES, class_unlocked, fmt_time, main_member, member


def slots(s):
    return cfg.PARTY_MAX


def swap_remaining(s):
    return max(0, int(s.get("party_lock_until", 0) - dice.clock()))


def roster_options(s):
    """Mọi class cho hộp nhà nghỉ: trạng thái 'party', 'bench' (đã chiêu mộ, đang nghỉ), 'new' (chiêu mộ được), 'locked'."""
    out = []
    for k, c in CLASSES.items():
        m = member(s, k)
        if k in s["party"]:
            st = "party"
        elif m:
            st = "bench"
        elif class_unlocked(s, k):
            st = "new"
        else:
            st = "locked"
        out.append({"cls": k, "label": c["label"], "state": st, "member": m, "unlock": c.get("unlock"),
                    "main": k == s["main"]})
    return out


def _recruit(s, cls):
    lead = main_member(s)
    used = {m["name"] for m in s["roster"].values()} | {s["name"]}
    names = [n for n in cfg.RECRUIT_NAMES.get(cls, []) if n not in used] or [CLASSES[cls]["label"]]
    lv = max(1, lead["lv"] - cfg.RECRUIT_LEVEL_GAP)
    m = new_member(cls, dice.rng.choice(names), lv)
    m["gear"] = {k: max(0, t - 1) for k, t in lead["gear"].items()}
    s["roster"][cls] = m
    full_heal(s, m)
    return m


def _blocked(s, out):
    if s["battle"]:
        out.append("Đang trong trận, không đổi đội được.")
        return True
    left = swap_remaining(s)
    if left > 0:
        out.append(f"Vừa đổi đội xong, còn **{fmt_time(left)}** nữa mới đổi tiếp được.")
        return True
    return False


def _lock(s):
    sec = cfg.PARTY_SWAP_SECONDS * cfg.TIME_SCALE
    if sec > 0:
        s["party_lock_until"] = dice.clock() + sec


def join(s, cls, out):
    """Cho class `cls` vào ô trống (chiêu mộ nếu chưa có). Không tính thời gian chờ."""
    if s["battle"]:
        out.append("Đang trong trận, không đổi đội được.")
        return False
    if cls not in CLASSES:
        out.append("Không có class này.")
        return False
    if cls in s["party"]:
        out.append("Người này đã trong đội.")
        return False
    if not class_unlocked(s, cls):
        out.append(f"{CLASSES[cls]['label']} chưa mở khóa ({CLASSES[cls].get('unlock')}).")
        return False
    if len(s["party"]) >= slots(s):
        out.append("Đội đã đủ người. Hãy đổi người.")
        return False
    m = member(s, cls)
    new = m is None
    if new:
        m = _recruit(s, cls)
    s["party"].append(cls)
    out.append(f"**{m['name']}** ({CLASSES[cls]['label']} cấp {m['lv']}) " + ("được chiêu mộ và " if new else "") + "vào đội.")
    return True


def leave(s, cls, out):
    if _blocked(s, out):
        return False
    if cls == s["main"]:
        out.append("Nhân vật chính không rời đội được.")
        return False
    if cls not in s["party"]:
        out.append("Người này không ở trong đội.")
        return False
    s["party"].remove(cls)
    _lock(s)
    out.append(f"**{member(s, cls)['name']}** ở lại nhà nghỉ.")
    return True


def swap(s, out_cls, in_cls, out):
    if _blocked(s, out):
        return False
    if out_cls == s["main"]:
        out.append("Nhân vật chính không rời đội được.")
        return False
    if out_cls not in s["party"] or in_cls in s["party"] or in_cls not in CLASSES:
        out.append("Không đổi được.")
        return False
    if not class_unlocked(s, in_cls):
        out.append(f"{CLASSES[in_cls]['label']} chưa mở khóa.")
        return False
    m = member(s, in_cls) or _recruit(s, in_cls)
    s["party"][s["party"].index(out_cls)] = in_cls
    _lock(s)
    out.append(f"**{member(s, out_cls)['name']}** ở lại nhà nghỉ, **{m['name']}** vào đội.")
    return True
