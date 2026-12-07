"""Bộ phân tích lệnh. Nút bấm, bot sim.py và test đều gọi exec_command(state, "lệnh").

Lệnh (có hoặc không có chữ rpg ở đầu). <ai> là class của thành viên (knight, priestess, archer, mage),
bỏ trống thì là nhân vật chính.
  tạo nhân vật:  <tên>, rồi knight | priestess | archer | 1-3
  ngoài trận:    go (đi tiếp, mở ngã ba), path <1-3> (chọn hướng), choose <ai|skip> (giải sự kiện),
                 hunt (đánh quái ngay, dùng cho test), boss, area <khu> [độ khó], buy <vật phẩm> [sl], gear <ai> <w|a|b>, use <hp|mp|atk|def>, rest,
                 add [ai] <chỉ số> [n], upgrade [ai] <1-3>, party join|leave <ai>, party swap <ra> <vào>, shop, help
  trong trận:    atk [quái], skill <1-3> [quái], item <hp|mp|revive> [ai], esc, auto, target <quái>
Quái đánh số từ 0 theo thứ tự xuất hiện.
"""
from . import ai, combat, explore, party as party_mod, town
from .state import full_heal, new_member
from .stats import CLASSES, area_label, fmt_time, lock_remaining

ALIAS = {"h": "hunt", "g": "go", "next": "go", "a": "atk", "attack": "atk", "s": "skill", "i": "item", "b": "boss", "?": "help",
         "flee": "esc", "run": "esc", "up": "upgrade"}

HELP = "\n".join([
    "**Cách chơi**",
    "**Đi tiếp** tới ngã ba 3 hướng: Dấu chân quái (hay đánh nhau), Đường mòn (cân bằng), Ánh sáng lạ (hay gặp sự kiện).",
    "Chọn hướng rồi tung **D20**: gặp quái, sự kiện, rương hoặc chỗ nghỉ chân. Tung ra 1 là bị phục kích.",
    "**Sự kiện**: chọn ai trong đội ra tay, tung D20 + điểm cộng của người đó so với DC. Tung 20 luôn thành công, 1 luôn hỏng.",
    "Mỗi hành trình (tới lần ghé **Nhà nghỉ** kế tiếp) mỗi khu chỉ có 2 loại sự kiện, gặp lại được.",
    "**Đánh boss** để mở khu, độ khó và Tự động đánh. Đội có đủ 3 ô từ đầu, chiêu mộ ở Nhà nghỉ.",
    "Mỗi vòng, ai DEX cao đi trước. Tới lượt ai thì bấm hành động cho người đó. Bấm vào quái trên khung cảnh để chọn mục tiêu.",
    "Sát thương **vật lý** trừ thẳng DEF (ít nhất 5% ATK). Sát thương **phép** giảm theo RES: mỗi điểm RES giảm 1%.",
    "Boss **lấy đà** trước khi tung đòn diện rộng: lượt đó hãy khiêu khích, tăng DEF hoặc hồi máu trước.",
    "Người gục nằm tới hết trận (trừ khi dùng **Cuộn hồi sinh**). **Nhà nghỉ** hồi đầy và cho mọi người đứng dậy.",
    "Mỗi trận cộng 1 phút vào thanh mệt, đồng hồ tự chạy về 0. Đủ 5 trận khi đồng hồ chưa hết thì phải nghỉ.",
    "Trốn thoát: tỉ lệ = DEX trung bình của đội (boss giảm một nửa).",
])


def _blocked_text(s):
    left = fmt_time(lock_remaining(s))
    if s["lock_reason"] == "death":
        return f"Cả đội đang hồi phục bên lửa trại, còn **{left}** nữa. Vẫn mua đồ, nâng cấp, cộng điểm được."
    return f"Cả đội đang nghỉ lấy sức, còn **{left}** nữa mới đánh được."


