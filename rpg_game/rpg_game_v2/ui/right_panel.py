"""Thanh phải: khu vực, thứ tự lượt, các quái đang đánh (bấm để chọn mục tiêu), thanh mệt và thời gian chờ."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QVBoxLayout

from game import config as cfg
from game import core
from .widgets import Bar, label, repolish


class EnemyCard(QFrame):
    def __init__(self, on_click):
        super().__init__()
        self.setObjectName("enemy")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.on_click, self.index = on_click, None
        el = QVBoxLayout(self)
        el.setContentsMargins(10, 8, 10, 8)
        el.setSpacing(4)
        self.name = label("", "enemyName", wrap=True)
        self.bar = Bar("HP", "ehp")
        self.stats = label("", "muted", wrap=True)
        self.traits = label("", wrap=True)
        for w in (self.name, self.bar, self.stats, self.traits):
            el.addWidget(w)

    def set(self, i, e, boss, targeted):
        self.index = i
        mark = "▶ " if targeted else ""
        self.name.setText(mark + e["name"] + (" (boss)" if boss else ""))
        self.bar.set(e["hp"], e["max_hp"])
        es = core.enemy_stats(e)
        self.stats.setText(f"ATK {e['atk']} · DEF {es['def']} · RES {es['res']} · DEX {es['dex']}")
        bits = [core.combat.enemy_desc(e).capitalize()]
        if e["debuffs"]:
            bits.append("bị giảm " + ", ".join(core.STAT_LABEL[k] for k in e["debuffs"]))
        if e["taunt"]:
            bits.append("bị khiêu khích")
        if e["charging"]:
            bits.append("ĐANG LẤY ĐÀ")
        if e["enraged"]:
            bits.append("nổi điên")
        self.traits.setText(" · ".join(bits))
        self.setProperty("current", "true" if targeted else "false")
        repolish(self)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and self.index is not None:
            self.on_click(self.index)


class RightPanel(QFrame):
    def __init__(self, on_target):
        super().__init__()
        self.setObjectName("right")
        self.setFixedWidth(260)
        col = QVBoxLayout(self)
        col.setContentsMargins(14, 14, 14, 14)
        col.setSpacing(10)
        col.addWidget(label("Khu vực", "head"))
        self.area = label("", wrap=True)
        self.diff = label("", "muted")
        col.addWidget(self.area)
        col.addWidget(self.diff)

        self.order_head = label("Thứ tự lượt", "head")
        self.order = label("", wrap=True)
        self.order.setTextFormat(Qt.TextFormat.RichText)
        col.addWidget(self.order_head)
        col.addWidget(self.order)

        col.addWidget(label("Đối thủ", "head"))
        self.idle = label("Chưa có trận nào. Bấm Đi tiếp để lên đường.", "muted", wrap=True)
        col.addWidget(self.idle)
        self.cards = [EnemyCard(on_target) for _ in range(3)]
        for c in self.cards:
            col.addWidget(c)

        col.addWidget(label("Nghỉ ngơi", "head"))
        self.fights = label("", "muted", wrap=True)
        self.lock = label("", "lockOff")
        self.swap = label("", "muted", wrap=True)
        col.addWidget(self.fights)
        col.addWidget(self.lock)
        col.addWidget(self.swap)
        col.addStretch(1)

    def refresh(self, s):
        if not s.get("main"):
            for c in self.cards:
                c.setVisible(False)
            self.order_head.setVisible(False)
            self.order.setVisible(False)
            return
        self.area.setText(core.AREAS[s["area"]]["name"])
        self.diff.setText(f"Độ khó: {core.DIFFS[s['diff']]['name']}" + (" · có Tự động" if s["boss_clear"][s["area"]] else ""))
        b = s["battle"]
        shown = 0
        if b:
            for i, e in enumerate(b["enemies"]):
                if core.combat.active(e) and shown < 3:
                    self.cards[shown].set(i, e, b["boss"], i == b["target"])
                    self.cards[shown].setVisible(True)
                    shown += 1
            cur = core.combat.current_hero(s)
            names = []
            for k, (kind, who) in enumerate(b["order"]):
                if kind == "hero":
                    m = core.member(s, who)
                    if m["ko"]:
                        continue
                    n = m["name"]
                else:
                    e = b["enemies"][who]
                    if not core.combat.active(e):
                        continue
                    n = e["name"]
                done = k < b["turn"]
                style = "color:#f0c840;font-weight:bold" if (kind == "hero" and who == cur) else ("color:#56605f" if done else "")
                names.append(f'<span style="{style}">{n}</span>')
            self.order.setText(f"Vòng {b['round']}: " + " → ".join(names))
        for c in self.cards[shown:]:
            c.setVisible(False)
        self.idle.setVisible(not b)
        self.order_head.setVisible(bool(b))
        self.order.setVisible(bool(b))
        self.refresh_lock(s)

    def refresh_lock(self, s):
        left = core.lock_remaining(s)
        n = core.fatigue_count(s)
        fl = core.fatigue_left(s)
        self.fights.setText(f"Thanh mệt: {n}/{cfg.FIGHTS_PER_BREAK} trận" + (f" · về 0 sau {core.fmt_time(fl)}" if fl > 0 else ""))
        if left > 0:
            reason = "Lửa trại" if s["lock_reason"] == "death" else "Nghỉ"
            self.lock.setObjectName("lockOn")
            self.lock.setText(f"{reason}: {core.fmt_time(left)}")
        else:
            self.lock.setObjectName("lockOff")
            self.lock.setText("Sẵn sàng chiến đấu")
        repolish(self.lock)
        sw = core.party.swap_remaining(s)
        self.swap.setText(f"Đổi đội được sau {core.fmt_time(sw)}" if sw else "")
        self.swap.setVisible(bool(sw))
