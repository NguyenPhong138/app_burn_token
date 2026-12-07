"""Logic game. Không phụ thuộc giao diện: nhận lệnh dạng chữ, trả về danh sách tin nhắn của GM.

Trạng thái game là một dict thuần (lưu được thẳng ra JSON). Hàm chính: exec_command(state, text).
Tin nhắn dùng ký hiệu nhẹ: **đậm**, `mã lệnh`, và khối ``` cho bảng canh cột.
"""
import math
import random
import time

import config as cfg

rng = random.Random()
clock = time.time  # có thể thay trong test

CLASSES, AREAS, GEAR, ITEMS, DIFFS = cfg.CLASSES, cfg.AREAS, cfg.GEAR, cfg.ITEMS, cfg.DIFFICULTIES
STAT_LABEL = {"atk": "ATK", "def": "DEF", "dex": "DEX", "luck": "LUCK", "hp": "HP", "mp": "MP"}
STAT_KEY = {"hp": "max_hp", "mp": "max_mp"}  # tên trong dict stats() khác tên điểm cộng
SAVE_VERSION = 3
NUM_SKILLS = 3


def chance(p):
    return rng.random() * 100 < p


def crit_chance(luck):
    return min(cfg.CRIT_CAP, luck * cfg.CRIT_PER_LUCK)


def dodge_chance(dex):
    return min(cfg.DODGE_CAP, dex * cfg.DODGE_PER_DEX)


def next_exp(lv):
    return 25 * lv + 5 * lv * lv


def rest_cost(s):
    return cfg.REST_COST_PER_LEVEL * s["lv"]


