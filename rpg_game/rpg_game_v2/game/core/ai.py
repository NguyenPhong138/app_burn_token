"""Chọn hành động cho thành viên đang tới lượt. Dùng cho nút Tự động đánh và bot tools/sim.py.

Trả về một lệnh dạng chữ cho exec_command, ví dụ "skill 2 1" (kỹ năng 2 lên quái số 1) hoặc "atk 0".
"""
from .combat import active_enemies, current_hero
from .stats import CLASSES, alive, enemy_stats, member, party, stats, unlocked_skills


def _ratio(s, m):
    return m["hp"] / max(1, stats(s, m)["max_hp"])


def _can(s, m, i):
    sk = CLASSES[m["cls"]]["skills"][i]
    return i in unlocked_skills(s, m) and m["mp"] >= sk["cost"]


def _pick_target(s, m, dtype):
    b = s["battle"]
    act = active_enemies(b)
    if dtype == "phys":
        hittable = [i for i in act if "phys_immune" not in b["enemies"][i]["traits"]]
        act = hittable or act
    # ưu tiên quái gần chết, rồi quái ATK cao
    return min(act, key=lambda i: (b["enemies"][i]["hp"], -b["enemies"][i]["atk"]))


def choose(s):
    b = s["battle"]
    cls = current_hero(s)
    if not b or cls is None:
        return None
    m = member(s, cls)
    st = stats(s, m)
    team = alive(s)
    boss = b["boss"]
    charging = any(b["enemies"][i]["charging"] for i in active_enemies(b))
    tgt = _pick_target(s, m, st["atk_type"])
    e = b["enemies"][tgt]

    if any(x["ko"] for x in party(s)) and s["inv"].get("revive"):
        return "item revive"
    if _ratio(s, m) < 0.35 and s["inv"].get("hp"):
        return "item hp"

    if cls == "priestess":
        low = [x for x in team if _ratio(s, x) < 0.55]
        if len(low) >= 2 and _can(s, m, 2):
            return "skill 3"
        if low and _can(s, m, 0):
            return "skill 1"
        if len(team) > 1 and not b["hot"] and _can(s, m, 1) and (charging or sum(_ratio(s, x) for x in team) / len(team) < 0.8):
            return "skill 2"
    elif cls == "knight":
        others = len(team) > 1
        taunted = any(b["enemies"][i]["taunt"] for i in active_enemies(b))
        if others and not taunted and _can(s, m, 0):
            strongest = max(active_enemies(b), key=lambda i: enemy_stats(b["enemies"][i])["atk"])
            return f"skill 1 {strongest}"
        if charging and _can(s, m, 2) and "def" not in b["buffs"].get(cls, {}):
            return "skill 3"
        if not others and cls not in b["shield"] and _can(s, m, 0) and (boss or len(active_enemies(b)) > 1):
            return f"skill 1 {tgt}"
        if boss and _can(s, m, 1) and m["mp"] >= CLASSES[cls]["skills"][1]["cost"] + CLASSES[cls]["skills"][0]["cost"]:
            return f"skill 2 {tgt}"
    elif cls == "archer":
        buff = b["buffs"].get(cls, {})
        if "atk" not in buff and (boss or e["hp"] > st["atk"] * 3):
            if _can(s, m, 2):
                return "skill 3"
            if _can(s, m, 0):
                return "skill 1"
        if _can(s, m, 1) and (boss or e["hp"] > st["atk"] * 2):
            return f"skill 2 {tgt}"
    elif cls == "mage":
        if boss and _can(s, m, 2) and "def" not in e["debuffs"] and len(team) > 1:
            return f"skill 3 {tgt}"
        fast = [i for i in active_enemies(b) if "dex" not in b["enemies"][i]["debuffs"] and enemy_stats(b["enemies"][i])["dex"] > st["dex"]]
        if fast and _can(s, m, 1):
            return f"skill 2 {fast[0]}"
        if _can(s, m, 0) and (boss or e["hp"] > st["atk"]):
            return f"skill 1 {tgt}"
    if m["mp"] < st["max_mp"] * 0.15 and s["inv"].get("mp") and cls in ("priestess", "mage"):
        return "item mp"
    return f"atk {tgt}"