def class_intro():
    rows = ["```"]
    for i, (k, c) in enumerate((k, c) for k, c in CLASSES.items() if not c.get("unlock")):
        rows.append(f"{i + 1}. {c['label']}: HP {c['hp']} · MP {c['mp']} · ATK {c['atk']} · DEF {c['def']} · RES {c['res']} · DEX {c['dex']}")
        rows.append(f"   {c['blurb']}")
    rows.append("```")
    return "\n".join(rows)


def greeting(s):
    if s["setup"] == "name":
        return ["**rpg.exe** · Chào mừng đến Vương quốc Aldenmere. Hãy tạo nhân vật của bạn."]
    if s["setup"] == "class":
        return [f"Chào mừng trở lại **{s['name']}**. Hãy chọn class."]
    tail = "Trận đánh đang diễn ra." if s["battle"] else (
        "Một sự kiện đang chờ bạn quyết định." if s.get("event") else "Bấm **Đi tiếp** để lên đường.")
    pts = sum(m["points"] for m in s["roster"].values() if m["cls"] in s["party"])
    extra = f" Đội còn **{pts} điểm kỹ năng** chưa dùng." if pts else ""
    return [f"Chào mừng trở lại, **{s['name']}**. Đội đang ở **{area_label(s)}**. {tail}{extra}"]


def _int(args, i, default=None):
    return int(args[i]) if len(args) > i and args[i].isdigit() else default


def _who(s, args):
    """Tách class thành viên ở đầu args (nếu có). Trả về (class, args còn lại)."""
    if args and args[0] in CLASSES:
        return args[0], args[1:]
    return s["main"], args