def fmt_time(sec):
    sec = max(0, int(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def new_game():
    return {
        "v": SAVE_VERSION, "setup": "name", "name": "", "cls": None,
        "lv": 1, "exp": 0, "hp": 1, "mp": 1, "gold": 30,
        "points": 0,                               # điểm kỹ năng chưa dùng
        "alloc": {k: 0 for k in cfg.STAT_POINT_VALUE},  # số điểm đã cộng vào từng chỉ số
        "skill_up": [0] * NUM_SKILLS,              # số lần đã nâng của từng kỹ năng
        "area": 0, "diff": 0,                      # khu và độ khó đang farm (chỉ số từ 0)
        "unlocked_area": 0,                        # khu cao nhất đã mở (chỉ số)
        "diff_unlocked": [1] * len(AREAS),         # số độ khó đã mở của từng khu
        "best_diff": 0,                            # độ khó cao nhất từng hạ boss (0..3), quyết định bậc đồ trong shop
        "gear": {"w": 0, "a": 0, "b": 0},
        "inv": {"hp": 3, "mp": 1, "atk": 0, "def": 0},
        "pot_buff": {"atk": 0, "def": 0},
        "battle": None,
        "fights": 0,                               # số trận đã đánh kể từ lần nghỉ gần nhất
        "locked_until": 0.0, "lock_reason": "",
        "cleared": False, "kills": 0, "deaths": 0, "confirm_reset": False,
    }


def slot_summary(s):
    """Thông tin ngắn để hiện trên màn hình chọn slot."""
    if s["setup"] == "name" or not s["name"]:
        return {"title": "Chưa đặt tên", "detail": "Đang tạo nhân vật", "name": "", "cls": None}
    if s["setup"] == "class":
        return {"title": s["name"], "detail": "Chưa chọn class", "name": s["name"], "cls": None}
    return {"title": s["name"], "detail": f"{CLASSES[s['cls']]['label']} · cấp {s['lv']} · {area_label(s)}",
            "name": s["name"], "cls": s["cls"]}


def migrate(s):
    """Nhận một save bất kỳ, trả về state hợp lệ hoặc None nếu không dùng được."""
    if not isinstance(s, dict) or s.get("v") not in (2, SAVE_VERSION):
        return None
    base = new_game()
    base.update(s)
    if s["v"] == 2:  # save cũ chưa có điểm kỹ năng: tặng bù mỗi cấp đã lên 1 điểm
        base["points"] = max(0, base["lv"] - 1) * cfg.POINTS_PER_LEVEL
        base["v"] = SAVE_VERSION
    return base


# ---------- trang bị và chỉ số ----------
def gear_item(cls, slot, tier):
    g, i, st = GEAR[slot], tier - 1, {}
    if slot == "w":
        st["atk"] = g["atk"][i]
        k, arr = g["sec"][cls]
        st[k] = arr[i]
        name = g["names"][cls][i]
    elif slot == "a":
        st["hp"], st["def"], name = g["hp"][i], g["def"][i], g["names"][i]
    else:
        st["dex"], st["def"], name = g["dex"][i], g["def"][i], g["names"][i]
    return {"id": f"{slot}{tier}", "slot": slot, "tier": tier, "name": name, "stats": st, "price": g["price"][i]}


def stat_text(st):
    return " ".join(f"+{v} {STAT_LABEL[k]}" for k, v in st.items())


def shop_tier_cap(s):
    cap = s["unlocked_area"] + 1 + (1 if s["best_diff"] >= 2 else 0) + (1 if s["best_diff"] >= 3 else 0)
    return min(5, cap)


def stats(s):
    c, n = CLASSES[s["cls"]], s["lv"] - 1
    b = {"max_hp": c["hp"] + c["g"]["hp"] * n, "max_mp": c["mp"] + c["g"]["mp"] * n,
         "atk": c["atk"] + c["g"]["atk"] * n, "def": c["def"] + c["g"]["def"] * n, "dex": c["dex"] + c["g"]["dex"] * n,
         "luck": c["luck"] + math.floor(c["g"]["luck"] * n)}
    for slot in ("w", "a", "b"):
        t = s["gear"][slot]
        if t:
            st = gear_item(s["cls"], slot, t)["stats"]
            b["max_hp"] += st.get("hp", 0)
            b["max_mp"] += st.get("mp", 0)
            b["atk"] += st.get("atk", 0)
            b["def"] += st.get("def", 0)
            b["dex"] += st.get("dex", 0)
    for k, pts in s["alloc"].items():  # điểm kỹ năng đã cộng
        b[STAT_KEY.get(k, k)] += pts * cfg.STAT_POINT_VALUE[k]
    am = dm = 1.0
    if s["pot_buff"]["atk"] > 0:
        am *= 1.25
    if s["pot_buff"]["def"] > 0:
        dm *= 1.25
    if s["battle"]:
        bf = s["battle"]["buffs"]
        if "atk" in bf:
            am *= bf["atk"]["mul"]
        if "def" in bf:
            dm *= bf["def"]["mul"]
    b["atk_buffed"], b["def_buffed"] = am > 1, dm > 1
    b["atk"], b["def"] = math.floor(b["atk"] * am), math.floor(b["def"] * dm)
    return b


def _clamp_vitals(s):
    st = stats(s)
    s["hp"] = max(0, min(s["hp"], st["max_hp"]))
    s["mp"] = max(0, min(s["mp"], st["max_mp"]))


# ---------- kỹ năng ----------
def skill_value(cls, i, up):
    sk = CLASSES[cls]["skills"][i]
    return sk["base"] + sk["per"] * up


def skill_desc(cls, i, up):
    sk, v = CLASSES[cls]["skills"][i], skill_value(cls, i, up)
    if sk["type"] == "buff":
        return f"Tăng {round((v - 1) * 100)}% {STAT_LABEL[sk['stat']]} trong {sk['turns']} lượt"
    if sk["type"] == "strike":
        return f"Gây {round(v * 100)}% ATK sát thương, luôn trúng"
    return f"Hồi {round(v * 100)}% HP tối đa"


def skill_info(s, i):
    sk, up = CLASSES[s["cls"]]["skills"][i], s["skill_up"][i]
    return {"index": i + 1, "name": sk["name"], "cost": sk["cost"], "req": sk["req"], "up": up,
            "unlocked": s["lv"] >= sk["req"], "desc": skill_desc(s["cls"], i, up)}


def unlocked_skills(s):
    return [i for i in range(NUM_SKILLS) if s["lv"] >= CLASSES[s["cls"]]["skills"][i]["req"]]


# ---------- khóa thời gian ----------
def lock_remaining(s):
    return max(0, math.ceil(s["locked_until"] - clock()))


def _lock(s, seconds, reason):
    scaled = seconds * cfg.TIME_SCALE
    if scaled > 0:
        s["locked_until"] = clock() + scaled
        s["lock_reason"] = reason


def _blocked_text(s):
    left = fmt_time(lock_remaining(s))
    who = "Bạn đang hồi phục sau khi gục ngã" if s["lock_reason"] == "death" else "Bạn đang nghỉ lấy sức"
    return f"{who}, còn **{left}** nữa mới đánh được. Trong lúc chờ vẫn dùng được `shop`, `buy`, `use`, `rest`, `area`, `add`, `upgrade`."


# ---------- quái ----------
def make_enemy(area, diff, boss):
    t = AREAS[area]["boss"] if boss else rng.choice(AREAS[area]["monsters"])
    d = DIFFS[diff]
    hp = round(t["hp"] * d["hp"])
    luck = t.get("luck", max(1, t["dex"] // 2))
    return {"name": t["name"], "hp": hp, "max_hp": hp,
            "atk": round(t["atk"] * d["stat"]), "def": round(t["def"] * d["stat"]), "dex": round(t["dex"] * d["stat"]),
            "luck": round(luck * d["stat"]),
            "exp": round(t["exp"] * d["reward"]), "gold": round(t["gold"] * d["reward"])}


def area_label(s):
    return f"{AREAS[s['area']]['name']} · {DIFFS[s['diff']]['name']}"


# ---------- trận đánh ----------
def _battle_prompt(s):
    n = len(unlocked_skills(s))
    sk = "`skill`" if n == 1 else f"`skill 1-{n}`"
    return f"Chọn: `atk` · {sk} · `item hp|mp` · `esc`"


def _status_line(s):
    e, st = s["battle"]["enemy"], stats(s)
    return f"{e['name']}: {e['hp']}/{e['max_hp']} HP · Bạn: {s['hp']}/{st['max_hp']} HP · {s['mp']}/{st['max_mp']} MP"


def _start_battle(s, out, boss):
    enemy = make_enemy(s["area"], s["diff"], boss)
    player_first = stats(s)["dex"] >= enemy["dex"]  # thứ tự đi chốt một lần từ đầu trận, theo DEX
    s["battle"] = {"enemy": enemy, "buffs": {}, "boss": boss, "e_turns": 0, "area": s["area"], "diff": s["diff"]}
    out.append(f"**{enemy['name']}** chặn đường bạn. Đây là trận boss!" if boss else f"Một con **{enemy['name']}** xuất hiện!")
    out.append("Bạn nhanh hơn, bạn đi trước." if player_first else f"**{enemy['name']}** nhanh hơn, nó đi trước.")
    if not player_first:
        _enemy_act(s, out)
        if s["hp"] <= 0:
            return _lose(s, out)
    out.append(_battle_prompt(s))


def _enemy_act(s, out):
    b = s["battle"]
    e, st = b["enemy"], stats(s)
    b["e_turns"] += 1
    heavy = b["boss"] and b["e_turns"] % 3 == 0
    verb = "tung đòn nặng" if heavy else "tấn công"
    if chance(dodge_chance(st["dex"])):
        out.append(f"**{e['name']}** {verb} nhưng bạn né được.")
        return
    d, crit = max(1, e["atk"] - st["def"]), False
    if chance(crit_chance(e.get("luck", e["dex"] // 2))):
        crit, d = True, math.floor(d * 1.5)
    if heavy:
        d = math.floor(d * 1.5)
    s["hp"] = max(0, s["hp"] - d)
    out.append(f"**{e['name']}** {verb}{' (chí mạng)' if crit else ''}, bạn mất **{d}** HP.")


def _tick_buffs(s, out):
    bf = s["battle"]["buffs"]
    for k in list(bf):
        f = bf[k]
        if f["fresh"]:
            f["fresh"] = False
            continue
        f["turns"] -= 1
        if f["turns"] <= 0:
            del bf[k]
            out.append(f"Hiệu ứng **{f['label']}** đã hết.")


def _end_player_turn(s, out):
    """Gọi sau mỗi hành động tiêu một lượt (atk, skill, trốn thất bại)."""
    e = s["battle"]["enemy"]
    if e["hp"] <= 0:
        return _win(s, out)
    _enemy_act(s, out)
    if s["hp"] <= 0:
        return _lose(s, out)
    _tick_buffs(s, out)
    out.append(_status_line(s))
    out.append(_battle_prompt(s))


def _decay_pot_buffs(s, out):
    for k in ("atk", "def"):
        if s["pot_buff"][k] > 0:
            s["pot_buff"][k] -= 1
            if s["pot_buff"][k] == 0:
                out.append(f"Hiệu ứng {ITEMS[k]['name']} đã hết.")


def _add_exp(s, amount, out):
    s["exp"] += amount
    while s["exp"] >= next_exp(s["lv"]):
        s["exp"] -= next_exp(s["lv"])
        s["lv"] += 1
        s["points"] += cfg.POINTS_PER_LEVEL
        st = stats(s)
        s["hp"], s["mp"] = st["max_hp"], st["max_mp"]
        out.append(f"**Lên cấp {s['lv']}!** HP và mana được hồi đầy, nhận **+{cfg.POINTS_PER_LEVEL} điểm kỹ năng** (đang có {s['points']}).")
        for i, sk in enumerate(CLASSES[s["cls"]]["skills"]):
            if sk["req"] == s["lv"]:
                out.append(f"**Mở kỹ năng mới: {sk['name']}** (dùng `skill {i + 1}`).")


def _finish_fight(s, out):
    """Tính số trận liên tiếp, đủ 5 trận thì bắt nghỉ."""
    s["fights"] += 1
    if s["fights"] >= cfg.FIGHTS_PER_BREAK:
        s["fights"] = 0
        if cfg.BREAK_SECONDS * cfg.TIME_SCALE > 0:
            _lock(s, cfg.BREAK_SECONDS, "break")
            out.append(f"Bạn đã chiến đấu {cfg.FIGHTS_PER_BREAK} trận liên tiếp và cần nghỉ **{fmt_time(cfg.BREAK_SECONDS * cfg.TIME_SCALE)}**.")


def _roll_drops(s, boss, out):
    """Luck quyết định tỉ lệ rớt. Boss luôn rớt ít nhất 1 món."""
    p = min(cfg.DROP_CAP, cfg.DROP_BASE + stats(s)["luck"] * cfg.DROP_PER_LUCK)
    n = (1 if boss else 0) + (1 if chance(p) else 0)
    for _ in range(n):
        item = rng.choices(list(cfg.DROP_WEIGHTS), weights=list(cfg.DROP_WEIGHTS.values()))[0]
        s["inv"][item] += 1
        out.append(f"Rớt vật phẩm: **{ITEMS[item]['name']}**.")


def _win(s, out):
    b = s["battle"]
    e = b["enemy"]
    out.append(f"Bạn hạ gục **{e['name']}**. Nhận **{e['exp']} EXP** và **{e['gold']} vàng**.")
    s["gold"] += e["gold"]
    s["kills"] += 1
    s["battle"] = None
    _roll_drops(s, b["boss"], out)
    _decay_pot_buffs(s, out)
    _add_exp(s, e["exp"], out)
    if b["boss"]:
        a, d = b["area"], b["diff"]
        s["best_diff"] = max(s["best_diff"], d + 1)
        if a < len(AREAS) - 1 and s["unlocked_area"] < a + 1:
            s["unlocked_area"] = a + 1
            out.append(f"**Khu vực mới mở: {AREAS[a + 1]['name']}.** Gõ `rpg area {a + 2}` để đến đó.")
        if d < len(DIFFS) - 1 and s["diff_unlocked"][a] < d + 2:
            s["diff_unlocked"][a] = d + 2
            out.append(f"**Mở độ khó {DIFFS[d + 1]['name']} cho {AREAS[a]['name']}.** Gõ `rpg area {a + 1} {d + 2}`.")
        if a == len(AREAS) - 1 and not s["cleared"]:
            s["cleared"] = True
            out.append("**Bạn đã hạ boss cuối của bản này. Cảm ơn bạn đã chơi!** Vẫn có thể farm tiếp và thử các độ khó cao hơn.")
        if d >= 1 and d + 1 == s["best_diff"]:
            out.append(f"Shop đã mở thêm trang bị bậc {shop_tier_cap(s)}.")
    _finish_fight(s, out)


def _lose(s, out):
    e = s["battle"]["enemy"]
    st = stats(s)
    lost = math.floor(s["gold"] * cfg.DEATH_GOLD_LOSS)
    s["gold"] -= lost
    s["deaths"] += 1
    s["battle"] = None
    s["fights"] = 0
    _decay_pot_buffs(s, out)
    s["hp"] = max(1, math.ceil(st["max_hp"] * 0.3))
    msg = f"Bạn gục ngã trước **{e['name']}**. Bạn mất **{lost} vàng** và tỉnh dậy ở thị trấn với {s['hp']} HP."
    if cfg.DEATH_LOCK_SECONDS * cfg.TIME_SCALE > 0:
        _lock(s, cfg.DEATH_LOCK_SECONDS, "death")
        msg += f" Bạn cần **{fmt_time(cfg.DEATH_LOCK_SECONDS * cfg.TIME_SCALE)}** để hồi phục trước khi đánh tiếp."
    out.append(msg)


# ---------- hành động trong trận ----------
def _cmd_atk(s, out):
    e, st = s["battle"]["enemy"], stats(s)
    if chance(dodge_chance(e["dex"])):
        out.append(f"Bạn tấn công **{e['name']}** nhưng nó né được.")
    else:
        d, crit = max(1, st["atk"] - e["def"]), False
        if chance(crit_chance(st["luck"])):
            crit, d = True, math.floor(d * 1.5)
        e["hp"] = max(0, e["hp"] - d)
        out.append(f"Bạn tấn công **{e['name']}**{' (chí mạng)' if crit else ''}, gây **{d}** sát thương.")
    _end_player_turn(s, out)


def _cmd_skill(s, args, out):
    idx = 0
    if args:
        if not args[0].isdigit() or not 1 <= int(args[0]) <= NUM_SKILLS:
            out.append(f"Dùng: `skill 1` đến `skill {NUM_SKILLS}`.")
            return
        idx = int(args[0]) - 1
    info = skill_info(s, idx)
    if not info["unlocked"]:
        out.append(f"**{info['name']}** mở ở cấp {info['req']}.")
        return
    if s["mp"] < info["cost"]:
        out.append(f"Không đủ mana cho **{info['name']}** (cần {info['cost']}, bạn có {s['mp']}).")
        return
    sk, b, st = CLASSES[s["cls"]]["skills"][idx], s["battle"], stats(s)
    v = skill_value(s["cls"], idx, info["up"])
    if sk["type"] == "heal":
        if s["hp"] >= st["max_hp"]:
            out.append("HP của bạn đã đầy, chưa cần hồi.")
            return
        real = min(math.floor(st["max_hp"] * v), st["max_hp"] - s["hp"])
        s["mp"] -= sk["cost"]
        s["hp"] += real
        out.append(f"Bạn dùng **{sk['name']}**, hồi **{real}** HP.")
    elif sk["type"] == "buff":
        if sk["stat"] in b["buffs"]:
            out.append(f"Đang có hiệu ứng tăng {STAT_LABEL[sk['stat']]}, chờ hết rồi dùng tiếp.")
            return
        s["mp"] -= sk["cost"]
        b["buffs"][sk["stat"]] = {"mul": v, "turns": sk["turns"], "fresh": True, "label": sk["name"]}
        out.append(f"Bạn dùng **{sk['name']}**: {info['desc'][0].lower() + info['desc'][1:]}.")
    else:  # strike: sát thương theo hệ số ATK, luôn trúng
        e = b["enemy"]
        s["mp"] -= sk["cost"]
        d, crit = max(1, math.floor(st["atk"] * v) - e["def"]), False
        if chance(crit_chance(st["luck"])):
            crit, d = True, math.floor(d * 1.5)
        e["hp"] = max(0, e["hp"] - d)
        out.append(f"Bạn dùng **{sk['name']}** lên **{e['name']}**{' (chí mạng)' if crit else ''}, gây **{d}** sát thương.")
    _end_player_turn(s, out)


def _cmd_esc(s, out):
    b = s["battle"]
    e, st = b["enemy"], stats(s)
    p = cfg.FLEE_BASE + st["luck"] * cfg.FLEE_PER_LUCK - e.get("luck", 0) * cfg.FLEE_ENEMY_LUCK
    if b["boss"]:
        p *= cfg.FLEE_BOSS_MULT
    p = round(max(cfg.FLEE_MIN, min(cfg.FLEE_MAX, p)))
    if chance(p):
        out.append(f"Bạn **trốn thoát** khỏi **{e['name']}** (tỉ lệ {p}%). Không nhận thưởng.")
        s["battle"] = None
        _decay_pot_buffs(s, out)
        _finish_fight(s, out)
    else:
        out.append(f"Bạn cố trốn nhưng **{e['name']}** chặn lại (tỉ lệ {p}%).")
        _end_player_turn(s, out)


# ---------- vật phẩm ----------
def _use_item(s, item_id, out):
    """Trả về True nếu đã tiêu vật phẩm."""
    it = ITEMS.get(item_id)
    if not it:
        out.append("Vật phẩm không có. Dùng: `hp`, `mp`, `atk`, `def`.")
        return False
    if not s["inv"][item_id]:
        out.append(f"Bạn hết **{it['name']}**. Mua thêm ở `rpg shop`.")
        return False
    st = stats(s)
    if item_id == "hp":
        if s["hp"] >= st["max_hp"]:
            out.append("HP đã đầy.")
            return False
        real = min(math.floor(st["max_hp"] * 0.4), st["max_hp"] - s["hp"])
        s["hp"] += real
        out.append(f"Dùng **{it['name']}**, hồi **{real}** HP.")
    elif item_id == "mp":
        if s["mp"] >= st["max_mp"]:
            out.append("Mana đã đầy.")
            return False
        real = min(math.floor(st["max_mp"] * 0.4), st["max_mp"] - s["mp"])
        s["mp"] += real
        out.append(f"Dùng **{it['name']}**, hồi **{real}** mana.")
    else:
        if s["pot_buff"][item_id] > 0:
            out.append(f"**{it['name']}** đang có hiệu lực (còn {s['pot_buff'][item_id]} trận).")
            return False
        s["pot_buff"][item_id] = 3
        out.append(f"Dùng **{it['name']}**: {it['desc']} tiếp theo.")
    s["inv"][item_id] -= 1
    return True


# ---------- ngoài trận ----------
def _cmd_rest(s, out):
    st, cost = stats(s), rest_cost(s)
    if s["hp"] >= st["max_hp"] and s["mp"] >= st["max_mp"]:
        out.append("Bạn đang đầy sức, không cần nghỉ.")
        return
    if s["gold"] < cost:
        out.append(f"Nghỉ ở quán trọ tốn **{cost} vàng**, bạn chỉ có {s['gold']}. Dùng bình máu hoặc đi săn kiếm thêm vàng.")
        return
    s["gold"] -= cost
    s["hp"], s["mp"] = st["max_hp"], st["max_mp"]
    out.append(f"Bạn nghỉ ở quán trọ (-{cost} vàng). HP và mana đã đầy.")


def _refund(s, slot):
    old = s["gear"][slot]
    return math.floor(GEAR[slot]["price"][old - 1] * cfg.SELL_REFUND) if old else 0


def _cmd_shop(s, out):
    cap = shop_tier_cap(s)
    rows = [["Mã", "Tên", "Chỉ số", "Giá"]]
    for slot in ("w", "a", "b"):
        for t in range(1, cap + 1):
            g = gear_item(s["cls"], slot, t)
            if s["gear"][slot] >= t:
                price = "đã có"
            elif s["gear"][slot]:
                price = f"{g['price']}g (trả {g['price'] - _refund(s, slot)}g)"
            else:
                price = f"{g['price']}g"
            rows.append([g["id"], g["name"], stat_text(g["stats"]), price])
    for k, it in ITEMS.items():
        rows.append([k, it["name"], it["desc"], f"{it['price']}g (có {s['inv'][k]})"])
    w = [max(len(r[i]) for r in rows) for i in range(3)]
    table = [f"{r[0].ljust(w[0])}  {r[1].ljust(w[1])}  {r[2].ljust(w[2])}  {r[3]}" for r in rows]
    out.append(f"**Cửa hàng** · Bạn có **{s['gold']} vàng**. Mua bằng `rpg buy <mã> [số lượng]`.\n```\n" + "\n".join(table) + "\n```\n"
               f"Nâng cấp trang bị được hoàn {round(cfg.SELL_REFUND * 100)}% giá món cũ (số trả đã trừ sẵn). "
               "Bậc 4 mở khi hạ boss độ khó Bình thường, bậc 5 khi hạ boss độ khó Cựu binh.")


def _cmd_buy(s, args, out):
    if not args:
        out.append("Dùng: `rpg buy <mã>`, ví dụ `rpg buy w1` hoặc `rpg buy hp 3`.")
        return
    item = args[0]
    if item in ITEMS:
        n = 1
        if len(args) > 1 and args[1].isdigit():
            n = max(1, min(99, int(args[1])))
        cost = ITEMS[item]["price"] * n
        if s["gold"] < cost:
            out.append(f"Cần **{cost} vàng**, bạn có {s['gold']}.")
            return
        s["gold"] -= cost
        s["inv"][item] += n
        out.append(f"Đã mua {n} **{ITEMS[item]['name']}** (-{cost} vàng).")
        return
    if len(item) != 2 or item[0] not in GEAR or item[1] not in "12345":
        out.append("Mã không hợp lệ. Xem danh sách bằng `rpg shop`.")
        return
    slot, tier = item[0], int(item[1])
    if tier > shop_tier_cap(s):
        out.append("Món này chưa lên kệ. Hạ boss để mở thêm.")
        return
    if s["gear"][slot] >= tier:
        out.append("Bạn đã có món này hoặc món tốt hơn.")
        return
    g = gear_item(s["cls"], slot, tier)
    refund = _refund(s, slot)
    net = g["price"] - refund
    if s["gold"] < net:
        extra = f" (đã trừ hoàn {refund} vàng từ món cũ)" if refund else ""
        out.append(f"**{g['name']}** giá {g['price']} vàng{extra}, bạn có {s['gold']}.")
        return
    old = gear_item(s["cls"], slot, s["gear"][slot])["name"] if s["gear"][slot] else None
    s["gold"] -= net
    s["gear"][slot] = tier
    _clamp_vitals(s)
    tail = f" Hoàn {refund} vàng từ **{old}**." if refund else ""
    out.append(f"Đã mua và trang bị **{g['name']}** ({stat_text(g['stats'])}), -{net} vàng.{tail}")


def _cmd_add(s, args, out):
    stat = {"luk": "luck", "lck": "luck"}.get(args[0], args[0]) if args else None
    if stat not in cfg.STAT_POINT_VALUE:
        out.append("Dùng: `add <atk|def|dex|luck|hp|mp> [số điểm]`, ví dụ `add atk 2`.")
        return
    n = int(args[1]) if len(args) > 1 and args[1].isdigit() else 1
    if n < 1:
        n = 1
    if s["points"] < n:
        out.append(f"Bạn chỉ có {s['points']} điểm kỹ năng.")
        return
    s["points"] -= n
    s["alloc"][stat] += n
    gain = n * cfg.STAT_POINT_VALUE[stat]
    now = stats(s)[STAT_KEY.get(stat, stat)]
    out.append(f"Cộng {n} điểm vào **{STAT_LABEL[stat]}**: +{gain}, hiện là **{now}**. Còn {s['points']} điểm.")


def _cmd_upgrade(s, args, out):
    if not args or not args[0].isdigit() or not 1 <= int(args[0]) <= NUM_SKILLS:
        out.append(f"Dùng: `upgrade <1-{NUM_SKILLS}>` để nâng kỹ năng ({cfg.SKILL_UPGRADE_COST} điểm mỗi lần).")
        return
    i = int(args[0]) - 1
    info = skill_info(s, i)
    if not info["unlocked"]:
        out.append(f"**{info['name']}** mở ở cấp {info['req']}.")
    elif info["up"] >= cfg.SKILL_MAX_UPGRADE:
        out.append(f"**{info['name']}** đã nâng tối đa ({cfg.SKILL_MAX_UPGRADE} lần).")
    elif s["points"] < cfg.SKILL_UPGRADE_COST:
        out.append(f"Nâng kỹ năng cần {cfg.SKILL_UPGRADE_COST} điểm, bạn có {s['points']}.")
    else:
        s["points"] -= cfg.SKILL_UPGRADE_COST
        s["skill_up"][i] += 1
        info = skill_info(s, i)
        out.append(f"**{info['name']}** lên bậc {info['up']}: {info['desc']}. Còn {s['points']} điểm.")


def _area_list(s):
    rows = []
    for i, a in enumerate(AREAS):
        if i > s["unlocked_area"]:
            rows.append(f"{i + 1}. ??? (chưa mở, hạ boss khu {i} để mở)")
            continue
        diffs = " · ".join(f"{j + 1}={DIFFS[j]['name']}" for j in range(s["diff_unlocked"][i]))
        here = "  <-- đang ở đây" if i == s["area"] else ""
        rows.append(f"{i + 1}. {a['name']} [{diffs}]{here}")
    return "```\n" + "\n".join(rows) + "\n```"


def _cmd_area(s, args, out):
    if not args:
        out.append(f"Bạn đang ở **{area_label(s)}**.\n{_area_list(s)}\nĐổi bằng `rpg area <khu> <độ khó>`, ví dụ `rpg area 1 2`.")
        return
    if not all(a.isdigit() for a in args[:2]):
        out.append("Dùng: `rpg area <khu> <độ khó>`, ví dụ `rpg area 2 1`.")
        return
    n = int(args[0])
    if not 1 <= n <= len(AREAS):
        out.append(f"Chỉ có {len(AREAS)} khu vực (1 đến {len(AREAS)}).")
        return
    if n - 1 > s["unlocked_area"]:
        out.append(f"Khu {n} chưa mở. Hạ boss khu {n - 1} trước.")
        return
    i = n - 1
    if len(args) > 1:
        d = int(args[1])
        if not 1 <= d <= len(DIFFS):
            out.append(f"Độ khó từ 1 đến {len(DIFFS)}: " + ", ".join(f"{j + 1}={DIFFS[j]['name']}" for j in range(len(DIFFS))) + ".")
            return
        if d > s["diff_unlocked"][i]:
            out.append(f"Độ khó {DIFFS[d - 1]['name']} của {AREAS[i]['name']} chưa mở. Hạ boss ở độ khó {DIFFS[d - 2]['name']} trước.")
            return
        diff = d - 1
    else:
        diff = min(s["diff"], s["diff_unlocked"][i] - 1)
    s["area"], s["diff"] = i, diff
    out.append(f"Bạn đến **{area_label(s)}**.")


HELP = "\n".join([
    "**Lệnh ngoài trận** (gõ có hoặc không có `rpg`)",
    "```",
    "hunt                săn quái ngẫu nhiên",
    "boss                thách đấu boss của khu đang ở",
    "area [khu] [độ khó] xem hoặc đổi nơi farm, ví dụ: area 2 1",
    "shop                xem cửa hàng",
    "buy <mã> [sl]       mua đồ, ví dụ: buy w1, buy hp 3",
    "use <vp>            dùng vật phẩm (hp mp atk def)",
    "rest                nghỉ ở quán trọ, hồi đầy HP và mana (tốn vàng)",
    "add <chỉ số> [n]    cộng điểm: atk def dex luck (+1) hoặc hp mp (+10)",
    "upgrade <1-3>       nâng kỹ năng (2 điểm mỗi lần)",
    "reset               xóa nhân vật và chơi lại",
    "slot                đổi hoặc xóa slot lưu (tiến trình tự lưu theo từng slot)",
    "```",
    "**Lệnh trong trận**",
    "```",
    "atk                 tấn công thường",
    "skill [1-3]         dùng kỹ năng (tốn mana, kỹ năng 2 mở ở cấp 10, kỹ năng 3 ở cấp 20)",
    "item hp|mp          dùng bình máu hoặc bình mana, không mất lượt",
    "esc                 trốn khỏi trận, tỉ lệ thành công tăng theo Luck",
    "```",
    "Thuốc ATK và DEF phải dùng ngoài trận, có hiệu lực 3 trận tiếp theo.",
    f"Cứ {cfg.FIGHTS_PER_BREAK} trận (hunt hoặc boss) phải nghỉ. Chết sẽ bị khóa hunt và boss một lúc.",
])


def _class_intro():
    rows = ["```"]
    for i, (k, c) in enumerate(CLASSES.items(), 1):
        rows.append(f"{i}. {k.ljust(10)} {c['label']}: HP {c['hp']} · MP {c['mp']} · ATK {c['atk']} · DEF {c['def']} · DEX {c['dex']} · LUCK {c['luck']}")
        sk = c["skills"][0]
        rows.append(f"   {c['blurb']} Skill đầu: {sk['name']} ({sk['cost']} mana).")
    rows.append("```")
    return "\n".join(rows)


def greeting(s):
    if s["setup"] == "name":
        return ["**rpg.exe** · Chào mừng đến Vương quốc Aldenmere. Bạn tên là gì, lữ khách?"]
    if s["setup"] == "class":
        return [f"Chào mừng trở lại **{s['name']}**. Hãy chọn class:\n{_class_intro()}"]
    tail = ("Trận đánh đang diễn ra. " + _battle_prompt(s)) if s["battle"] else "Gõ `rpg hunt` để tiếp tục."
    pts = f" Bạn có **{s['points']} điểm kỹ năng** chưa dùng (`add`, `upgrade`)." if s["points"] else ""
    return [f"Chào mừng trở lại, **{s['name']}**. Bạn đang ở **{area_label(s)}**. {tail}{pts}"]


# ---------- bộ phân tích lệnh ----------
def exec_command(s, raw):
    out = []
    text = str(raw or "").strip()

    if s["setup"] == "name":
        name = text[4:].strip() if text.lower().startswith("rpg ") else text
        name = name[:16].strip()
        if not name:
            return ["Bạn tên là gì, lữ khách?"]
        s["name"], s["setup"] = name, "class"
        return [f"Chào **{name}**. Hãy chọn class bằng cách gõ tên hoặc số:\n{_class_intro()}"]
    if s["setup"] == "class":
        t = text.lower()
        t = t[4:].strip() if t.startswith("rpg ") else t
        keys = list(CLASSES)
        k = t if t in keys else (keys[int(t) - 1] if t.isdigit() and 1 <= int(t) <= len(keys) else None)
        if not k:
            return ["Chưa có class đó. Gõ `knight`, `priestess` hoặc `archer` (hoặc 1, 2, 3)."]
        s["cls"], s["setup"] = k, None
        st = stats(s)
        s["hp"], s["mp"] = st["max_hp"], st["max_mp"]
        return [f"Bạn là **{CLASSES[k]['label']}**. Hành trang: 30 vàng, 3 bình máu, 1 bình mana.",
                "Gõ `rpg hunt` để săn quái, `rpg shop` để mua đồ, `rpg help` để xem mọi lệnh."]

    t = text.lower().split()
    if t and t[0] == "rpg":
        t = t[1:]
    if not t:
        return ["Gõ `rpg help` để xem danh sách lệnh."]
    alias = {"h": "hunt", "a": "atk", "attack": "atk", "s": "skill", "i": "item", "b": "boss", "?": "help",
             "flee": "esc", "run": "esc", "up": "upgrade"}
    cmd, args = alias.get(t[0], t[0]), t[1:]

    if cmd != "reset":
        s["confirm_reset"] = False
    if cmd == "help":
        return [HELP]
    if cmd == "slot":
        return ["Lệnh `slot` mở màn hình chọn slot, chỉ có khi chơi bằng giao diện."]
    if cmd in ("inv", "profile", "stats", "inventory", "bag", "p"):
        return ["Thông tin nhân vật và túi đồ đã hiện ở thanh bên trái."]
    if cmd == "reset":
        if (args and args[0] == "confirm") or s["confirm_reset"]:
            s.clear()
            s.update(new_game())
            return ["Đã xóa nhân vật. Bạn tên là gì, lữ khách?"]
        s["confirm_reset"] = True
        return ["Thao tác này xóa toàn bộ tiến trình. Gõ `reset` thêm lần nữa để xác nhận."]

    if s["battle"]:
        if cmd == "atk":
            _cmd_atk(s, out)
        elif cmd == "skill":
            _cmd_skill(s, args, out)
        elif cmd == "esc":
            _cmd_esc(s, out)
        elif cmd in ("item", "use"):
            if not args:
                out.append("Dùng: `item hp` hoặc `item mp`.")
            elif args[0] in ("atk", "def"):
                out.append("Thuốc tăng chỉ số phải dùng ngoài trận đấu. Dùng `use atk` hoặc `use def` trước khi `hunt`.")
            elif _use_item(s, args[0], out):  # bình máu/mana không tốn lượt
                out.append(_status_line(s))
                out.append(_battle_prompt(s))
        else:
            out.append("Bạn đang trong trận. Dùng `atk`, `skill`, `item hp|mp` hoặc `esc`.")
        return out

    if cmd in ("hunt", "boss"):
        if lock_remaining(s) > 0:
            out.append(_blocked_text(s))
        else:
            _start_battle(s, out, cmd == "boss")
    elif cmd == "area":
        _cmd_area(s, args, out)
    elif cmd == "shop":
        _cmd_shop(s, out)
    elif cmd == "buy":
        _cmd_buy(s, args, out)
    elif cmd == "rest":
        _cmd_rest(s, out)
    elif cmd == "add":
        _cmd_add(s, args, out)
    elif cmd == "upgrade":
        _cmd_upgrade(s, args, out)
    elif cmd in ("use", "item"):
        if not args:
            out.append("Dùng: `use hp`, `use mp`, `use atk`, `use def`.")
        else:
            _use_item(s, args[0], out)
    elif cmd in ("atk", "skill"):
        out.append("Bạn chưa ở trong trận. Gõ `rpg hunt` để tìm quái.")
    elif cmd == "esc":
        out.append("Không có trận nào để trốn.")
    else:
        out.append(f"Không hiểu lệnh `{cmd}`. Gõ `rpg help`.")
    return out
