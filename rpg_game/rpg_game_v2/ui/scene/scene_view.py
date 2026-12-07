"""Khung cảnh pixel nhìn từ trên xuống: bản đồ khu vực, cả đội, tối đa 3 quái, hoạt cảnh trận đánh và lửa trại.

Cách dùng (từ cửa sổ chính):
  scene.on_target = hàm(i)           gọi khi người chơi bấm vào quái số i
  scene.sync(state)                  đồng bộ đội hình, khu vực, quái, lượt hiện tại theo state
  scene.walk(on_done)                cả đội đi bộ một đoạn (bấm Đánh boss)
  scene.play(events, on_done)        diễn danh sách sự kiện engine trả về (game.core.events)
  scene.set_camp(giây còn lại)       hiện lửa trại khi cả đội đang hồi phục (0 = tắt)
  scene.busy                         True khi đang diễn, giao diện nên khóa nút

Đi tiếp: sự kiện "fork" vẽ ngã ba 3 nhánh (biển báo theo loại đường), "dice" hiện con D20 lăn rồi dừng,
"path" cho cả đội đi theo nhánh đã chọn rồi chuyển cảnh, "chest"/"camp_rest"/"ev_*" là kết quả bước đi và sự kiện.
"""
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from game import config as cfg
from game import core
from . import assets
from . import qt_images as QI
from . import sprites as SP

VIEW_W, VIEW_H = cfg.SCENE_TILES[0] * 16, cfg.SCENE_TILES[1] * 16
MAP_W = 64                   # bản đồ rộng 64 ô, cuộn vòng lặp
_PATH_TOP = SP.path_rows(cfg.SCENE_TILES[1])[0]
GROUND_Y = (_PATH_TOP + 2) * 16 + 6   # chân người đứng đầu đội (giữa đường đi 4 hàng ô)
LEAD_SCREEN_X = 104          # người đứng đầu luôn ở cột này trên màn hình, camera đi theo
ENEMY_GAP = 132              # khoảng cách từ người đứng đầu tới quái đầu tiên
WALK_SPEED = 60              # px mỗi giây (độ phân giải gốc)
HERO_SLOTS = [(0, 0), (-30, -14), (-30, 14)]       # đội hình: người đứng đầu, hai người phía sau
ENEMY_SLOTS = [(0, 0), (30, -14), (30, 14)]
CAMP_OFFSET = 56                                    # lửa trại cách người đứng đầu
CAMP_SLOTS = [(-30, 2), (0, -18), (30, 2)]          # quanh lửa trại
BOSS_BIG = 44                # ảnh boss cao từ ngần này trở lên thì không phóng thêm 1.5 lần
FORK_AHEAD = 44              # ngã ba bắt đầu cách người đứng đầu
FORK_ENDS = [(84, -44), (96, 0), (84, 44)]          # điểm cuối 3 nhánh (dx, dy) so với chỗ rẽ
PATH_ICON = {"beast": "#d06040", "trail": "#c8b070", "light": "#a080ff"}
HERO_POSE_STEP = {"attack": 0.1, "skill": 0.16}     # giây mỗi khung khi đánh / dùng kỹ năng

TEXT_COLORS = {"phys": "#ffffff", "arts": "#d0a0ff", "heal": "#7ee08a", "mp": "#7ab8ff", "gold": "#f0c840",
               "miss": "#b0b8b8", "bad": "#ff6a5a", "buff": "#f0d070", "poison": "#b0e060", "debuff": "#7ad0ff"}


class _Step:
    """Một bước của dòng thời gian: chạy `dur` giây, gọi update(p) với p từ 0 đến 1."""

    def __init__(self, dur, start=None, update=None, end=None):
        self.dur, self.start, self.update, self.end = max(0.0, dur), start, update, end
        self.t = 0.0
        self.started = False


def _actor(**kw):
    a = {"ox": 0.0, "oy": 0.0, "dx": 0.0, "dy": 0.0, "facing": "right", "frame": 0, "walking": False,
         "flash_until": 0.0, "tint": None, "tint_until": 0.0, "alpha": 1.0, "hp": 1.0, "hp_show": 1.0, "ko": False}
    a.update(kw)
    return a