def exec_command(s, raw):
    out = []
    text = str(raw or "").strip()

    if s["setup"] == "name":
        name = text[4:].strip() if text.lower().startswith("rpg ") else text
        name = name[:16].strip()
        if not name:
            return ["Bạn tên là gì, lữ khách?"]
        s["name"], s["setup"] = name, "class"
        return [f"Chào **{name}**. Hãy chọn class:\n{class_intro()}"]
    if s["setup"] == "class":
        t = text.lower()
        t = t[4:].strip() if t.startswith("rpg ") else t
        keys = [k for k, c in CLASSES.items() if not c.get("unlock")]
        k = t if t in keys else (keys[int(t) - 1] if t.isdigit() and 1 <= int(t) <= len(keys) else None)
        if not k:
            return ["Chưa có class đó. Chọn " + ", ".join(keys) + "."]
        m = new_member(k, s["name"])
        s["roster"] = {k: m}
        s["party"], s["main"], s["setup"] = [k], k, None
        full_heal(s, m)
        return [f"Bạn là **{CLASSES[k]['label']}**. Hành trang: 30 vàng, 3 bình máu, 1 bình mana.",
                "Ghé **Nhà nghỉ** chiêu mộ đồng đội (đủ 3 ô ngay từ đầu), rồi bấm **Đi tiếp** để lên đường."]

    t = text.lower().split()
    if t and t[0] == "rpg":
        t = t[1:]
    if not t:
        return ["Chưa có lệnh."]
    cmd, args = ALIAS.get(t[0], t[0]), t[1:]

    if cmd == "help":
        return [HELP]
    if cmd == "shop":
        return [town.shop_text(s)]
    if cmd == "reset":  # chỉ dùng trong test; giao diện xóa nhân vật qua màn hình slot
        if args and args[0] == "confirm":
            from .state import new_game
            s.clear()
            s.update(new_game())
            return ["Đã xóa nhân vật."]
        return ["Dùng `reset confirm` để xóa nhân vật."]
    if cmd == "add":
        who, rest_ = _who(s, args)
        if not rest_:
            out.append("Dùng: add [thành viên] <chỉ số> [số điểm].")
        else:
            town.add_points(s, who, rest_[0], _int(rest_, 1, 1), out)
        return out
    if cmd == "upgrade":
        who, rest_ = _who(s, args)
        n = _int(rest_, 0)
        if n is None:
            out.append("Dùng: upgrade [thành viên] <1-3>.")
        else:
            town.upgrade_skill(s, who, n - 1, out)
        return out

    if s["battle"]:
        return _battle_command(s, cmd, args, out)

    if cmd == "choose":
        explore.resolve_event(s, args[0] if args else "", out)
        return out
    if cmd in ("hunt", "boss", "go", "path") and s.get("event"):
        out.append("Hãy quyết định sự kiện đang chờ trước (hoặc bỏ qua).")
        return out
    if cmd in ("hunt", "boss", "go", "path") and lock_remaining(s) > 0:
        out.append(_blocked_text(s))
        return out
    if cmd in ("hunt", "boss"):
        combat.start_battle(s, out, cmd == "boss")
    elif cmd == "go":
        if s.get("fork"):
            out.append("Cả đội đang đứng ở ngã ba, hãy chọn hướng.")
        else:
            explore.open_fork(s, out)
    elif cmd == "path":
        explore.take_path(s, _int(args, 0, 0), out)
    elif cmd == "area":
        if not args:
            out.append(f"Đội đang ở **{area_label(s)}**.")
        elif not all(a.isdigit() for a in args[:2]):
            out.append("Dùng: area <khu> <độ khó>.")
        else:
            town.set_area(s, int(args[0]), _int(args, 1), out)
    elif cmd == "buy":
        if not args:
            out.append("Dùng: buy <vật phẩm> [số lượng].")
        else:
            town.buy(s, args[0], _int(args, 1, 1), out)
    elif cmd == "gear":
        who, rest_ = _who(s, args)
        if not rest_:
            out.append("Dùng: gear <thành viên> <w|a|b>.")
        else:
            town.upgrade_gear(s, who, rest_[0], out)
    elif cmd == "rest":
        town.rest(s, out)
    elif cmd == "party":
        sub = args[0] if args else ""
        if sub == "join" and len(args) > 1:
            party_mod.join(s, args[1], out)
        elif sub == "leave" and len(args) > 1:
            party_mod.leave(s, args[1], out)
        elif sub == "swap" and len(args) > 2:
            party_mod.swap(s, args[1], args[2], out)
        else:
            out.append("Dùng: party join|leave <class> hoặc party swap <ra> <vào>.")
    elif cmd in ("use", "item"):
        if not args:
            out.append("Chọn vật phẩm.")
        else:
            town.use_item(s, args[0], out)
    elif cmd in ("atk", "skill", "auto", "target"):
        out.append("Đội chưa ở trong trận.")
    elif cmd == "esc":
        out.append("Không có trận nào để trốn.")
    else:
        out.append(f"Không hiểu lệnh `{cmd}`.")
    return out


def auto_allowed(s):
    b = s["battle"]
    return bool(b) and s["boss_clear"][b["area"]]


def _battle_command(s, cmd, args, out):
    if combat.current_hero(s) is None:
        out.append("Chưa tới lượt của đội.")
        return out
    if cmd == "auto":
        if not auto_allowed(s):
            out.append("Tự động đánh mở khi hạ boss khu này.")
            return out
        c = ai.choose(s)
        sub = c.split()
        cmd, args = sub[0], sub[1:]
    if cmd == "atk":
        combat.attack(s, out, _int(args, 0))
    elif cmd == "skill":
        n = _int(args, 0, 1) if not args or args[0].isdigit() else None
        if n is None:
            out.append("Dùng: skill 1 đến skill 3.")
        else:
            combat.use_skill(s, n - 1, out, _int(args, 1))
    elif cmd == "esc":
        combat.flee(s, out)
    elif cmd in ("item", "use"):
        if not args:
            out.append("Chọn bình máu, bình mana hoặc cuộn hồi sinh.")
        else:
            combat.use_battle_item(s, args[0], out, args[1] if len(args) > 1 else None)
    elif cmd == "target":
        i = _int(args, 0)
        if i is not None and i in combat.active_enemies(s["battle"]):
            s["battle"]["target"] = i
    else:
        out.append("Đội đang trong trận.")
    return out

