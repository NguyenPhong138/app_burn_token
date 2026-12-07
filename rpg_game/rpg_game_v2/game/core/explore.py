"""Đi tiếp: ngã ba 3 hướng, tung D20 theo loại đường, sự kiện D20 theo class, hiệu ứng chờ trận kế tiếp.

Luồng:
  go            mở ngã ba: 3 hướng, mỗi hướng một loại đường (s["fork"])
  path <1-3>    chọn hướng -> tung 1D20 -> đánh quái / phục kích / sự kiện / rương / nghỉ chân
  choose <ai>   giải sự kiện đang chờ (s["event"]) bằng phương án của class <ai>; "choose skip" để bỏ qua

Hành trình (s["journey"]) kéo dài tới lần ghé nhà nghỉ kế tiếp (hoặc khi cả đội gục):
  events  mỗi khu chọn sẵn 2 loại sự kiện, lặp lại được trong hành trình
  alarm   mức báo động (0-3)     check/adv  thưởng phạt cho lần kiểm tra sự kiện kế tiếp
  opening "first"/"ambush" cho trận kế tiếp     next  buff/debuff/độc chờ trận kế tiếp
"""
import math

from .. import config as cfg
from . import combat, dice, events
from .stats import AREAS, CLASSES, DIFFS, ITEMS, STAT_LABEL, alive, lock_remaining, member, party, stats


def new_journey():
    return {"events": {}, "alarm": 0, "check": 0, "adv": 0, "opening": None, "next": []}


def reset_journey(s):
    s["journey"] = new_journey()
    s["fork"] = None
    s["event"] = None


def d20():
    return dice.rng.randint(1, 20)


def gold_unit(s):
    """Vàng trung bình một con quái của khu hiện tại, đã nhân độ khó."""
    mons = AREAS[s["area"]]["monsters"]
    avg = sum(m["gold"] for m in mons) / len(mons)
    return max(1, round(avg * DIFFS[s["diff"]]["reward"]))


# ---------- ngã ba ----------
def open_fork(s, out):
    kinds = list(cfg.PATHS)
    while True:
        fork = [dice.rng.choice(kinds) for _ in cfg.FORK_DIRS]
        if len(set(fork)) > 1:
            break
    s["fork"] = fork
    out.append("Cả đội tới một ngã ba. " + " · ".join(
        f"**{d}**: {cfg.PATHS[k]['label']}" for d, k in zip(cfg.FORK_DIRS, fork)) + ".")
    events.emit("fork", paths=fork)


def _outcome(s, kind, roll):
    if roll <= 1 + s["journey"]["alarm"]:
        return "ambush"
    for top, res in cfg.PATHS[kind]["table"]:
        if roll <= top:
            return res
    return "fight"


def take_path(s, n, out):
    fork = s.get("fork")
    if not fork:
        out.append("Chưa tới ngã ba. Bấm **Đi tiếp**.")
        return False
    if not 1 <= n <= len(fork):
        out.append("Chọn hướng 1 đến 3.")
        return False
    kind = fork[n - 1]
    s["fork"] = None
    roll = d20()
    res = _outcome(s, kind, roll)
    out.append(f"Đi hướng **{cfg.FORK_DIRS[n - 1]}** ({cfg.PATHS[kind]['label']}). Tung D20: **{roll}** · "
               f"{cfg.OUTCOME_LABEL[res]}.")
    events.emit("dice", roll=roll, label=cfg.OUTCOME_LABEL[res], ok=res in ("loot", "camp", "event"),
                bad=res == "ambush")
    events.emit("path", dir=n - 1)
    if res in ("fight", "ambush"):
        combat.start_battle(s, out, False, opening="ambush" if res == "ambush" else None)
    elif res == "event":
        _start_event(s, out)
    elif res == "loot":
        _loot(s, out)
    else:
        _camp(s, out)
    return True


def _loot(s, out):
    g = gold_unit(s) * cfg.LOOT_GOLD
    item = dice.rng.choices(list(cfg.DROP_WEIGHTS), weights=list(cfg.DROP_WEIGHTS.values()))[0]
    s["gold"] += g
    s["inv"][item] += 1
    out.append(f"Tìm thấy một rương: **{g} vàng** và **{ITEMS[item]['name']}**.")
    events.emit("chest", gold=g, item=item)
    combat.add_fatigue(s, cfg.FATIGUE_PER_STEP, out)