class SceneView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(VIEW_W * 2, VIEW_H * 2)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.on_target = None
        self.tile_kind = None
        self.map_img = None
        self.lead_x = float(LEAD_SCREEN_X)   # vị trí người đứng đầu trên bản đồ (px gốc)
        self.cam_x = 0.0
        self.heroes = {}                     # class -> actor
        self.order = []                      # thứ tự đội hình
        self.enemies = []                    # actor hoặc None (quái đã chết/biến mất)
        self.boss = False
        self.active = None                   # class đang tới lượt
        self.target = None                   # chỉ số quái đang chọn
        self.camp_left = 0
        self.fork = None                     # [loại đường x3] khi đội đứng ở ngã ba
        self.fork_alpha = 0.0
        self.dice = None                     # con D20 đang hiện: roll, t0, dur, ok, text
        self.fade = 0.0                      # màn đen chuyển cảnh 0..1
        self.chest = None                    # rương đang hiện: t0
        self.texts = []
        self.bubble = False
        self.shake_until = 0.0
        self.steps = []
        self.busy = False
        self._last = time.monotonic()
        self._clock = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(33)

    # ---------- đồng bộ theo state ----------
    def sync(self, s):
        kind = cfg.AREAS[s["area"]].get("tile", "forest")
        if kind != self.tile_kind:
            self.tile_kind = kind
            self.map_img = QI.render_map(kind, MAP_W, cfg.SCENE_TILES[1], seed=s["area"] + 1)
        self.order = list(s.get("party") or [])
        self.fork = list(s["fork"]) if s.get("fork") else None
        self.fork_alpha = 1.0 if self.fork else 0.0
        self.fade = 0.0
        old = self.heroes
        self.heroes = {}
        b = s.get("battle")
        for n, cls in enumerate(self.order):
            m = s["roster"][cls]
            a = old.get(cls) or _actor()
            ox, oy = HERO_SLOTS[min(n, 2)]
            a.update(ox=ox, oy=oy, dx=0.0, dy=0.0, alpha=1.0, ko=m["ko"], walking=False, frame=0)
            a["facing"] = "right"
            a["hp"] = a["hp_show"] = m["hp"] / max(1, core.stats(s, m)["max_hp"])
            self.heroes[cls] = a
        if b:
            self.boss = b["boss"]
            ens = []
            for i, e in enumerate(b["enemies"]):
                if not core.combat.active(e):
                    ens.append(None)
                    continue
                prev = self.enemies[i] if i < len(self.enemies) and self.enemies[i] and self.enemies[i].get("name") == e["name"] else None
                a = prev or self._enemy_actor(i, e["sprite"], e["name"], b["boss"])
                a.update(alpha=1.0, dx=0.0, dy=0.0, enraged=e["enraged"], charging=bool(e["charging"]),
                         taunted=bool(e["taunt"]), dtype=e["dtype"])
                a["hp"] = a["hp_show"] = e["hp"] / max(1, e["max_hp"])
                ens.append(a)
            self.enemies = ens
            self.active = core.combat.current_hero(s)
            self.target = b["target"]
        else:
            self.enemies, self.active, self.target = [], None, None
        self.update()

    def _enemy_actor(self, i, sprite, name, boss):
        ox, oy = (8, 0) if boss else ENEMY_SLOTS[min(i, 2)]
        a = _actor(ox=ox, oy=oy, facing="left", alpha=0.0, sprite=sprite or "goblin", name=name, boss=boss,
                   enraged=False, charging=False, taunted=False, dtype="phys", appear_until=0.0, cast_until=0.0)
        a["poses"] = assets.boss_poses(a["sprite"])
        return a

    def set_camp(self, seconds_left):
        self.camp_left = max(0, int(seconds_left))

    # ---------- vị trí ----------
    def _hero_pos(self, cls):
        a = self.heroes[cls]
        if self.camp_left and not self.enemies:
            n = self.order.index(cls) if cls in self.order else 0
            cx, cy = CAMP_SLOTS[min(n, 2)]
            return self.lead_x + CAMP_OFFSET + cx + a["dx"], GROUND_Y + cy + a["dy"]
        return self.lead_x + a["ox"] + a["dx"], GROUND_Y + a["oy"] + a["dy"]

    def _enemy_pos(self, a):
        return self.lead_x + ENEMY_GAP + a["ox"] + a["dx"], GROUND_Y + a["oy"] + a["dy"]

    def _scale(self):
        """Phóng theo bội số nguyên để giữ nét pixel; khung quá nhỏ (dưới 2 lần) thì phóng lẻ cho vừa thay vì tụt về 1 lần."""
        k = min(self.width() / VIEW_W, self.height() / VIEW_H)
        return int(k) if k >= 2 else max(1.0, k)

    def _origin(self):
        sc = self._scale()
        return sc, (self.width() - VIEW_W * sc) // 2, (self.height() - VIEW_H * sc) // 2

    # ---------- bấm chọn mục tiêu ----------
    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or not self.on_target:
            return
        sc, ox, oy = self._origin()
        pos = e.position()
        best = None
        for i, a in enumerate(self.enemies):
            if a is None:
                continue
            x, y = self._enemy_pos(a)
            _, img = self._image(a, "enemy", i)
            ps = self._ps(a, "enemy", sc, img)
            w, h = img.width() * ps, img.height() * ps
            r = QRectF(ox + (x - self.cam_x) * sc - w / 2, oy + y * sc - h, w, h)
            if r.contains(pos):
                best = i
        if best is not None:
            self.on_target(best)

    # ---------- dòng thời gian ----------
    def _push(self, *steps):
        self.steps.extend(steps)
        self.busy = True

    def _wait(self, dur):
        return _Step(dur)

    def _call(self, fn):
        return _Step(0, start=fn)

    def walk(self, on_done=None, seconds=None):
        seconds = cfg.WALK_SECONDS if seconds is None else seconds
        box = {}

        def start():
            box["x0"] = self.lead_x
            self.enemies = []
            for a in self.heroes.values():
                a["walking"], a["facing"] = True, "right"

        def upd(p):
            self.lead_x = box["x0"] + WALK_SPEED * seconds * p

        def end():
            for a in self.heroes.values():
                a["walking"], a["frame"] = False, 0

        self._push(_Step(seconds, start, upd, end))
        if on_done:
            self._push(self._call(on_done))

    def play(self, events, on_done=None):
        for ev in events:
            fn = getattr(self, "_ev_" + ev["kind"], None)
            if fn:
                fn(ev)
        self._push(self._call(self._settle))
        if on_done:
            self._push(self._call(on_done))

    def _settle(self):
        for a in list(self.heroes.values()) + [a for a in self.enemies if a]:
            a["dx"] = a["dy"] = 0.0

    # ---------- tra cứu ----------
    def _get(self, ref):
        """ref là ["hero", cls] hoặc ["enemy", i] (hoặc chỉ cls / i)."""
        if isinstance(ref, (list, tuple)):
            kind, who = ref
        else:
            kind, who = ("enemy", ref) if isinstance(ref, int) else ("hero", ref)
        if kind == "hero":
            return self.heroes.get(who), "hero", who
        a = self.enemies[who] if 0 <= who < len(self.enemies) else None
        return a, "enemy", who

    def _xy(self, a, kind, who):
        return self._hero_pos(who) if kind == "hero" else self._enemy_pos(a)

    # ---------- hiệu ứng nhỏ ----------
    def _float(self, ref, text, color, big=False, dy=0):
        a, kind, who = self._get(ref)
        if a is None:
            return
        x, y = self._xy(a, kind, who)
        self.texts.append({"text": text, "color": TEXT_COLORS.get(color, color), "x": x, "y": y - 40 + dy,
                           "t0": self._clock, "dur": 1.0, "big": big})

    def _flash(self, a, tint="white", dur=0.14):
        if a is None:
            return
        if tint == "white":
            a["flash_until"] = self._clock + dur
        else:
            a["tint"], a["tint_until"] = tint, self._clock + dur

    def _shake(self, dur=0.3):
        self.shake_until = max(self.shake_until, self._clock + dur)

    def _lunge(self, ref, dist, on_hit, dur=0.12):
        box = {}

        def start():
            box["a"] = self._get(ref)[0]

        def out(p):
            if box.get("a"):
                box["a"]["dx"] = dist * math.sin(p * math.pi / 2)

        def back(p):
            if box.get("a"):
                box["a"]["dx"] = dist * (1 - p)

        return [_Step(dur, start=start, update=out, end=on_hit), _Step(dur, update=back), self._wait(0.14)]

    def _pose(self, cls, pose):
        """Bước bật động tác cho nhân vật (attack/skill): các khung chạy lần lượt rồi giữ khung cuối tới hết."""
        def go():
            a = self.heroes.get(cls)
            seq = assets.hero_pose(cls, pose)
            if a is not None and seq:
                a["pose"], a["pose_t0"] = pose, self._clock
                a["pose_until"] = self._clock + HERO_POSE_STEP.get(pose, 0.12) * len(seq) + 0.25
        return self._call(go)

    def _set_hp(self, ref, hp, mx):
        a = self._get(ref)[0]
        if a is not None:
            a["hp"] = hp / max(1, mx)

    # ---------- từng loại sự kiện ----------
    def _ev_battle_start(self, ev):
        def show_bubble():
            self.bubble = True

        def appear():
            self.bubble = False
            self.boss = ev.get("boss", False)
            self.enemies = []
            for i, e in enumerate(ev["enemies"]):
                a = self._enemy_actor(i, e["sprite"], e["name"], e["boss"])
                a["hp"] = a["hp_show"] = e["hp"] / max(1, e["max_hp"])
                a["dtype"] = e.get("dtype", "phys")
                a["appear_until"] = self._clock + 1.0
                self.enemies.append(a)
            if self.boss:
                self._shake(0.45)

        def fade(p):
            for a in self.enemies:
                if a:
                    a["alpha"] = p
                    a["dy"] = -10 * (1 - p)

        self._push(self._call(show_bubble), self._wait(0.35), _Step(0.35, start=appear, update=fade), self._wait(0.15))

    def _ev_attack(self, ev):
        hero_src = ev["src"][0] == "hero"
        dist = (18 if ev.get("move") == "skill" else 15) * (1 if hero_src else -1)
        steps = []
        if hero_src:
            pose = "skill" if ev.get("move") == "skill" else "attack"
            steps.append(self._pose(ev["src"][1], pose))
            if assets.hero_pose(ev["src"][1], pose):
                steps.append(self._wait(HERO_POSE_STEP[pose] * (2 if pose == "attack" else 2.5)))  # vung tay trước khi trúng
        if ev.get("move") == "skill" and not (hero_src and assets.hero_pose(ev["src"][1], "skill")):
            steps.append(_Step(0.16, start=lambda: self._flash(self._get(ev["src"])[0], "#f0d070", 0.16)))

        def hit():
            tgt = ev["tgt"]
            a = self._get(tgt)[0]
            if a is None:
                return
            if ev.get("miss"):
                self._float(tgt, "Trượt", "miss")
                return
            if ev.get("immune"):
                self._float(tgt, "Miễn nhiễm", "miss")
                return
            self._flash(a)
            self._set_hp(tgt, ev["hp"], ev["max_hp"])
            txt = f"{ev['dmg']}!" if ev.get("crit") else str(ev["dmg"])
            if ev.get("absorbed"):
                self._float(tgt, f"khiên -{ev['absorbed']}", "debuff", dy=-9)
            self._float(tgt, txt, "bad" if tgt[0] == "hero" else ev.get("dtype", "phys"), big=bool(ev.get("crit")))
            if ev.get("crit"):
                self._shake(0.2)

        if not hero_src:
            def set_attack_pose():
                e = self._get(ev["src"])[0]
                if e:
                    e["pose"], e["pose_until"] = "attack", self._clock + 0.45
            steps.append(self._call(set_attack_pose))
        steps += self._lunge(ev["src"], dist, hit)
        self._push(*steps)

    def _ev_charge(self, ev):
        def go():
            a = self._get(["enemy", ev["src"]])[0]
            if a:
                a["charging"] = True
                self._float(["enemy", ev["src"]], "Dồn lực!" if ev.get("big") else "Lấy đà...", "buff", big=ev.get("big"))
        self._push(self._call(go), self._wait(0.5))

    def _ev_aoe(self, ev):
        a0 = self._get(["enemy", ev["src"]])[0]
        if a0:
            self._push(self._call(lambda: a0.update(cast_until=self._clock + 0.9, pose="ultimate",
                                                     pose_until=self._clock + 0.9)))

        def hit():
            a = self._get(["enemy", ev["src"]])[0]
            if a:
                a["charging"] = False
            self._shake(0.45)
            for h in ev["hits"]:
                ref = ["hero", h["tgt"]]
                self._flash(self._get(ref)[0])
                self._set_hp(ref, h["hp"], h["max_hp"])
                self._float(ref, str(h["dmg"]), "bad", big=True)
        self._push(*self._lunge(["enemy", ev["src"]], -26, hit, dur=0.2), self._wait(0.3))

    def _cast(self, src):
        """Nhân vật dùng kỹ năng hỗ trợ: diễn động tác skill (nếu có hình) trước hiệu ứng."""
        if src in self.heroes and assets.hero_pose(src, "skill"):
            self._push(self._pose(src, "skill"), self._wait(HERO_POSE_STEP["skill"] * 3))

    def _ev_heal(self, ev):
        self._cast(ev.get("src"))

        def go():
            for h in ev["hits"]:
                ref = ["hero", h["tgt"]]
                self._flash(self._get(ref)[0], "#7ee08a", 0.35)
                self._set_hp(ref, h["hp"], h["max_hp"])
                self._float(ref, f"+{h['amount']}", "heal")
        self._push(self._call(go), self._wait(0.45))

    def _ev_buff(self, ev):
        self._cast(ev.get("src"))

        def go():
            label = {"hot": "Hồi theo lượt"}.get(ev["stat"], f"{ev['stat'].upper()}↑")
            for cls in ev["tgts"]:
                self._flash(self.heroes.get(cls), "#f0d070", 0.4)
                self._float(["hero", cls], label, "buff")
        self._push(self._call(go), self._wait(0.45))

    def _ev_taunt(self, ev):
        self._cast(ev.get("src"))

        def go():
            e = self._get(["enemy", ev["tgt"]])[0]
            if e:
                e["taunted"] = True
            self._flash(self.heroes.get(ev["src"]), "#7ab8ff", 0.5)
            self._float(["hero", ev["src"]], f"Khiên {ev['shield']}", "debuff")
            self._float(["enemy", ev["tgt"]], "Bị khiêu khích", "buff")
        self._push(*self._lunge(["hero", ev["src"]], 9, go), self._wait(0.2))

    def _ev_debuff(self, ev):
        if ev.get("hero"):   # quái gây hiệu ứng xấu lên thành viên
            def bad():
                self._flash(self.heroes.get(ev["tgt"]), "#9060c0", 0.4)
                self._float(["hero", ev["tgt"]], ev.get("label", "↓"), "debuff", dy=-9)
            self._push(self._call(bad), self._wait(0.3))
            return

        def go():
            e = self._get(["enemy", ev["tgt"]])[0]
            self._flash(e, "#7ad0ff", 0.4)
            self._float(["enemy", ev["tgt"]], " ".join(f"{k.upper()}↓" for k in ev["stats"]), "debuff", dy=-9)
        self._push(self._call(go), self._wait(0.35))

    def _ev_hot(self, ev):
        def go():
            ref = ["hero", ev["tgt"]]
            self._set_hp(ref, ev["hp"], ev["max_hp"])
            self._float(ref, f"+{ev['amount']}", "heal")
        self._push(self._call(go), self._wait(0.25))

    def _ev_dot(self, ev):
        def go():
            ref = ["hero", ev["tgt"]]
            self._flash(self.heroes.get(ev["tgt"]), "#90c040", 0.25)
            self._set_hp(ref, ev["hp"], ev["max_hp"])
            self._float(ref, f"-{ev['dmg']}", "poison", dy=8)
        self._push(self._call(go), self._wait(0.3))

    def _ev_regen(self, ev):
        def go():
            ref = ["enemy", ev["tgt"]]
            self._flash(self._get(ref)[0], "#7ee08a", 0.3)
            self._set_hp(ref, ev["hp"], ev["max_hp"])
            self._float(ref, f"+{ev['amount']}", "heal")
        self._push(self._call(go), self._wait(0.3))

    def _ev_enrage(self, ev):
        def go():
            e = self._get(["enemy", ev["tgt"]])[0]
            if e:
                e["enraged"] = True
                self._shake(0.4)
                self._float(["enemy", ev["tgt"]], "NỔI ĐIÊN!", "bad", big=True, dy=-6)
        self._push(self._call(go), self._wait(0.5))

    def _fade_enemy(self, i, dur=0.45):
        def fade(p):
            a = self._get(["enemy", i])[0]
            if a:
                a["alpha"] = 1 - p

        def end():
            if 0 <= i < len(self.enemies):
                self.enemies[i] = None
        return _Step(dur, update=fade, end=end)

    def _ev_enemy_down(self, ev):
        self._push(self._fade_enemy(ev["tgt"]))

    def _ev_vanish(self, ev):
        self._push(self._call(lambda: self._float(["enemy", ev["tgt"]], "tan biến", "miss")), self._fade_enemy(ev["tgt"], 0.7))

    def _ev_ko(self, ev):
        def go():
            a = self.heroes.get(ev["tgt"])
            if a:
                a["ko"], a["hp"] = True, 0.0
                self._float(["hero", ev["tgt"]], "Gục!", "bad", big=True)
        self._push(self._call(go), self._wait(0.4))

    def _ev_revive(self, ev):
        def go():
            a = self.heroes.get(ev["tgt"])
            if a:
                a["ko"] = False
                self._flash(a, "#f0e070", 0.6)
                self._set_hp(["hero", ev["tgt"]], ev["hp"], ev["max_hp"])
                self._float(["hero", ev["tgt"]], "Hồi sinh!", "gold", big=True)
        self._push(self._call(go), self._wait(0.5))

    def _ev_potion(self, ev):
        def go():
            ref = ["hero", ev["tgt"]] if ev.get("tgt") in self.heroes else ["hero", self.order[0] if self.order else None]
            item = ev["item"]
            if item == "hp":
                self._flash(self._get(ref)[0], "#7ee08a", 0.3)
                if "hp" in ev:
                    self._set_hp(ref, ev["hp"], ev["max_hp"])
                self._float(ref, f"+{ev.get('amount', '')} HP", "heal")
            elif item == "mp":
                self._flash(self._get(ref)[0], "#7ab8ff", 0.3)
                self._float(ref, f"+{ev.get('amount', '')} MP", "mp")
            else:
                self._float(ref, f"{item.upper()}↑", "buff")
        self._push(self._call(go), self._wait(0.3))

    def _ev_win(self, ev):
        lead = ["hero", self.order[0]] if self.order else None

        def go():
            if lead:
                self._float(lead, f"+{ev['gold']} vàng", "gold", dy=-6)
                self._float(lead, f"+{ev['exp']} EXP", "heal", dy=4)
        self._push(self._call(go), self._wait(0.5))

    def _ev_drop(self, ev):
        name = cfg.ITEMS.get(ev["item"], {}).get("name", ev["item"])
        if self.order:
            self._push(self._call(lambda: self._float(["hero", self.order[0]], name, "buff", dy=-14)), self._wait(0.2))

    def _ev_levelup(self, ev):
        def go():
            self._flash(self.heroes.get(ev["tgt"]), "#f0d070", 0.5)
            self._float(["hero", ev["tgt"]], f"LÊN CẤP {ev['lv']}!", "gold", big=True, dy=-12)
        self._push(self._call(go), self._wait(0.45))

    def _ev_lose(self, ev):
        def start():
            for cls, a in self.heroes.items():
                self._flash(a, "#ff4a3a", 0.8)
            if self.order:
                self._float(["hero", self.order[0]], "Cả đội gục ngã...", "bad", big=True)

        def fade(p):
            for a in self.heroes.values():
                a["alpha"] = 1 - 0.7 * p

        def end():
            self.enemies = []
            for a in self.heroes.values():
                a["alpha"], a["ko"] = 1.0, False

        self._push(_Step(0.9, start=start, update=fade), self._wait(0.3), self._call(end))

    def _ev_flee(self, ev):
        if not ev["ok"]:
            if self.active:
                self._push(self._call(lambda: self._float(["hero", self.active], "Bị chặn!", "miss")), self._wait(0.3))
            return
        box = {}

        def start():
            box["x0"] = self.lead_x
            for a in self.heroes.values():
                a["facing"], a["walking"] = "left", True

        def run(p):
            self.lead_x = box["x0"] - 70 * p
            for a in self.enemies:
                if a:
                    a["alpha"] = 1 - p

        def end():
            for a in self.heroes.values():
                a["walking"], a["facing"], a["frame"] = False, "right", 0
            self.enemies = []

        self._push(_Step(0.7, start=start, update=run, end=end))

    def _ev_rest(self, ev):
        def go():
            for cls, a in self.heroes.items():
                a["ko"] = False
                self._flash(a, "#7ee08a", 0.5)
                self._float(["hero", cls], "Hồi đầy", "heal")
        self._push(self._call(go), self._wait(0.5))

    # ---------- Đi tiếp ----------
    def _ev_fork(self, ev):
        def show():
            self.fork = list(ev["paths"])
            self.enemies = []

        def grow(p):
            self.fork_alpha = p
        self._push(_Step(0.3, start=show, update=grow))

    def _ev_dice(self, ev):
        """Con D20 lăn 0.7 giây rồi dừng ở kết quả, giữ thêm một lúc."""
        if ev.get("bonus") is not None:
            total = ev["roll"] + ev["bonus"]
            text = f"{ev['roll']} {'+' if ev['bonus'] >= 0 else '-'} {abs(ev['bonus'])} = {total}  vs DC {ev['dc']}"
            text += "  ✓" if ev["ok"] else "  ✕"
        else:
            text = ev.get("label", "")
        if len(ev.get("rolls") or []) > 1:
            text = f"({ev['rolls'][0]}, {ev['rolls'][1]})  " + text
        state = "good" if ev.get("ok") else ("bad" if ev.get("bad") or ev.get("ok") is False else "plain")

        def start():
            self.dice = {"roll": ev["roll"], "t0": self._clock, "text": text, "state": state}

        def end():
            self.dice = None
        self._push(_Step(0.75, start=start), self._wait(0.85 if ev.get("bonus") is not None else 0.6), self._call(end))

    def _ev_path(self, ev):
        """Cả đội đi theo nhánh đã chọn, màn tối dần rồi sáng lại ở đoạn đường mới."""
        dx, dy = FORK_ENDS[ev["dir"]]
        box = {}

        def start():
            box["x0"] = self.lead_x
            self.enemies = []
            for a in self.heroes.values():
                a["walking"], a["facing"] = True, "right"

        def walk(p):
            self.lead_x = box["x0"] + (FORK_AHEAD + dx) * p
            for a in self.heroes.values():
                a["dy"] = dy * max(0.0, (p - 0.3) / 0.7)
            self.fade = max(0.0, (p - 0.55) / 0.45)

        def swap():
            self.fork, self.fork_alpha = None, 0.0
            for a in self.heroes.values():
                a["dy"] = 0.0
            self.lead_x += 40

        def light(p):
            self.fade = 1 - p

        def end():
            for a in self.heroes.values():
                a["walking"], a["frame"] = False, 0
        self._push(_Step(1.1, start=start, update=walk), self._call(swap), _Step(0.35, update=light, end=end))

    def _ev_event(self, ev):
        if self.order:
            self._push(self._call(lambda: self._float(["hero", self.order[0]], "?", "gold", big=True, dy=-8)), self._wait(0.35))

    def _ev_event_end(self, ev):
        pass

    def _ev_chest(self, ev):
        name = cfg.ITEMS.get(ev["item"], {}).get("name", ev["item"])

        def show():
            self.chest = {"t0": self._clock}

        def gold():
            if self.order:
                self._float(["hero", self.order[0]], f"+{ev['gold']} vàng", "gold", dy=-6)
                self._float(["hero", self.order[0]], name, "buff", dy=6)

        def hide():
            self.chest = None
        self._push(self._call(show), self._wait(0.5), self._call(gold), self._wait(0.8), self._call(hide))

    def _ev_camp_rest(self, ev):
        def go():
            for h in ev["heals"]:
                self._flash(self.heroes.get(h["tgt"]), "#7ee08a", 0.5)
                if h["hp"]:
                    self._float(["hero", h["tgt"]], f"+{h['hp']}", "heal")
                if h["mp"]:
                    self._float(["hero", h["tgt"]], f"+{h['mp']} MP", "mp", dy=8)
        self._push(self._call(go), self._wait(0.6))

    def _ev_ev_hp(self, ev):
        def go():
            good = ev["amount"] > 0
            self._flash(self.heroes.get(ev["tgt"]), "#7ee08a" if good else "#ff6a5a", 0.3)
            self._float(["hero", ev["tgt"]], f"{ev['amount']:+d}", "heal" if good else "bad")
        self._push(self._call(go), self._wait(0.25))

    def _ev_ev_mp(self, ev):
        self._push(self._call(lambda: self._float(["hero", ev["tgt"]], f"{ev['amount']} MP", "mp", dy=8)), self._wait(0.2))

    def _ev_ev_gold(self, ev):
        ref = ["hero", ev["tgt"] if ev["tgt"] in self.heroes else (self.order[0] if self.order else None)]
        self._push(self._call(lambda: self._float(ref, f"+{ev['gold']} vàng", "gold")), self._wait(0.25))

    def _ev_ev_item(self, ev):
        ref = ["hero", ev["tgt"] if ev["tgt"] in self.heroes else (self.order[0] if self.order else None)]
        name = cfg.ITEMS.get(ev["item"], {}).get("name", ev["item"])
        self._push(self._call(lambda: self._float(ref, f"+{name}", "buff")), self._wait(0.25))

    def _ev_alarm(self, ev):
        if self.order:
            self._push(self._call(lambda: self._float(["hero", self.order[0]], f"Báo động {ev['level']}!", "bad", dy=-10)),
                       self._wait(0.3))

    # ---------- chạy khung hình ----------
    def _tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last) * cfg.ANIM_SPEED
        self._last = now
        self._clock += dt
        while self.steps:
            st = self.steps[0]
            if not st.started:
                st.started = True
                if st.start:
                    st.start()
            st.t += dt
            p = 1.0 if st.dur <= 0 else min(1.0, st.t / st.dur)
            if st.update:
                st.update(p)
            if p < 1.0:
                break
            if st.end:
                st.end()
            self.steps.pop(0)
            dt = 0.0
        self.busy = bool(self.steps)
        step = int(self._clock * 7)
        for a in self.heroes.values():
            if a["walking"]:
                a["frame"] = step
        self.cam_x = self.lead_x - LEAD_SCREEN_X
        k = 0.14
        for a in list(self.heroes.values()) + [a for a in self.enemies if a]:
            a["hp_show"] += (a["hp"] - a["hp_show"]) * k
        self.texts = [t for t in self.texts if self._clock - t["t0"] < t["dur"]]
        self.update()

    # ---------- vẽ ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#0b0f11"))
        sc, ox, oy = self._origin()
        if self._clock < self.shake_until:
            ox += int(math.sin(self._clock * 90) * sc * 1.5)
            oy += int(math.cos(self._clock * 70) * sc)
        view = QRectF(ox, oy, VIEW_W * sc, VIEW_H * sc)
        p.setClipRect(view)
        self._paint_map(p, ox, oy, sc)
        if not self.heroes:
            self._text(p, view.center().x(), view.center().y(), "Tạo nhân vật để bắt đầu", "#ddd8ca", sc * 5 + 3)
            p.end()
            return
        camp = self.camp_left and not self.enemies
        if camp:
            self._paint_camp(p, ox, oy, sc)
        if self.fork and self.fork_alpha > 0 and not self.enemies:
            self._paint_fork(p, ox, oy, sc)
        if self.chest:
            self._paint_chest(p, ox, oy, sc)
        items = []
        for cls, a in self.heroes.items():
            x, y = self._hero_pos(cls)
            items.append((y, "hero", cls, a, x))
        for i, a in enumerate(self.enemies):
            if a:
                x, y = self._enemy_pos(a)
                items.append((y, "enemy", i, a, x))
        items.sort(key=lambda it: it[0])
        for y, kind, who, a, x in items:
            self._paint_actor(p, a, kind, who, x, y, ox, oy, sc)
        if self.enemies:
            for y, kind, who, a, x in items:
                self._paint_bar(p, a, kind, x, y, ox, oy, sc)
            self._paint_markers(p, ox, oy, sc)
        if self.bubble and self.order:
            x, y = self._hero_pos(self.order[0])
            self._text(p, ox + (x - self.cam_x) * sc, oy + (y - 42) * sc, "!", "#f0c840", sc * 9 + 4)
        for t in self.texts:
            k = (self._clock - t["t0"]) / t["dur"]
            col = QColor(t["color"])
            col.setAlphaF(max(0.0, 1 - max(0.0, k - 0.6) / 0.4))
            self._text(p, ox + (t["x"] - self.cam_x) * sc, oy + (t["y"] - 16 * k) * sc, t["text"], col, sc * (6 if t["big"] else 5) + 3)
        if camp:
            self._text(p, view.center().x(), oy + 16 * sc, f"Lửa trại · hồi phục còn {core.fmt_time(self.camp_left)}", "#f0d070", sc * 5 + 3)
        if self.dice:
            self._paint_dice(p, view, sc)
        if self.fade > 0:
            p.fillRect(view, QColor(8, 10, 12, int(255 * min(1.0, self.fade))))
        p.end()

    def _paint_fork(self, p, ox, oy, sc):
        """Ngã ba: 3 nhánh đất từ chỗ rẽ phía trước, cuối mỗi nhánh là biển báo số 1-3 và dấu hiệu loại đường."""
        p.save()
        p.setOpacity(self.fork_alpha)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        x0 = self.lead_x + FORK_AHEAD
        sx = lambda x: ox + (x - self.cam_x) * sc   # noqa: E731
        sy = lambda y: oy + y * sc                  # noqa: E731
        for width, col in ((15, "#3d2c1c"), (11, "#8a6a44"), (5, "#a8865a")):
            pen = QPen(QColor(col))
            pen.setWidthF(width * sc)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for dx, dy in FORK_ENDS:
                path = QPainterPath()
                path.moveTo(sx(x0 - 8), sy(GROUND_Y - 4))
                path.cubicTo(sx(x0 + dx * 0.45), sy(GROUND_Y - 4), sx(x0 + dx * 0.55), sy(GROUND_Y - 4 + dy),
                             sx(x0 + dx), sy(GROUND_Y - 4 + dy))
                p.drawPath(path)
        for n, ((dx, dy), kind) in enumerate(zip(FORK_ENDS, self.fork)):
            cx, base = sx(x0 + dx + 6), sy(GROUND_Y - 4 + dy)
            p.setPen(QPen(QColor("#2a1d12"), sc))
            p.setBrush(QColor("#6b4a2b"))
            p.drawRect(QRectF(cx - 1 * sc, base - 18 * sc, 2 * sc, 18 * sc))            # cọc
            p.setBrush(QColor("#9a7246"))
            p.drawRect(QRectF(cx - 9 * sc, base - 27 * sc, 18 * sc, 11 * sc))           # bảng
            col = QColor(PATH_ICON.get(kind, "#ffffff"))
            if kind == "light":   # đốm sáng nhấp nháy
                glow = QColor(col)
                glow.setAlpha(70 + int(50 * math.sin(self._clock * 5 + n)))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(glow)
                p.drawEllipse(QPointF(cx + 14 * sc, base - 30 * sc), 6 * sc, 6 * sc)
                p.setBrush(QColor("#f0e8ff"))
                p.drawEllipse(QPointF(cx + 14 * sc, base - 30 * sc), 1.6 * sc, 1.6 * sc)
            elif kind == "beast":  # dấu chân
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col)
                for fx, fy in ((11, -2), (17, 3)):
                    p.drawEllipse(QPointF(cx + fx * sc, base + fy * sc), 2.2 * sc, 1.6 * sc)
                    for t in (-1.5, 0, 1.5):
                        p.drawEllipse(QPointF(cx + (fx + t) * sc, base + (fy - 2.4) * sc), 0.7 * sc, 0.7 * sc)
            self._text(p, cx, base - 18.5 * sc, str(n + 1), "#f6e7c8", sc * 6 + 2)
        p.restore()

    def _paint_chest(self, p, ox, oy, sc):
        img = assets.image("extra/chest")
        if img is None:
            return
        k = min(1.0, (self._clock - self.chest["t0"]) / 0.3)
        im = QI.scaled("chest", img, sc)
        cx = ox + (self.lead_x + 46 - self.cam_x) * sc
        foot = oy + (GROUND_Y + 2) * sc
        p.setOpacity(k)
        p.drawImage(QPointF(cx - im.width() / 2, foot - im.height() - (1 - k) * 8 * sc), im)
        p.setOpacity(1.0)

    def _paint_dice(self, p, view, sc):
        """Con D20 (hình lục giác có tam giác bên trong) ở giữa phía trên; lăn thì số đổi liên tục và xoay."""
        d = self.dice
        t = self._clock - d["t0"]
        rolling = t < 0.75
        num = (int(t * 30) * 7 + 3) % 20 + 1 if rolling else d["roll"]
        cx, cy = view.center().x(), view.top() + 40 * sc
        r = 17 * sc * (1 + 0.15 * math.sin(min(1.0, t / 0.75) * math.pi))
        ang = (t * 540 if rolling else 0) * math.pi / 180
        col = {"good": "#5fbf6a", "bad": "#d8574a"}.get(d["state"], "#c9c2ae") if not rolling else "#c9c2ae"
        if not rolling and num == 20:
            col = "#f0c840"
        hexp = QPainterPath()
        for i in range(6):
            a = ang + math.pi / 6 + i * math.pi / 3
            pt = QPointF(cx + r * math.cos(a), cy + r * math.sin(a))
            hexp.moveTo(pt) if i == 0 else hexp.lineTo(pt)
        hexp.closeSubpath()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(QColor("#101014"), max(2.0, sc)))
        p.setBrush(QColor(col))
        p.drawPath(hexp)
        tri = QPainterPath()
        for i in range(3):
            a = ang - math.pi / 2 + i * 2 * math.pi / 3
            pt = QPointF(cx + r * 0.62 * math.cos(a), cy + r * 0.62 * math.sin(a))
            tri.moveTo(pt) if i == 0 else tri.lineTo(pt)
        tri.closeSubpath()
        p.setPen(QPen(QColor(0, 0, 0, 90), max(1.0, sc * 0.6)))
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawPath(tri)
        self._text(p, cx, cy + 4 * sc, str(num), "#ffffff", sc * 9 + 4)
        if not rolling and d["text"]:
            self._text(p, cx, cy + r + 9 * sc, d["text"], "#f6e7c8", sc * 5 + 3)

    def _paint_map(self, p, ox, oy, sc):
        if self.map_img is None:
            return
        mw = self.map_img.width()
        sx = self.cam_x % mw
        p.save()
        p.translate(ox, oy)
        p.scale(sc, sc)
        p.drawImage(QPointF(-sx, 0), self.map_img)
        if sx + VIEW_W > mw:
            p.drawImage(QPointF(mw - sx, 0), self.map_img)
        p.restore()

    def _paint_camp(self, p, ox, oy, sc):
        idx = int(self._clock / 0.25) % 2
        base = assets.deco(f"campfire{idx}")
        if base is None:
            return
        img = QI.scaled(f"camp{idx}", base, sc)
        cx = ox + (self.lead_x + CAMP_OFFSET - self.cam_x) * sc
        foot = oy + (GROUND_Y + 3) * sc
        glow = QColor(255, 160, 60, 40 + int(20 * math.sin(self._clock * 6)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, foot - 8 * sc), 44 * sc, 26 * sc)
        p.drawImage(QPointF(cx - img.width() / 2, foot - img.height()), img)

    def _ps(self, a, kind, sc, img=None):
        """Số điểm màn hình cho mỗi pixel của ảnh. Boss vẽ nhỏ được phóng thêm 1.5 lần."""
        if kind == "enemy" and a.get("boss") and img is not None and img.height() < BOSS_BIG:
            return max(sc + 1, round(sc * 1.5))
        return sc

    def _image(self, a, kind, who):
        """(khóa đệm, QImage) đang dùng để vẽ actor này."""
        if kind == "hero":
            if a.get("pose") and a.get("pose_until", 0) > self._clock and not a["ko"]:
                seq = assets.hero_pose(who, a["pose"])
                if seq:
                    i = min(len(seq) - 1, int((self._clock - a["pose_t0"]) / HERO_POSE_STEP.get(a["pose"], 0.12)))
                    return f"hero-{who}-{a['pose']}-{i}", seq[i]
            frames = assets.hero_frames(who)
            facing = a["facing"]
            if self.camp_left and not self.enemies:
                n = self.order.index(who) if who in self.order else 0
                facing = ("right", "up", "left")[min(n, 2)]
            seq = frames[facing]
            i = a["frame"] % len(seq) if a["walking"] else 0
            return f"hero-{who}-{facing}-{i}", seq[i]
        pose = self._enemy_pose(a)
        poses = a.get("poses") or {}
        if poses:  # boss nhiều tư thế (Phù thủy Morgra)
            if pose in poses and pose != "appear":
                return f"pose-{a['sprite']}-{pose}", poses[pose]
            if pose in ("charge", "ultimate", "attack") and "cast" in poses:
                return f"pose-{a['sprite']}-cast", assets.flip(poses["cast"])   # hình vận chiêu quay phải: lật cho quay về phía đội
            if pose == "appear" and "appear" in poses:
                return f"pose-{a['sprite']}-appear", poses["appear"]
            if "left" in poses:
                return f"pose-{a['sprite']}-left", poses["left"]
        img = assets.monster_pose(a["sprite"], pose) if pose else None
        if img is not None:
            return f"mon-{a['sprite']}-{pose}", img
        return f"mon-{a['sprite']}", assets.monster(a["sprite"])

    def _enemy_pose(self, a):
        """Tư thế hiện tại của quái: attack (đang lao tới), ultimate (đòn diện rộng), charge (lấy đà), appear, hoặc None."""
        if a.get("pose_until", 0) > self._clock:
            return a.get("pose")
        if a.get("charging"):
            return "charge"
        if a["appear_until"] > self._clock:
            return "appear"
        return None

    def _paint_actor(self, p, a, kind, who, x, y, ox, oy, sc):
        key, base = self._image(a, kind, who)
        ps = self._ps(a, kind, sc, base)
        if a["flash_until"] > self._clock:
            tint = "white"
        elif a["tint"] and a["tint_until"] > self._clock:
            tint = a["tint"]
        elif kind == "hero" and a["ko"]:
            tint = "#505060"
        elif kind == "enemy" and a.get("charging") and int(self._clock * 6) % 2 and assets.monster_pose(a["sprite"], "charge") is None:
            tint = "#ffd040"
        elif kind == "enemy" and a.get("enraged"):
            tint = "#ff5040"
        else:
            tint = None
        img = QI.scaled(key, base, ps, tint)
        cx = ox + (x - self.cam_x) * sc
        foot = oy + y * sc
        if kind == "enemy" and not a.get("poses") and int(self._clock / 0.45) % 2:
            foot += sc                     # quái nhún nhẹ khi đứng chờ
        if kind == "enemy" and (a.get("charging") or a["cast_until"] > self._clock):
            pose = self._enemy_pose(a)
            own = pose in (a.get("poses") or {}) if a.get("poses") else assets.monster_pose(a["sprite"], pose) is not None
            if not (pose and own):    # chỉ vẽ hào quang bằng code khi không có hình tư thế riêng
                self._paint_aura(p, a, cx, foot, img.height(), sc)
        p.setOpacity(max(0.0, min(1.0, a["alpha"] * (0.55 if kind == "hero" and a["ko"] else 1.0))))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 70))
        if kind == "hero":   # bóng theo dáng đứng, không theo khung có hiệu ứng lấn ra ngoài
            sw = assets.hero_frames(who)["right"][0].width() * ps * 0.7
        else:
            idle = (a.get("poses") or {}).get("left") or assets.monster(a["sprite"])
            sw = idle.width() * ps * 0.7
        p.drawEllipse(QRectF(cx - sw / 2, foot - 2 * sc, sw, 4 * sc))
        if kind == "hero" and a["ko"]:  # nằm gục: xoay ngang
            p.save()
            p.translate(cx, foot - img.width() / 3)
            p.rotate(-90)
            p.drawImage(QPointF(-img.width() / 2, -img.height() / 2), img)
            p.restore()
        else:
            p.drawImage(QPointF(cx - img.width() / 2, foot - img.height()), img)
        p.setOpacity(1.0)

    def _who(self, a):
        for cls, h in self.heroes.items():
            if h is a:
                return cls
        return None

    def _paint_aura(self, p, a, cx, foot, h, sc):
        """Hào quang khi boss lấy đà / vận chiêu: quầng sáng nhấp nháy và đốm sáng xoay quanh."""
        col = QColor("#b060ff" if a.get("dtype") == "arts" else "#ff9a30")
        pulse = 0.5 + 0.5 * math.sin(self._clock * 8)
        cy = foot - h * 0.45
        p.setPen(Qt.PenStyle.NoPen)
        for k, rr in ((0.9, 40), (0.65, 70)):
            c = QColor(col)
            c.setAlpha(int(rr + 40 * pulse))
            p.setBrush(c)
            p.drawEllipse(QPointF(cx, cy), h * 0.42 * k + 2 * sc, h * 0.55 * k + 2 * sc)
        spark = QColor(col).lighter(150)
        p.setBrush(spark)
        for n in range(8):
            ang = self._clock * 2.5 + n * math.pi / 4
            sx = cx + math.cos(ang) * h * 0.5
            sy = cy + math.sin(ang) * h * 0.35 - (self._clock * 20 + n * 7) % (h * 0.3)
            p.drawRect(QRectF(sx, sy, sc * 1.5, sc * 1.5))

    def _paint_bar(self, p, a, kind, x, y, ox, oy, sc):
        if a["alpha"] < 0.3 or (kind == "hero" and a["ko"]):
            return
        _, base = self._image(a, kind, None if kind == "enemy" else self._who(a))
        h = base.height() * self._ps(a, kind, sc, base) + 4 * sc
        cx = ox + (x - self.cam_x) * sc
        top = oy + y * sc - h
        w, hh = 22 * sc, max(3, sc + 1)
        r = QRectF(cx - w / 2, top, w, hh)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#1a1a24"))
        p.drawRect(r.adjusted(-1, -1, 1, 1))
        p.setBrush(QColor("#3a2a2a"))
        p.drawRect(r)
        p.setBrush(QColor("#c8584f" if kind == "enemy" else "#7fb56b"))
        p.drawRect(QRectF(r.left(), r.top(), r.width() * max(0.0, min(1.0, a["hp_show"])), r.height()))

    def _paint_markers(self, p, ox, oy, sc):
        bob = math.sin(self._clock * 6) * sc
        if self.active in self.heroes and not self.busy:  # người đang tới lượt: vòng sáng dưới chân
            x, y = self._hero_pos(self.active)
            cx, foot = ox + (x - self.cam_x) * sc, oy + y * sc
            pen = QPen(QColor("#f0c840"))
            pen.setWidthF(max(1.5, sc * 0.8))
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QRectF(cx - 13 * sc, foot - 4 * sc, 26 * sc, 7 * sc))
        if self.target is not None and 0 <= self.target < len(self.enemies) and self.enemies[self.target]:
            a = self.enemies[self.target]
            x, y = self._enemy_pos(a)
            _, base = self._image(a, "enemy", self.target)
            cx = ox + (x - self.cam_x) * sc
            top = oy + y * sc - base.height() * self._ps(a, "enemy", sc, base) - 10 * sc + bob
            path = QPainterPath()
            path.moveTo(cx - 3 * sc, top)
            path.lineTo(cx + 3 * sc, top)
            path.lineTo(cx, top + 3 * sc)
            path.closeSubpath()
            p.setPen(QPen(QColor("#101014"), 1))
            p.setBrush(QColor("#ff6a5a"))
            p.drawPath(path)

    @staticmethod
    def _text(p, x, y, text, color, px):
        f = QFont("Consolas")
        f.setPixelSize(int(px))
        f.setBold(True)
        path = QPainterPath()
        w = QFontMetrics(f).horizontalAdvance(text)
        path.addText(QPointF(x - w / 2, y), f, text)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(QColor("#101014"))
        pen.setWidthF(max(2.0, px / 6))
        p.setPen(pen)
        p.setBrush(QColor(color))
        p.drawPath(path)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
