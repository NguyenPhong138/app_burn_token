"""Trận đánh nhiều người: đội 1-3 thành viên đấu 1-3 quái (boss đánh một mình).

Lượt: đầu mỗi vòng, mọi người và quái xếp theo DEX hiện tại (cao đi trước, bằng nhau thì phe bạn đi trước).
Mỗi người một lượt. Tới lượt thành viên nào thì engine dừng chờ lệnh (atk, skill, item, esc); quái tự đánh.
Vì xếp lại mỗi vòng nên Cầu Băng (giảm DEX) làm quái đi sau ngay vòng kế tiếp.

battle = {
  enemies: [quái...], boss, area, diff, round, order: [["hero", cls] | ["enemy", i]], turn, turn_started,
  target: chỉ số quái đang chọn, buffs: {cls: {stat: {mul, turns, label}}}, shield: {cls: số}, poison: {cls: {dmg, turns}},
  hot: {cls: {ratio, mp, turns}}
}
Mọi hàm nhận `out` (tin nhắn GM) và gọi events.emit() để giao diện diễn hoạt cảnh.
"""
import math

from .. import config as cfg
from . import dice, events
from .stats import (AREAS, CLASSES, DIFFS, DTYPE_LABEL, ITEMS, STAT_LABEL, TRAIT_LABEL, alive, crit_chance, debuff_mul,
                    dodge_chance, enemy_stats, fmt_time, member, next_exp, party, shop_tier_cap, skill_info,
                    skill_value, stats)


# ---------- công thức sát thương ----------
def damage(atk, dtype, target):
    """Arknights: vật lý = max(5% A, A - DEF); phép = max(5% A, A * (1 - RES/100)). Miễn nhiễm vật lý thì 0."""
    if dtype == "phys" and "phys_immune" in target.get("traits", ()):
        return 0
    if dtype == "arts":
        res = min(cfg.RES_CAP, max(0, target.get("res", 0)))
        d = atk * (1 - res / 100)
    else:
        d = atk - target.get("def", 0)
    return max(1, math.floor(max(atk * cfg.MIN_DAMAGE_RATIO, d)))