def _camp(s, out):
    parts = []
    for m in alive(s):
        st = stats(s, m)
        hp = min(st["max_hp"] - m["hp"], math.floor(st["max_hp"] * cfg.CAMP_HEAL))
        mp = min(st["max_mp"] - m["mp"], math.floor(st["max_mp"] * cfg.CAMP_HEAL))
        m["hp"] += hp
        m["mp"] += mp
        parts.append({"tgt": m["cls"], "hp": hp, "mp": mp})
    _shift_fatigue(s, -cfg.CAMP_REST_SECONDS)
    out.append(f"Một bãi đất yên tĩnh. Cả đội nghỉ chân, hồi {round(cfg.CAMP_HEAL * 100)}% HP và mana.")
    events.emit("camp_rest", heals=parts)


def _shift_fatigue(s, sec):
    sec *= cfg.TIME_SCALE
    if not sec:
        return
    now = dice.clock()
    s["fatigue_until"] = max(now, s.get("fatigue_until", 0.0)) + sec if sec > 0 else max(now, s.get("fatigue_until", 0.0) + sec)


# ---------- sự kiện ----------
def journey_events(s):
    j = s["journey"]
    key = str(s["area"])
    ids = j["events"].get(key)
    if not ids:
        pool = [k for k, e in cfg.EVENTS.items() if e["area"] == s["area"]]
        ids = dice.rng.sample(pool, min(cfg.EVENTS_PER_JOURNEY, len(pool)))
        j["events"][key] = ids
    return ids


def _start_event(s, out):
    eid = dice.rng.choice(journey_events(s))
    ev = cfg.EVENTS[eid]
    s["event"] = {"id": eid}
    out.append(f"**Sự kiện: {ev['title']}.** {ev['scene']}")
    events.emit("event", id=eid)


def event_options(s):
    """Phương án cho sự kiện đang chờ: class có trong đội và còn đứng. Kèm tỉ lệ thành công (%)."""
    cur = s.get("event")
    if not cur:
        return []
    ev = cfg.EVENTS[cur["id"]]
    j = s["journey"]
    rows = []
    for cls in s["party"]:
        o = ev["options"].get(cls)
        m = member(s, cls)
        if not o or m is None:
            continue
        rows.append({"cls": cls, "name": m["name"], "label": CLASSES[cls]["label"], "ko": m["ko"],
                     "bonus": o["bonus"], "extra": j["check"], "dc": o["dc"], "do": o["do"],
                     "chance": success_chance(o["bonus"] + j["check"], o["dc"], j["adv"]),
                     "ok_fx": fx_text(o["ok_fx"]), "fail_fx": fx_text(o["fail_fx"])})
    return rows


def success_chance(bonus, dc, adv=0):
    """Tỉ lệ thành công (%) của 1D20 + bonus >= dc, tung 20 luôn được, tung 1 luôn hỏng; adv>0 lấy cao, <0 lấy thấp."""
    p = sum(1 for r in range(1, 21) if r == 20 or (r != 1 and r + bonus >= dc)) / 20
    if adv > 0:
        p = 1 - (1 - p) ** 2
    elif adv < 0:
        p = p * p
    return round(p * 100)


def resolve_event(s, choice, out):
    cur = s.get("event")
    if not cur:
        out.append("Không có sự kiện nào đang chờ.")
        return False
    ev = cfg.EVENTS[cur["id"]]
    if choice in ("skip", "bo", "0"):
        s["event"] = None
        out.append(f"Cả đội bỏ qua **{ev['title']}** và đi tiếp.")
        events.emit("event_end", ok=None)
        combat.add_fatigue(s, cfg.FATIGUE_PER_STEP, out)
        return True
    o = ev["options"].get(choice)
    m = member(s, choice)
    if not o or m is None or choice not in s["party"]:
        out.append("Đội không có người làm được phương án này.")
        return False
    if m["ko"]:
        out.append(f"{m['name']} đang gục, không làm được.")
        return False
    j = s["journey"]
    rolls = [d20()] if not j["adv"] else [d20(), d20()]
    roll = max(rolls) if j["adv"] > 0 else min(rolls)
    total = roll + o["bonus"] + j["check"]
    ok = roll == 20 or (roll != 1 and total >= o["dc"])
    extra = f" {j['check']:+d}" if j["check"] else ""
    adv_txt = f" ({'lợi thế' if j['adv'] > 0 else 'bất lợi'}: {rolls[0]}/{rolls[1]})" if j["adv"] else ""
    out.append(f"{m['name']} · {o['do']} D20{adv_txt}: **{roll}** + {o['bonus']}{extra} = **{total}** so với DC {o['dc']}"
               f" → **{'thành công' if ok else 'thất bại'}**{' (tung 20!)' if roll == 20 else ' (tung 1!)' if roll == 1 else ''}.")
    events.emit("dice", roll=roll, bonus=o["bonus"] + j["check"], dc=o["dc"], ok=ok, label=m["name"], who=choice,
                rolls=rolls)
    j["check"], j["adv"] = 0, 0
    s["event"] = None
    out.append(o["ok"] if ok else o["fail"])
    fx = list(o["ok_fx"] if ok else o["fail_fx"])
    if roll == 20:
        fx.append(f"gold:{cfg.NAT20_GOLD}")
    elif roll == 1:
        fx.append(f"hp:-{cfg.NAT1_HP}:self")
    fight = apply_effects(s, choice, fx, out)
    events.emit("event_end", ok=ok)
    combat.add_fatigue(s, cfg.FATIGUE_PER_STEP, out)
    if fight and lock_remaining(s) <= 0:
        combat.start_battle(s, out, False, opening=fight)
    elif fight:
        out.append("Cả đội kịp rút lui vì đã quá mệt.")
    return True


