"""Việc ngoài trận: vật phẩm, nhà nghỉ, cửa hàng (vật phẩm + nâng cấp trang bị), cộng điểm, nâng kỹ năng, khu vực."""
import math

from .. import config as cfg
from . import events
from .state import full_heal
from .stats import (AREAS, DIFFS, GEAR, GEAR_SLOTS, ITEMS, MAX_TIER, STAT_KEY, STAT_LABEL, alive, area_label,
                    clamp_vitals, gear_item, member, party, rest_cost, shop_tier_cap, skill_info, stat_text, stats,
                    upgrade_cost)


# ---------- vật phẩm ----------
def use_item(s, item_id, out):
    """Ngoài trận: bình máu/mana cho người thấp nhất, thuốc ATK/DEF cho cả đội 3 trận."""
    it = ITEMS.get(item_id)
    if not it:
        out.append("Vật phẩm không có.")
        return False
    if item_id == "revive":
        out.append("Cuộn hồi sinh chỉ dùng trong trận. Ngoài trận, nghỉ ở **Nhà nghỉ** là mọi người đứng dậy.")
        return False
    if not s["inv"].get(item_id):
        out.append(f"Bạn hết **{it['name']}**. Mua thêm ở **Cửa hàng**.")
        return False
    if item_id in ("hp", "mp"):
        key = item_id
        mxk = "max_hp" if key == "hp" else "max_mp"
        cands = [m for m in alive(s) if m[key] < stats(s, m)[mxk]]
        if not cands:
            out.append("Mọi người đều đầy " + ("HP." if key == "hp" else "mana."))
            return False
        m = min(cands, key=lambda x: x[key] / max(1, stats(s, x)[mxk]))
        mx = stats(s, m)[mxk]
        real = min(math.floor(mx * 0.4), mx - m[key])
        m[key] += real
        out.append(f"{m['name']} dùng **{it['name']}**, hồi **{real}** {'HP' if key == 'hp' else 'mana'}.")
        events.emit("potion", tgt=m["cls"], item=item_id, amount=real)
    else:
        if s["pot_buff"][item_id] > 0:
            out.append(f"**{it['name']}** đang có hiệu lực (còn {s['pot_buff'][item_id]} trận).")
            return False
        s["pot_buff"][item_id] = 3
        out.append(f"Dùng **{it['name']}**: {it['desc']} tiếp theo.")
        events.emit("potion", tgt=s["main"], item=item_id)
    s["inv"][item_id] -= 1
    return True


# ---------- nhà nghỉ ----------
def rest(s, out):
    """Nghỉ ở nhà nghỉ: hồi đầy cả đội và bắt đầu hành trình mới (sự kiện, báo động, hiệu ứng chờ đều làm mới)."""
    from .explore import reset_journey
    cost = rest_cost(s)
    members = party(s)
    if all(not m["ko"] and m["hp"] >= stats(s, m)["max_hp"] and m["mp"] >= stats(s, m)["max_mp"] for m in members):
        reset_journey(s)
        out.append("Cả đội ghé nhà nghỉ uống chén trà (không tốn vàng). Hành trình mới bắt đầu.")
        return True
    if s["gold"] < cost:
        out.append(f"Nghỉ ở nhà nghỉ tốn **{cost} vàng**, bạn chỉ có {s['gold']}.")
        return False
    s["gold"] -= cost
    for m in members:
        full_heal(s, m)
    reset_journey(s)
    out.append(f"Cả đội nghỉ ở nhà nghỉ (-{cost} vàng). HP và mana đã đầy, ai gục cũng đã đứng dậy. Hành trình mới bắt đầu.")
    events.emit("rest")
    return True


# ---------- cửa hàng ----------
def item_rows(s):
    return [{"id": k, "name": it["name"], "desc": it["desc"], "price": it["price"], "have": s["inv"].get(k, 0),
             "can": s["gold"] >= it["price"]} for k, it in ITEMS.items()]


def gear_rows(s, m):
    """Ba ô trang bị của thành viên m: món hiện tại, món kế tiếp, giá nâng, trạng thái.

    state: "max" đã tối đa, "locked" bậc kế chưa mở (hạ boss để mở), "poor" thiếu vàng, "ok" nâng được.
    """
    cap = shop_tier_cap(s)
    rows = []
    for slot in GEAR_SLOTS:
        t = m["gear"][slot]
        cur = gear_item(m["cls"], slot, t) if t else None
        nxt = gear_item(m["cls"], slot, t + 1) if t < MAX_TIER else None
        cost = upgrade_cost(m, slot)
        if nxt is None:
            state = "max"
        elif t + 1 > cap:
            state = "locked"
        else:
            state = "ok" if s["gold"] >= cost else "poor"
        rows.append({"slot": slot, "slot_name": GEAR[slot]["slot"], "tier": t,
                     "cur": cur["name"] if cur else "Chưa có", "cur_stats": stat_text(cur["stats"]) if cur else "",
                     "next": nxt["name"] if nxt else None, "next_stats": stat_text(nxt["stats"]) if nxt else "",
                     "cost": cost, "state": state})
    return rows


def shop_text(s):
    lines = [f"**Cửa hàng** · Bạn có **{s['gold']} vàng**."]
    for r in item_rows(s):
        lines.append(f"`{r['id']}` {r['name']}: {r['price']}g (có {r['have']})")
    for m in party(s):
        for r in gear_rows(s, m):
            if r["next"]:
                lines.append(f"{m['name']} · {r['slot_name']}: {r['cur']} -> {r['next']} ({r['cost']}g, {r['state']})")
    return "\n".join(lines)