# ---------- quái ----------
def make_enemy(area, diff, boss, template=None):
    t = template or (AREAS[area]["boss"] if boss else _pick_monster(area))
    d = DIFFS[diff]
    hp = round(t["hp"] * d["hp"])
    luck = t.get("luck", max(1, t["dex"] // 2))
    return {"name": t["name"], "hp": hp, "max_hp": hp,
            "atk": round(t["atk"] * d["stat"]), "def": round(t["def"] * d["stat"]),
            "res": min(cfg.RES_CAP, t.get("res", 0) + d.get("res", 0)),
            "dex": round(t["dex"] * d["stat"]), "luck": round(luck * d["stat"]),
            "dtype": t.get("dtype", "phys"), "traits": list(t.get("traits", [])), "sprite": t.get("sprite", ""),
            "exp": round(t["exp"] * d.get("exp", d["reward"])), "gold": round(t["gold"] * d["reward"]),
            "boss": boss, "dead": False, "gone": False, "enraged": False, "acts": 0, "charging": None,
            "desperate_done": False, "debuffs": {}, "taunt": None}


def _pick_monster(area):
    mons = AREAS[area]["monsters"]
    return dice.rng.choices(mons, weights=[m.get("weight", 1) for m in mons])[0]


def enemy_count(party_size, alarm=0):
    """Số quái mỗi lần gặp. Mỗi mức báo động chuyển ALARM_ENEMY_SHIFT tỉ trọng từ 1 quái sang 3 quái."""
    w = list(cfg.ENEMY_COUNT_WEIGHTS.get(party_size) or cfg.ENEMY_COUNT_WEIGHTS[max(cfg.ENEMY_COUNT_WEIGHTS)])
    shift = min(w[0], alarm * cfg.ALARM_ENEMY_SHIFT)
    w[0] -= shift
    w[2] += shift
    return dice.rng.choices([1, 2, 3], weights=w)[0]


def enemy_desc(e):
    bits = [f"đánh {DTYPE_LABEL[e['dtype']]}"] + [TRAIT_LABEL[t] for t in e["traits"]]
    if e["boss"]:
        bits.append("đòn diện rộng")
    return ", ".join(bits)


def active(e):
    return not e["dead"] and not e["gone"]


def active_enemies(b):
    return [i for i, e in enumerate(b["enemies"]) if active(e)]


# ---------- lượt ----------
def current_hero(s):
    """Class của thành viên đang tới lượt (chờ lệnh), hoặc None."""
    b = s["battle"]
    if not b or b["turn"] >= len(b["order"]):
        return None
    kind, who = b["order"][b["turn"]]
    return who if kind == "hero" and b["turn_started"] else None


def _new_round(s):
    b = s["battle"]
    b["round"] += 1
    actors = []
    for m in party(s):
        actors.append((stats(s, m)["dex"], 1, ["hero", m["cls"]]))
    for i, e in enumerate(b["enemies"]):
        if active(e):
            actors.append((enemy_stats(e)["dex"], 0, ["enemy", i]))
    actors.sort(key=lambda a: (-a[0], -a[1]))
    if b["round"] == 1 and b.get("opening") == "first":     # đội ra tay trước: quái mất vòng đầu
        actors = [a for a in actors if a[1] == 1]
    elif b["round"] == 1 and b.get("opening") == "ambush":  # bị phục kích: cả bầy quái đi trước
        actors.sort(key=lambda a: a[1])
    b["order"] = [a[2] for a in actors]
    b["turn"] = 0
    b["turn_started"] = False


def advance(s, out):
    """Chạy lượt của quái cho tới khi tới lượt một thành viên (chờ lệnh) hoặc trận kết thúc."""
    guard = 0
    while s["battle"] and guard < 200:
        guard += 1
        b = s["battle"]
        if not active_enemies(b):
            return _win(s, out)
        if not alive(s):
            return _lose(s, out)
        if b["turn"] >= len(b["order"]):
            _new_round(s)
            continue
        kind, who = b["order"][b["turn"]]
        if kind == "enemy":
            if active(b["enemies"][who]):
                _enemy_turn(s, who, out)
            b["turn"] += 1
            continue
        m = member(s, who)
        if m is None or m["ko"] or who not in s["party"]:
            b["turn"] += 1
            continue
        if not b["turn_started"]:
            b["turn_started"] = True
            _start_hero_turn(s, m, out)
            if m["ko"]:
                b["turn"] += 1
                b["turn_started"] = False
                continue
        if b["target"] not in active_enemies(b):
            b["target"] = active_enemies(b)[0]
        return


def _end_hero_turn(s, out):
    b = s["battle"]
    b["turn"] += 1
    b["turn_started"] = False
    _check_enrage(s, out)
    advance(s, out)


def _start_hero_turn(s, m, out):
    """Đầu lượt của thành viên: hiệu ứng hết hạn, hồi máu theo lượt, độc ngấm."""
    b, cls = s["battle"], m["cls"]
    for k in list(b["buffs"].get(cls, {})):
        f = b["buffs"][cls][k]
        f["turns"] -= 1
        if f["turns"] <= 0:
            del b["buffs"][cls][k]
            out.append(f"Hiệu ứng **{f['label']}** của {m['name']} đã hết.")
    st = stats(s, m)
    h = b["hot"].get(cls)
    if h:
        heal = min(st["max_hp"] - m["hp"], max(1, math.floor(st["max_hp"] * h["ratio"])))
        mp = min(st["max_mp"] - m["mp"], h["mp"])
        m["hp"] += max(0, heal)
        m["mp"] += max(0, mp)
        h["turns"] -= 1
        if h["turns"] <= 0:
            del b["hot"][cls]
        if heal > 0 or mp > 0:
            events.emit("hot", tgt=cls, amount=max(0, heal), mp=max(0, mp), hp=m["hp"], max_hp=st["max_hp"])
    p = b["poison"].get(cls)
    if p:
        m["hp"] = max(0, m["hp"] - p["dmg"])
        p["turns"] -= 1
        out.append(f"Độc ngấm, {m['name']} mất **{p['dmg']}** HP.")
        events.emit("dot", tgt=cls, dmg=p["dmg"], hp=m["hp"], max_hp=st["max_hp"])
        if p["turns"] <= 0:
            del b["poison"][cls]
        if m["hp"] <= 0:
            _knock_out(s, m, out)


def _knock_out(s, m, out):
    b, cls = s["battle"], m["cls"]
    m["hp"], m["ko"] = 0, True
    for d in ("buffs", "shield", "poison", "hot"):
        b[d].pop(cls, None)
    for e in b["enemies"]:
        if e["taunt"] and e["taunt"]["by"] == cls:
            e["taunt"] = None
    out.append(f"**{m['name']} gục ngã!**")
    events.emit("ko", tgt=cls)


def _hurt_hero(s, m, d, out):
    """Trừ máu thành viên, khiên ảo đỡ trước. Trả về số máu thật sự mất."""
    b = s["battle"]
    sh = b["shield"].get(m["cls"], 0)
    absorbed = min(sh, d)
    if absorbed:
        b["shield"][m["cls"]] = sh - absorbed
        if b["shield"][m["cls"]] <= 0:
            del b["shield"][m["cls"]]
    real = d - absorbed
    m["hp"] = max(0, m["hp"] - real)
    return real, absorbed


# ---------- lượt của quái ----------
def _enemy_turn(s, i, out):
    b = s["battle"]
    e = b["enemies"][i]
    e["acts"] += 1
    if "fleeting" in e["traits"] and e["acts"] > cfg.FLEETING_TURNS:
        e["gone"] = True
        out.append(f"**{e['name']}** tan biến vào hư không.")
        events.emit("vanish", tgt=i)
        return
    if "regen" in e["traits"] and e["hp"] < e["max_hp"]:
        heal = min(e["max_hp"] - e["hp"], max(1, math.floor(e["max_hp"] * cfg.REGEN_RATIO)))
        e["hp"] += heal
        out.append(f"**{e['name']}** liền vết thương, hồi **{heal}** HP.")
        events.emit("regen", tgt=i, amount=heal, hp=e["hp"], max_hp=e["max_hp"])
    if e["boss"]:
        if e["charging"]:
            mult = cfg.BOSS_DESPERATE_MULT if e["charging"] == "desperate" else cfg.BOSS_AOE_MULT
            e["charging"] = None
            _enemy_aoe(s, i, mult, out)
        elif not e["desperate_done"] and e["hp"] <= e["max_hp"] * cfg.BOSS_DESPERATE_AT:
            e["desperate_done"] = True
            e["charging"] = "desperate"
            out.append(f"**{e['name']} gầm lên, dồn toàn lực!** Lượt sau sẽ là đòn diện rộng cực mạnh.")
            events.emit("charge", src=i, big=True)
        elif e["acts"] % cfg.BOSS_AOE_EVERY == cfg.BOSS_AOE_EVERY - 1:
            e["charging"] = "aoe"
            out.append(f"**{e['name']} đang lấy đà...** Lượt sau sẽ đánh cả đội.")
            events.emit("charge", src=i, big=False)
        else:
            _enemy_attack(s, i, out)
    else:
        _enemy_attack(s, i, out)
    for k in list(e["debuffs"]):
        e["debuffs"][k]["turns"] -= 1
        if e["debuffs"][k]["turns"] <= 0:
            del e["debuffs"][k]
    if e["taunt"]:
        e["taunt"]["turns"] -= 1
        if e["taunt"]["turns"] <= 0:
            e["taunt"] = None


def _pick_target(s, e):
    t = e["taunt"]
    if t:
        m = member(s, t["by"])
        if m and not m["ko"] and t["by"] in s["party"]:
            return m
    return dice.rng.choice(alive(s))


def _enemy_attack(s, i, out):
    b = s["battle"]
    e = b["enemies"][i]
    es = enemy_stats(e)
    m = _pick_target(s, e)
    st = stats(s, m)
    src, tgt = ["enemy", i], ["hero", m["cls"]]
    if dice.chance(dodge_chance(st["dex"])):
        out.append(f"**{e['name']}** tấn công {m['name']} nhưng bị né.")
        events.emit("attack", src=src, tgt=tgt, move="atk", dtype=e["dtype"], dmg=0, crit=False, miss=True,
                    hp=m["hp"], max_hp=st["max_hp"])
        return
    d, crit = damage(es["atk"], e["dtype"], st), False
    if dice.chance(crit_chance(es["luck"])):
        crit, d = True, math.floor(d * cfg.CRIT_MULT)
    real, absorbed = _hurt_hero(s, m, d, out)
    shield_txt = f", khiên ảo đỡ {absorbed}" if absorbed else ""
    out.append(f"**{e['name']}** đánh {m['name']}{' (chí mạng)' if crit else ''}: **-{real}** HP "
               f"({DTYPE_LABEL[e['dtype']]}{shield_txt}).")
    events.emit("attack", src=src, tgt=tgt, move="atk", dtype=e["dtype"], dmg=real, absorbed=absorbed, crit=crit,
                miss=False, hp=m["hp"], max_hp=st["max_hp"])
    if m["hp"] <= 0:
        _knock_out(s, m, out)
    else:
        if "poison" in e["traits"] and m["cls"] not in b["poison"]:
            b["poison"][m["cls"]] = {"dmg": max(1, math.floor(es["atk"] * cfg.POISON_RATIO)), "turns": cfg.POISON_TURNS}
            out.append(f"{m['name']} bị **trúng độc** ({cfg.POISON_TURNS} lượt).")
        _monster_debuff(s, e, m, out)


def _monster_debuff(s, e, m, out):
    """Quái có đặc tính fear/haunt/daze: đòn thường trúng gắn hiệu ứng xấu (nếu người đó chưa bị)."""
    mine = s["battle"]["buffs"].setdefault(m["cls"], {})
    for t in e["traits"]:
        d = cfg.MONSTER_DEBUFFS.get(t)
        key = "mon_" + t
        if d and key not in mine:
            mine[key] = {"stat": d["stat"], "mul": d["mul"], "turns": cfg.MONSTER_DEBUFF_TURNS + 1, "label": d["label"]}
            out.append(f"{m['name']} bị **{d['label']}**: {STAT_LABEL[d['stat']]} giảm {round((1 - d['mul']) * 100)}% trong "
                       f"{cfg.MONSTER_DEBUFF_TURNS} lượt.")
            events.emit("debuff", tgt=m["cls"], stat=d["stat"], label=d["label"], hero=True)


def _enemy_aoe(s, i, mult, out):
    e = s["battle"]["enemies"][i]
    es = enemy_stats(e)
    atk = math.floor(es["atk"] * mult)
    hits, parts = [], []
    for m in alive(s):
        st = stats(s, m)
        d = damage(atk, e["dtype"], st)
        real, absorbed = _hurt_hero(s, m, d, out)
        hits.append({"tgt": m["cls"], "dmg": real, "absorbed": absorbed, "hp": m["hp"], "max_hp": st["max_hp"]})
        parts.append(f"{m['name']} -{real}")
    out.append(f"**{e['name']} tung đòn diện rộng** ({DTYPE_LABEL[e['dtype']]}): " + ", ".join(parts) + ".")
    events.emit("aoe", src=i, dtype=e["dtype"], hits=hits)
    for m in alive(s):
        if m["hp"] <= 0:
            _knock_out(s, m, out)


def _check_enrage(s, out):
    b = s["battle"]
    if not b:
        return
    for i, e in enumerate(b["enemies"]):
        if active(e) and "enrage" in e["traits"] and not e["enraged"] and e["hp"] <= e["max_hp"] * cfg.ENRAGE_AT:
            e["enraged"] = True
            e["atk"] = math.floor(e["atk"] * cfg.ENRAGE_MULT)
            out.append(f"**{e['name']} nổi điên!** ATK tăng lên {e['atk']}.")
            events.emit("enrage", tgt=i)


# ---------- bắt đầu trận ----------
def start_battle(s, out, boss, opening=None):
    """opening: None, "normal", "first" (quái mất vòng đầu) hoặc "ambush" (quái đi trước).
    Nếu không truyền, dùng mở màn đang chờ của hành trình (do sự kiện để lại)."""
    a, d = s["area"], s["diff"]
    j = s.get("journey") or {}
    if opening in (None, "normal"):
        opening = j.get("opening") if opening is None else None
    if j:
        j["opening"] = None
    s["fork"] = None
    n = 1 if boss else enemy_count(len(alive(s)), j.get("alarm", 0))
    enemies = [make_enemy(a, d, boss) for _ in range(n)]
    k = len(party(s)) - 1
    for e in enemies:  # quái mạnh lên theo số người trong đội
        e["hp"] = e["max_hp"] = round(e["hp"] * (1 + cfg.PARTY_SCALE["boss_hp" if boss else "hp"] * k))
        if boss:
            e["atk"] = round(e["atk"] * (1 + cfg.PARTY_SCALE["boss_atk"] * k))
    s["battle"] = {"enemies": enemies, "boss": boss, "area": a, "diff": d, "round": 0, "order": [], "turn": 0,
                   "turn_started": False, "target": 0, "buffs": {}, "shield": {}, "poison": {}, "hot": {},
                   "opening": opening}
    names = ", ".join(f"**{e['name']}**" for e in enemies)
    if boss:
        out.append(f"{names} chặn đường cả đội. Đây là trận boss! Đặc điểm: {enemy_desc(enemies[0])}.")
    else:
        out.append(f"Gặp {names}!")
        for e in {e["name"]: e for e in enemies}.values():
            if e["traits"] or e["dtype"] == "arts":
                out.append(f"{e['name']}: {enemy_desc(e)}.")
    events.emit("battle_start", boss=boss,
                enemies=[{"name": e["name"], "sprite": e["sprite"], "hp": e["hp"], "max_hp": e["max_hp"], "boss": e["boss"],
                          "dtype": e["dtype"]}
                         for e in enemies], opening=opening)
    if opening == "first":
        out.append("Đội ra tay trước! Quái mất vòng đầu.")
    elif opening == "ambush":
        out.append("**Bị phục kích!** Quái ra tay trước cả vòng đầu.")
    from . import explore   # tránh vòng lặp import
    explore.apply_to_battle(s, out)
    advance(s, out)


# ---------- kết thúc trận ----------
def _decay_pot_buffs(s, out):
    for k in ("atk", "def"):
        if s["pot_buff"][k] > 0:
            s["pot_buff"][k] -= 1
            if s["pot_buff"][k] == 0:
                out.append(f"Hiệu ứng {ITEMS[k]['name']} đã hết.")


def add_exp(s, m, amount, out):
    m["exp"] += amount
    while m["exp"] >= next_exp(m["lv"]):
        m["exp"] -= next_exp(m["lv"])
        m["lv"] += 1
        m["points"] += cfg.POINTS_PER_LEVEL
        if not m["ko"]:
            st = stats(s, m)
            m["hp"], m["mp"] = st["max_hp"], st["max_mp"]
        out.append(f"**{m['name']} lên cấp {m['lv']}!** Nhận +{cfg.POINTS_PER_LEVEL} điểm kỹ năng (đang có {m['points']}).")
        events.emit("levelup", tgt=m["cls"], lv=m["lv"])
        for sk in CLASSES[m["cls"]]["skills"]:
            if sk["req"] == m["lv"]:
                out.append(f"**{m['name']} mở kỹ năng mới: {sk['name']}.**")


def finish_fight(s, out):
    add_fatigue(s, cfg.FATIGUE_PER_FIGHT, out)


def add_fatigue(s, seconds, out):
    """Thanh mệt: mỗi trận cộng FATIGUE_PER_FIGHT giây, bước đi không đánh nhau cộng ít hơn. Đồng hồ tự chạy về 0.
    Khi đồng hồ chạm FIGHTS_PER_BREAK x FATIGUE_PER_FIGHT giây thì phải nghỉ cho tới khi chạy hết."""
    step = seconds * cfg.TIME_SCALE
    if step <= 0:
        return
    now = dice.clock()
    s["fatigue_until"] = max(now, s.get("fatigue_until", 0.0)) + step
    left = s["fatigue_until"] - now
    if left >= cfg.FIGHTS_PER_BREAK * cfg.FATIGUE_PER_FIGHT * cfg.TIME_SCALE - 1e-6:
        s["locked_until"], s["lock_reason"] = s["fatigue_until"], "break"
        out.append(f"Cả đội đã đi quá sức và cần nghỉ **{fmt_time(left)}**.")


def roll_drops(s, n_boss, n_kills, out):
    luck = sum(stats(s, m)["luck"] for m in party(s)) / max(1, len(party(s)))
    p = min(cfg.DROP_CAP, cfg.DROP_BASE + luck * cfg.DROP_PER_LUCK)
    n = n_boss + sum(1 for _ in range(n_kills) if dice.chance(p))
    for _ in range(n):
        item = dice.rng.choices(list(cfg.DROP_WEIGHTS), weights=list(cfg.DROP_WEIGHTS.values()))[0]
        s["inv"][item] += 1
        out.append(f"Rớt vật phẩm: **{ITEMS[item]['name']}**.")
        events.emit("drop", item=item)


def _win(s, out):
    b = s["battle"]
    killed = [e for e in b["enemies"] if e["dead"]]
    exp, gold = sum(e["exp"] for e in killed), sum(e["gold"] for e in killed)
    members = party(s)
    share = math.ceil(exp / max(1, len(members)))
    if killed:
        tail = f", mỗi người **{share} EXP**" if len(members) > 1 else ""
        out.append(f"Thắng trận! Nhận **{exp} EXP**{tail} và **{gold} vàng**.")
    else:
        out.append("Đối thủ đã biến mất. Không nhận được gì.")
    events.emit("win", gold=gold, exp=share)
    s["gold"] += gold
    s["kills"] += len(killed)
    s["battle"] = None
    roll_drops(s, 1 if b["boss"] and killed else 0, len(killed), out)
    _decay_pot_buffs(s, out)
    for m in members:
        add_exp(s, m, share, out)
    if b["boss"] and killed:
        _boss_rewards(s, b["area"], b["diff"], out)
    finish_fight(s, out)


def _boss_rewards(s, a, d, out):
    first = not s["boss_clear"][a]
    s["boss_clear"][a] = True
    s["best_diff"] = max(s["best_diff"], d + 1)
    if a < len(AREAS) - 1 and s["unlocked_area"] < a + 1:
        s["unlocked_area"] = a + 1
        out.append(f"**Khu vực mới mở: {AREAS[a + 1]['name']}.**")
    if d < len(DIFFS) - 1 and s["diff_unlocked"][a] < d + 2:
        s["diff_unlocked"][a] = d + 2
        out.append(f"**Mở độ khó {DIFFS[d + 1]['name']} cho {AREAS[a]['name']}.**")
    if first:
        out.append(f"**Mở Tự động đánh** ở {AREAS[a]['name']}.")
        for k, c in CLASSES.items():
            if c.get("unlock") == f"boss:{a + 1}":
                out.append(f"**Mở class mới: {c['label']}.** Chiêu mộ ở **Nhà nghỉ**.")
    if a == len(AREAS) - 1 and not s["cleared"]:
        s["cleared"] = True
        out.append("**Bạn đã hạ boss cuối của bản này. Cảm ơn bạn đã chơi!**")
    if d >= 1 and d + 1 == s["best_diff"]:
        out.append(f"Cửa hàng mở nâng cấp tới bậc {shop_tier_cap(s)}.")


def _lose(s, out):
    lost = math.floor(s["gold"] * cfg.DEATH_GOLD_LOSS)
    s["gold"] -= lost
    s["deaths"] += 1
    s["battle"] = None
    from . import explore
    explore.reset_journey(s)   # cả đội gục: hành trình kết thúc
    _decay_pot_buffs(s, out)
    for m in party(s):
        st = stats(s, m)
        m["ko"] = False
        m["hp"] = max(1, math.ceil(st["max_hp"] * cfg.LOSE_REVIVE_HP))
    msg = f"Cả đội gục ngã. Mất **{lost} vàng**, mọi người tỉnh dậy bên lửa trại với 30% HP."
    if cfg.DEATH_LOCK_SECONDS * cfg.TIME_SCALE > 0:
        s["locked_until"] = dice.clock() + cfg.DEATH_LOCK_SECONDS * cfg.TIME_SCALE
        s["lock_reason"] = "death"
        msg += f" Cần **{fmt_time(cfg.DEATH_LOCK_SECONDS * cfg.TIME_SCALE)}** để hồi phục."
    out.append(msg)
    events.emit("lose")


# ---------- hành động của thành viên ----------
def _target(s, t):
    b = s["battle"]
    act = active_enemies(b)
    if t is not None and t in act:
        b["target"] = t
    elif b["target"] not in act:
        b["target"] = act[0]
    return b["target"]


def _hit_enemy(s, m, i, atk, dtype, move, out, label=None):
    e = s["battle"]["enemies"][i]
    st = stats(s, m)
    d, crit = damage(atk, dtype, enemy_stats(e)), False
    if d and dice.chance(crit_chance(st["luck"])):
        crit, d = True, math.floor(d * cfg.CRIT_MULT)
    e["hp"] = max(0, e["hp"] - d)
    what = f"dùng **{label}** lên" if label else "tấn công"
    if d == 0:
        out.append(f"{m['name']} {what} **{e['name']}** nhưng nó miễn nhiễm sát thương vật lý!")
    else:
        out.append(f"{m['name']} {what} **{e['name']}**{' (chí mạng)' if crit else ''}, gây **{d}** sát thương {DTYPE_LABEL[dtype]}.")
    events.emit("attack", src=["hero", m["cls"]], tgt=["enemy", i], move=move, dtype=dtype, dmg=d, crit=crit, miss=False,
                immune=d == 0, hp=e["hp"], max_hp=e["max_hp"])
    if e["hp"] <= 0:
        e["dead"] = True
        out.append(f"**{e['name']}** bị hạ gục.")
        events.emit("enemy_down", tgt=i)


def attack(s, out, target=None):
    m = member(s, current_hero(s))
    i = _target(s, target)
    e, st = s["battle"]["enemies"][i], stats(s, m)
    if dice.chance(dodge_chance(enemy_stats(e)["dex"])):
        out.append(f"{m['name']} tấn công **{e['name']}** nhưng nó né được.")
        events.emit("attack", src=["hero", m["cls"]], tgt=["enemy", i], move="atk", dtype=st["atk_type"], dmg=0, crit=False,
                    miss=True, hp=e["hp"], max_hp=e["max_hp"])
    else:
        _hit_enemy(s, m, i, st["atk"], st["atk_type"], "atk", out)
    _end_hero_turn(s, out)


def _lowest(s):
    return min(alive(s), key=lambda x: x["hp"] / max(1, stats(s, x)["max_hp"]))


def use_skill(s, idx, out, target=None):
    """Trả về True nếu đã dùng được (tiêu lượt)."""
    m = member(s, current_hero(s))
    skills = CLASSES[m["cls"]]["skills"]
    if not 0 <= idx < len(skills):
        out.append("Không có kỹ năng này.")
        return False
    info = skill_info(s, idx, m)
    if not info["unlocked"]:
        out.append(f"**{info['name']}** mở ở cấp {info['req']}.")
        return False
    if m["mp"] < info["cost"]:
        out.append(f"Không đủ mana cho **{info['name']}** (cần {info['cost']}, {m['name']} có {m['mp']}).")
        return False
    sk, b, st = skills[idx], s["battle"], stats(s, m)
    v = skill_value(m["cls"], idx, info["up"])
    t = sk["type"]
    src = m["cls"]
    if t == "heal":
        tgts = alive(s) if sk.get("target") == "party" else [_lowest(s)]
        heals = []
        for x in tgts:
            xs = stats(s, x)
            real = min(math.floor(xs["max_hp"] * v), xs["max_hp"] - x["hp"])
            if real > 0:
                heals.append((x, real, xs["max_hp"]))
        if not heals:
            out.append("Mọi người đều đầy máu, chưa cần hồi.")
            return False
        m["mp"] -= sk["cost"]
        for x, real, mx in heals:
            x["hp"] += real
        out.append(f"{m['name']} dùng **{sk['name']}**: " + ", ".join(f"{x['name']} +{r}" for x, r, _ in heals) + " HP.")
        events.emit("heal", src=src, hits=[{"tgt": x["cls"], "amount": r, "hp": x["hp"], "max_hp": mx} for x, r, mx in heals])
    elif t == "hot":
        m["mp"] -= sk["cost"]
        for x in alive(s):
            b["hot"][x["cls"]] = {"ratio": v, "mp": sk["mp"], "turns": sk["turns"]}
        out.append(f"{m['name']} dùng **{sk['name']}**: cả đội hồi máu và mana trong {sk['turns']} lượt.")
        events.emit("buff", src=src, tgts=[x["cls"] for x in alive(s)], stat="hot", label=sk["name"])
    elif t == "buff":
        tgts = alive(s) if sk.get("target") == "party" else [m]
        if all(sk["stat"] in b["buffs"].get(x["cls"], {}) for x in tgts):
            out.append(f"Đang có hiệu ứng tăng {STAT_LABEL[sk['stat']]}, chờ hết rồi dùng tiếp.")
            return False
        m["mp"] -= sk["cost"]
        for x in tgts:
            # +1 vì số lượt bị trừ ở đầu lượt của người nhận
            b["buffs"].setdefault(x["cls"], {})[sk["stat"]] = {"mul": v, "turns": sk["turns"] + 1, "label": sk["name"]}
        out.append(f"{m['name']} dùng **{sk['name']}**: {info['desc'][0].lower() + info['desc'][1:]}.")
        events.emit("buff", src=src, tgts=[x["cls"] for x in tgts], stat=sk["stat"], label=sk["name"])
    elif t == "taunt":
        i = _target(s, target)
        e = b["enemies"][i]
        m["mp"] -= sk["cost"]
        e["taunt"] = {"by": m["cls"], "turns": sk["turns"]}
        b["shield"][m["cls"]] = b["shield"].get(m["cls"], 0) + math.floor(st["max_hp"] * v)
        resm = sk["res_base"] + sk["res_per"] * info["up"]
        b["buffs"].setdefault(m["cls"], {})["res"] = {"mul": resm, "turns": sk["turns"] + 1, "label": sk["name"]}
        out.append(f"{m['name']} dùng **{sk['name']}**: **{e['name']}** chỉ nhắm vào {m['name']} trong {sk['turns']} lượt, "
                   f"khiên ảo {b['shield'][m['cls']]} HP.")
        events.emit("taunt", src=src, tgt=i, shield=b["shield"][m["cls"]])
    else:  # strike
        i = _target(s, target)
        e = b["enemies"][i]
        m["mp"] -= sk["cost"]
        dtype = sk.get("dtype", "phys")
        _hit_enemy(s, m, i, math.floor(st["atk"] * v), dtype, "skill", out, label=sk["name"])
        if sk.get("debuff") and active(e):
            mul = debuff_mul(sk, info["up"])
            for k in sk["debuff"]["stats"]:
                e["debuffs"][k] = {"mul": mul, "turns": sk["debuff"]["turns"]}
            names = ", ".join(STAT_LABEL[k] for k in sk["debuff"]["stats"])
            out.append(f"**{e['name']}** bị giảm {round((1 - mul) * 100)}% {names} trong {sk['debuff']['turns']} lượt.")
            events.emit("debuff", tgt=i, stats=sk["debuff"]["stats"])
    _end_hero_turn(s, out)
    return True


def flee_chance(s):
    b = s["battle"]
    al = alive(s)
    dex = sum(stats(s, m)["dex"] for m in al) / max(1, len(al))
    p = cfg.FLEE_BASE + dex
    if b["boss"]:
        p *= cfg.FLEE_BOSS_MULT
    return round(max(cfg.FLEE_MIN, min(cfg.FLEE_MAX, p)))


def flee(s, out):
    p = flee_chance(s)
    m = member(s, current_hero(s))
    if dice.chance(p):
        out.append(f"Cả đội **trốn thoát** (tỉ lệ {p}%). Không nhận thưởng.")
        events.emit("flee", ok=True)
        s["battle"] = None
        _decay_pot_buffs(s, out)
        finish_fight(s, out)
    else:
        out.append(f"{m['name']} tìm đường thoát nhưng bị chặn lại (tỉ lệ {p}%).")
        events.emit("flee", ok=False)
        _end_hero_turn(s, out)


def use_battle_item(s, item, out, who=None):
    """Bình máu/mana cho người đang tới lượt, cuộn hồi sinh cho đồng đội đã gục. Không mất lượt."""
    it = ITEMS.get(item)
    m = member(s, current_hero(s))
    if not it:
        out.append("Vật phẩm không có.")
        return False
    if item in ("atk", "def"):
        out.append("Thuốc tăng chỉ số phải dùng ngoài trận, trước khi đi săn.")
        return False
    if not s["inv"].get(item):
        out.append(f"Hết **{it['name']}**. Mua thêm ở **Cửa hàng**.")
        return False
    if item == "revive":
        down = [x for x in party(s) if x["ko"] and (who is None or x["cls"] == who)]
        if not down:
            out.append("Không có ai cần hồi sinh.")
            return False
        x = down[0]
        xs = stats(s, x)
        x["ko"], x["hp"] = False, max(1, math.floor(xs["max_hp"] * cfg.REVIVE_HP))
        s["inv"]["revive"] -= 1
        out.append(f"Dùng **{it['name']}**: **{x['name']}** đứng dậy với {x['hp']} HP.")
        events.emit("revive", tgt=x["cls"], hp=x["hp"], max_hp=xs["max_hp"])
        return True
    st = stats(s, m)
    key, mx = ("hp", st["max_hp"]) if item == "hp" else ("mp", st["max_mp"])
    if m[key] >= mx:
        out.append(f"{'HP' if item == 'hp' else 'Mana'} của {m['name']} đã đầy.")
        return False
    real = min(math.floor(mx * 0.4), mx - m[key])
    m[key] += real
    s["inv"][item] -= 1
    out.append(f"{m['name']} dùng **{it['name']}**, hồi **{real}** {'HP' if item == 'hp' else 'mana'}.")
    events.emit("potion", tgt=m["cls"], item=item, amount=real, hp=m["hp"], max_hp=st["max_hp"])
    return True


def status_line(s):
    b = s["battle"]
    if not b:
        return ""
    en = " · ".join(f"{e['name']} {e['hp']}/{e['max_hp']}" for e in b["enemies"] if active(e))
    return f"Quái: {en}"