def _targets(s, actor, who):
    if who == "self":
        m = member(s, actor)
        return [m] if m and not m["ko"] else []
    al = alive(s)
    if who == "one":
        return [dice.rng.choice(al)] if al else []
    return al


def apply_effects(s, actor, fx, out):
    """Áp dụng danh sách hiệu ứng. Trả về "normal"/"ambush" nếu phải đánh nhau ngay, ngược lại None."""
    j = s["journey"]
    fight = None
    for f in fx:
        p = f.split(":")
        k = p[0]
        if k == "hp":
            pct = int(p[1])
            for m in _targets(s, actor, p[2]):
                mx = stats(s, m)["max_hp"]
                d = max(1, math.floor(mx * abs(pct) / 100))
                if pct < 0:
                    d = min(d, m["hp"] - 1)
                    m["hp"] -= d
                    out.append(f"{m['name']} mất **{d}** HP.")
                    events.emit("ev_hp", tgt=m["cls"], amount=-d, hp=m["hp"], max_hp=mx)
                else:
                    d = min(d, mx - m["hp"])
                    m["hp"] += d
                    out.append(f"{m['name']} hồi **{d}** HP.")
                    events.emit("ev_hp", tgt=m["cls"], amount=d, hp=m["hp"], max_hp=mx)
        elif k == "mp":
            pct = int(p[1])
            for m in _targets(s, actor, p[2]):
                mx = stats(s, m)["max_mp"]
                d = min(m["mp"], max(1, math.floor(mx * abs(pct) / 100)))
                m["mp"] -= d
                out.append(f"{m['name']} mất **{d}** mana.")
                events.emit("ev_mp", tgt=m["cls"], amount=-d)
        elif k == "gold":
            g = gold_unit(s) * int(p[1])
            s["gold"] += g
            out.append(f"Nhận **{g} vàng**.")
            events.emit("ev_gold", tgt=actor, gold=g)
        elif k == "item":
            n = int(p[2])
            s["inv"][p[1]] = s["inv"].get(p[1], 0) + n
            out.append(f"Nhận {n} **{ITEMS[p[1]]['name']}**.")
            events.emit("ev_item", tgt=actor, item=p[1])
        elif k == "lose":
            if s["inv"].get(p[1], 0) > 0:
                s["inv"][p[1]] -= 1
                out.append(f"Mất 1 **{ITEMS[p[1]]['name']}**.")
            else:
                g = min(s["gold"], gold_unit(s))
                s["gold"] -= g
                out.append(f"Mất **{g} vàng**.")
        elif k == "check":
            j["check"] = max(-4, min(4, j["check"] + int(p[1])))
            out.append(f"Lần thử thách kế tiếp: **{int(p[1]):+d}**.")
        elif k in ("adv", "dis"):
            j["adv"] = 1 if k == "adv" else -1
            out.append("Lần thử thách kế tiếp có **lợi thế**." if k == "adv" else "Lần thử thách kế tiếp bị **bất lợi**.")
        elif k in ("first", "ambush"):
            j["opening"] = k
            out.append("Trận kế tiếp: **đội ra tay trước**, quái mất vòng đầu." if k == "first"
                       else "Trận kế tiếp: **bị phục kích**.")
        elif k == "fight":
            fight = "normal"
        elif k == "fight_ambush":
            fight = "ambush"
        elif k == "time":
            sec = int(p[1])
            _shift_fatigue(s, sec)
            out.append("Mất thời gian (thanh mệt +{}s).".format(sec) if sec > 0 else
                       "Tiết kiệm thời gian (thanh mệt {}s).".format(sec))
        elif k == "alarm":
            j["alarm"] = max(0, min(cfg.ALARM_MAX, j["alarm"] + int(p[1])))
            out.append(f"Mức báo động: **{j['alarm']}**.")
            events.emit("alarm", level=j["alarm"])
        elif k in ("buff", "debuff"):
            stat, mul = p[1], float(p[2])
            label = p[4] if len(p) > 4 else ("Phước lành" if k == "buff" else "Suy yếu")
            for m in _targets(s, actor, p[3]):
                j["next"].append({"kind": k, "cls": m["cls"], "stat": stat, "mul": mul, "label": label})
            who = "cả đội" if p[3] == "party" else ("một người" if p[3] == "one" else member(s, actor)["name"])
            out.append(f"Trận kế tiếp: {who} {STAT_LABEL[stat]} x{mul:g} ({label}).")
        elif k == "poison":
            for m in _targets(s, actor, p[1]):
                j["next"].append({"kind": "poison", "cls": m["cls"], "label": "Nhiễm độc nhẹ"})
            out.append("Trận kế tiếp: **Nhiễm độc nhẹ**.")
        elif k == "cure":
            before = len(j["next"])
            j["next"] = [x for x in j["next"] if x["kind"] == "buff"]
            if before != len(j["next"]):
                out.append("Các hiệu ứng xấu đang chờ đã được xóa.")
    return fight