def buy(s, item, n, out):
    if item not in ITEMS:
        out.append("Cửa hàng chỉ bán vật phẩm. Trang bị thì bấm **Nâng cấp**.")
        return False
    n = max(1, min(99, n))
    cost = ITEMS[item]["price"] * n
    if s["gold"] < cost:
        out.append(f"Cần **{cost} vàng**, bạn có {s['gold']}.")
        return False
    s["gold"] -= cost
    s["inv"][item] = s["inv"].get(item, 0) + n
    out.append(f"Đã mua {n} **{ITEMS[item]['name']}** (-{cost} vàng).")
    return True


def upgrade_gear(s, cls, slot, out):
    m = member(s, cls)
    if m is None or cls not in s["party"]:
        out.append("Chỉ nâng cấp đồ cho thành viên đang trong đội.")
        return False
    if slot not in GEAR_SLOTS:
        out.append("Ô trang bị không hợp lệ.")
        return False
    t = m["gear"][slot]
    if t >= MAX_TIER:
        out.append(f"{GEAR[slot]['slot']} của {m['name']} đã ở bậc cao nhất.")
        return False
    if t + 1 > shop_tier_cap(s):
        out.append("Bậc kế tiếp chưa mở. Hạ boss để mở thêm.")
        return False
    cost = upgrade_cost(m, slot)
    if s["gold"] < cost:
        out.append(f"Nâng cấp cần **{cost} vàng**, bạn có {s['gold']}.")
        return False
    s["gold"] -= cost
    m["gear"][slot] = t + 1
    g = gear_item(m["cls"], slot, t + 1)
    clamp_vitals(s, m)
    out.append(f"{m['name']} nâng {GEAR[slot]['slot'].lower()} lên **{g['name']}** ({stat_text(g['stats'])}), -{cost} vàng.")
    return True


# ---------- điểm kỹ năng ----------
def add_points(s, cls, stat, n, out):
    m = member(s, cls)
    stat = {"luk": "luck", "lck": "luck"}.get(stat, stat)
    if m is None:
        out.append("Không có thành viên này.")
        return False
    if stat not in cfg.STAT_POINT_VALUE:
        out.append("Chỉ số không hợp lệ.")
        return False
    if n < 1:
        out.append("Số điểm phải từ 1 trở lên.")
        return False
    if m["points"] < n:
        out.append(f"{m['name']} chỉ có {m['points']} điểm kỹ năng.")
        return False
    m["points"] -= n
    m["alloc"][stat] += n
    gain = n * cfg.STAT_POINT_VALUE[stat]
    if stat in ("hp", "mp") and not m["ko"]:
        m[stat] += gain
    now = stats(s, m)[STAT_KEY.get(stat, stat)]
    out.append(f"{m['name']} cộng {n} điểm vào **{STAT_LABEL[stat]}**: +{gain}, hiện là **{now}**. Còn {m['points']} điểm.")
    return True


def upgrade_skill(s, cls, i, out):
    m = member(s, cls)
    if m is None or not 0 <= i < len(m["skill_up"]):
        out.append("Không có kỹ năng này.")
        return False
    info = skill_info(s, i, m)
    if not info["unlocked"]:
        out.append(f"**{info['name']}** mở ở cấp {info['req']}.")
    elif info["up"] >= cfg.SKILL_MAX_UPGRADE:
        out.append(f"**{info['name']}** đã nâng tối đa ({cfg.SKILL_MAX_UPGRADE} lần).")
    elif m["points"] < cfg.SKILL_UPGRADE_COST:
        out.append(f"Nâng kỹ năng cần {cfg.SKILL_UPGRADE_COST} điểm, {m['name']} có {m['points']}.")
    else:
        m["points"] -= cfg.SKILL_UPGRADE_COST
        m["skill_up"][i] += 1
        info = skill_info(s, i, m)
        out.append(f"**{info['name']}** của {m['name']} lên bậc {info['up']}: {info['desc']}. Còn {m['points']} điểm.")
        return True
    return False


# ---------- khu vực ----------
def area_options(s):
    out = []
    for i, a in enumerate(AREAS):
        unlocked = i <= s["unlocked_area"]
        out.append({"index": i, "name": a["name"], "unlocked": unlocked, "auto": s["boss_clear"][i],
                    "diffs": [(d["name"], unlocked and j < s["diff_unlocked"][i]) for j, d in enumerate(DIFFS)]})
    return out


def set_area(s, n, d, out):
    if not 1 <= n <= len(AREAS):
        out.append(f"Chỉ có {len(AREAS)} khu vực.")
        return False
    if n - 1 > s["unlocked_area"]:
        out.append(f"Khu {n} chưa mở. Hạ boss khu {n - 1} trước.")
        return False
    i = n - 1
    if d is not None:
        if not 1 <= d <= len(DIFFS):
            out.append(f"Độ khó từ 1 đến {len(DIFFS)}.")
            return False
        if d > s["diff_unlocked"][i]:
            out.append(f"Độ khó {DIFFS[d - 1]['name']} của {AREAS[i]['name']} chưa mở. Hạ boss ở độ khó {DIFFS[d - 2]['name']} trước.")
            return False
        diff = d - 1
    else:
        diff = min(s["diff"], s["diff_unlocked"][i] - 1)
    s["area"], s["diff"] = i, diff
    s["fork"], s["event"] = None, None
    s["journey"]["alarm"] = 0
    out.append(f"Cả đội đến **{area_label(s)}**.")
    return True