def apply_to_battle(s, out):
    """Gọi khi bắt đầu trận: đổ hiệu ứng chờ (buff, debuff, độc nhẹ) vào trận rồi xóa."""
    j = s.get("journey")
    b = s["battle"]
    if not j or not b:
        return
    for x in j["next"]:
        m = member(s, x["cls"])
        if m is None or m["ko"] or x["cls"] not in s["party"]:
            continue
        if x["kind"] == "poison":
            mx = stats(s, m)["max_hp"]
            b["poison"][x["cls"]] = {"dmg": max(1, math.floor(mx * cfg.LIGHT_POISON)), "turns": 3}
            out.append(f"{m['name']} đang **nhiễm độc nhẹ**.")
        else:
            key = ("ev_" if x["kind"] == "buff" else "evd_") + x["stat"]
            b["buffs"].setdefault(x["cls"], {})[key] = {"stat": x["stat"], "mul": x["mul"],
                                                        "turns": cfg.EVENT_BUFF_TURNS + 1, "label": x["label"]}
            out.append(f"{m['name']}: **{x['label']}** ({STAT_LABEL[x['stat']]} x{x['mul']:g}).")
    j["next"] = []


def fx_text(fx):
    """Mô tả ngắn các hiệu ứng để hiện trong hộp sự kiện."""
    words = []
    for f in fx:
        p = f.split(":")
        k = p[0]
        who = {"self": "", "party": " cả đội", "one": " 1 người"}
        if k == "hp":
            words.append(f"{'+' if int(p[1]) > 0 else ''}{p[1]}% HP{who[p[2]]}")
        elif k == "mp":
            words.append(f"{p[1]}% mana")
        elif k == "gold":
            words.append(f"+vàng x{p[1]}")
        elif k == "item":
            words.append(f"+{p[2]} {ITEMS[p[1]]['name']}")
        elif k == "lose":
            words.append(f"-1 {ITEMS[p[1]]['name']}")
        elif k == "check":
            words.append(f"thử thách kế {int(p[1]):+d}")
        elif k == "adv":
            words.append("thử thách kế lợi thế")
        elif k == "dis":
            words.append("thử thách kế bất lợi")
        elif k == "first":
            words.append("trận tới ra tay trước")
        elif k == "ambush":
            words.append("trận tới bị phục kích")
        elif k == "fight":
            words.append("đánh nhau")
        elif k == "fight_ambush":
            words.append("bị phục kích")
        elif k == "time":
            words.append("tiết kiệm thời gian" if int(p[1]) < 0 else "mất thời gian")
        elif k == "alarm":
            words.append(f"báo động {int(p[1]):+d}")
        elif k in ("buff", "debuff"):
            words.append(f"trận tới {STAT_LABEL[p[1]]} x{float(p[2]):g}{who.get(p[3], '')}")
        elif k == "poison":
            words.append("nhiễm độc nhẹ")
        elif k == "cure":
            words.append("giải hiệu ứng xấu")
    return ", ".join(words) if words else "không có gì"
