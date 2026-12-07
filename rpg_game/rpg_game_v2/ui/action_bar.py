"""Nút bấm. Ba chế độ cho thanh dưới: tạo nhân vật, ngoài trận, trong trận.
Cột bên phải khung nhật ký (TownColumn): Nhà nghỉ, Cửa hàng, Khu vực, Cách chơi.

Phím tắt: H đi tiếp, 1/2/3 chọn hướng ở ngã ba, E xem sự kiện, B boss, N nhà nghỉ, S cửa hàng, M khu vực;
trong trận: A tấn công, 1/2/3 kỹ năng, F bình máu, G bình mana, V cuộn hồi sinh, R bỏ chạy, T tự động.
"""
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout

from game import config as cfg
from game import core
from .widgets import label


def _btn(text, kind, key=None, tip=""):
    b = QPushButton(text)
    b.setObjectName(kind)
    if key:
        b.setShortcut(QKeySequence(key))
        tip = f"{tip} (phím {key})" if tip else f"Phím {key}"
    if tip:
        b.setToolTip(tip)
    return b


class TownColumn(QFrame):
    """win cần: open_inn(), open_shop(), open_area(), show_help()."""

    def __init__(self, win):
        super().__init__()
        self.setObjectName("townCol")
        self.setFixedWidth(170)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(6)
        self.b_inn = _btn("Nhà nghỉ", "town", "N", "Nghỉ hồi đầy cả đội, chiêu mộ và đổi đồng đội")
        self.b_shop = _btn("Cửa hàng", "town", "S", "Mua vật phẩm, nâng cấp trang bị")
        self.b_area = _btn("Khu vực", "town", "M", "Đổi khu và độ khó")
        self.b_help = _btn("Cách chơi", "town")
        self.b_inn.clicked.connect(lambda _=False: win.open_inn())
        self.b_shop.clicked.connect(lambda _=False: win.open_shop())
        self.b_area.clicked.connect(lambda _=False: win.open_area())
        self.b_help.clicked.connect(lambda _=False: win.show_help())
        for b in (self.b_inn, self.b_shop, self.b_area, self.b_help):
            lay.addWidget(b)
        lay.addStretch(1)

    def refresh(self, s, busy):
        ok = bool(s.get("main")) and not busy and not s["battle"]
        for b in (self.b_inn, self.b_shop, self.b_area):
            b.setEnabled(ok)
        self.b_help.setEnabled(not busy)


class ActionBar(QFrame):
    """win cần: go(), take_path(n), open_event(), hunt(boss), command(cmd, label), create_character(), toggle_auto(on)."""

    def __init__(self, win):
        super().__init__()
        self.setObjectName("dock")
        self.win = win
        self.setFixedHeight(112)   # cao cố định: đổi giữa ngoài trận (1 hàng) và trong trận (2 hàng) không làm khung cảnh co giãn
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 12)
        lay.setSpacing(6)

        self.setup_row = QHBoxLayout()
        self.b_create = _btn("Tạo nhân vật", "primary")
        self.b_create.clicked.connect(lambda _=False: win.create_character())
        self.setup_row.addWidget(self.b_create)
        self.setup_row.addStretch(1)

        self.town_row = QHBoxLayout()
        self.town_row.setSpacing(6)
        self.b_hunt = _btn("Đi tiếp", "action", "H", "Lên đường tới ngã ba kế tiếp, chọn 1 trong 3 hướng rồi tung D20")
        self.b_hunt.clicked.connect(lambda _=False: win.go())
        self.town_row.addWidget(self.b_hunt)
        self.path_btns = []
        for i in range(3):
            b = _btn("", "skill", str(i + 1))
            b.clicked.connect(lambda _=False, n=i + 1: win.take_path(n))
            self.path_btns.append(b)
            self.town_row.addWidget(b)
        self.b_event = _btn("Sự kiện đang chờ", "primary", "E", "Mở lại sự kiện để chọn người ra tay hoặc bỏ qua")
        self.b_event.clicked.connect(lambda _=False: win.open_event())
        self.town_row.addWidget(self.b_event)
        self.b_boss = _btn("Đánh boss", "battle", "B", "Hạ boss để mở khu, độ khó và Tự động đánh")
        self.b_boss.clicked.connect(lambda _=False: win.hunt(True))
        self.town_row.addWidget(self.b_boss)
        self.town_row.addStretch(1)
        self.use_btns = {}
        for k in ("hp", "mp", "atk", "def"):
            b = _btn("", "potion", tip=cfg.ITEMS[k]["desc"])
            b.clicked.connect(lambda _=False, it=k: win.command(f"use {it}", f"Dùng {cfg.ITEMS[it]['name']}"))
            self.use_btns[k] = b
            self.town_row.addWidget(b)

        self.turn_row = QHBoxLayout()
        self.turn = label("", "turn")
        self.turn_row.addWidget(self.turn)
        self.turn_row.addStretch(1)
        self.b_auto = _btn("Tự động", "auto", "T", "Để máy tự chọn hành động cho cả đội. Mở khi hạ boss khu này")
        self.b_auto.setCheckable(True)
        self.b_auto.toggled.connect(lambda on: win.toggle_auto(on))
        self.turn_row.addWidget(self.b_auto)

        self.fight_row = QHBoxLayout()
        self.fight_row.setSpacing(6)
        self.b_atk = _btn("Tấn công", "battle", "A", "Đánh thường vào mục tiêu đang chọn (bấm vào quái để đổi)")
        self.b_atk.clicked.connect(lambda _=False: win.command("atk", "Tấn công"))
        self.fight_row.addWidget(self.b_atk)
        self.skill_btns = []
        for i in range(core.NUM_SKILLS):
            b = _btn("", "skill", str(i + 1))
            b.clicked.connect(lambda _=False, k=i: win.command(f"skill {k + 1}", self._skill_name(k)))
            self.skill_btns.append(b)
            self.fight_row.addWidget(b)
        self.fight_row.addStretch(1)
        self.b_php = _btn("", "potion", "F", "Hồi 40% HP cho người đang tới lượt, không mất lượt")
        self.b_pmp = _btn("", "potion", "G", "Hồi 40% mana cho người đang tới lượt, không mất lượt")
        self.b_rev = _btn("", "potion", "V", "Hồi sinh một đồng đội đã gục với 30% HP, không mất lượt")
        self.b_php.clicked.connect(lambda _=False: win.command("item hp", "Uống bình máu"))
        self.b_pmp.clicked.connect(lambda _=False: win.command("item mp", "Uống bình mana"))
        self.b_rev.clicked.connect(lambda _=False: win.command("item revive", "Dùng cuộn hồi sinh"))
        self.b_flee = _btn("Bỏ chạy", "action", "R", "Tỉ lệ = DEX trung bình của đội (boss giảm một nửa)")
        self.b_flee.clicked.connect(lambda _=False: win.command("esc", "Bỏ chạy"))
        for b in (self.b_php, self.b_pmp, self.b_rev, self.b_flee):
            self.fight_row.addWidget(b)

        for r in (self.setup_row, self.town_row, self.turn_row, self.fight_row):
            lay.addLayout(r)
        self._state = None

    def _skill_name(self, i):
        s = self._state
        cls = core.combat.current_hero(s) if s and s.get("battle") else None
        if cls:
            return core.skill_info(s, i, core.member(s, cls))["name"]
        return f"Kỹ năng {i + 1}"

    @staticmethod
    def _show_row(row, on):
        for i in range(row.count()):
            w = row.itemAt(i).widget()
            if w:
                w.setVisible(on)

    def refresh(self, s, busy=False, auto_on=False):
        self._state = s
        mode = "setup" if s["setup"] else ("fight" if s["battle"] else "town")
        self._show_row(self.setup_row, mode == "setup")
        self._show_row(self.town_row, mode == "town")
        self._show_row(self.turn_row, mode == "fight")
        self._show_row(self.fight_row, mode == "fight")
        if mode == "setup":
            return
        if mode == "town":
            left = core.lock_remaining(s)
            locked = left > 0
            fork, event = s.get("fork"), s.get("event")
            self.b_hunt.setText("Đi tiếp" + (f" ({core.fmt_time(left)})" if locked else ""))
            self.b_hunt.setVisible(not fork and not event)
            self.b_hunt.setEnabled(not busy and not locked)
            for i, b in enumerate(self.path_btns):
                b.setVisible(bool(fork))
                if fork:
                    p = cfg.PATHS[fork[i]]
                    b.setText(f"{i + 1}. {cfg.FORK_DIRS[i]}: {p['label']}")
                    b.setToolTip(f"{p['label']} · {p['hint']} (phím {i + 1})")
                b.setEnabled(not busy and not locked)
            self.b_event.setVisible(bool(event))
            self.b_event.setEnabled(not busy)
            self.b_boss.setEnabled(not busy and not locked and not event)
            short = {"hp": "Bình máu", "mp": "Bình mana", "atk": "Thuốc ATK", "def": "Thuốc DEF"}
            for k, b in self.use_btns.items():
                n = s["inv"].get(k, 0)
                active = s["pot_buff"].get(k, 0) > 0 if k in ("atk", "def") else False
                b.setText(f"{short[k]} ×{n}" + (" ✓" if active else ""))
                b.setEnabled(not busy and n > 0 and not active)
            return
        cls = core.combat.current_hero(s)
        m = core.member(s, cls) if cls else None
        allowed = core.auto_allowed(s)
        self.b_auto.blockSignals(True)
        self.b_auto.setChecked(auto_on and allowed)
        self.b_auto.blockSignals(False)
        self.b_auto.setEnabled(allowed)
        self.b_auto.setText("Tự động" if allowed else "Tự động (khóa)")
        can = not busy and m is not None and not (auto_on and allowed)
        self.turn.setText(f"Lượt của {m['name']} ({core.CLASSES[m['cls']]['label']})" if m else "Quái đang hành động...")
        self.b_atk.setEnabled(can)
        st = core.stats(s, m) if m else None
        for i, b in enumerate(self.skill_btns):
            if not m:
                b.setVisible(False)
                continue
            info = core.skill_info(s, i, m)
            b.setVisible(info["unlocked"])
            b.setText(f"{info['name']} ({info['cost']})")
            b.setToolTip(f"{info['desc']} · {info['cost']} mana (phím {i + 1})")
            b.setEnabled(can and m["mp"] >= info["cost"])
        self.b_php.setText(f"Bình máu ×{s['inv']['hp']}")
        self.b_pmp.setText(f"Bình mana ×{s['inv']['mp']}")
        self.b_rev.setText(f"Hồi sinh ×{s['inv'].get('revive', 0)}")
        self.b_php.setEnabled(can and s["inv"]["hp"] > 0 and m["hp"] < st["max_hp"])
        self.b_pmp.setEnabled(can and s["inv"]["mp"] > 0 and m["mp"] < st["max_mp"])
        self.b_rev.setEnabled(can and s["inv"].get("revive", 0) > 0 and any(x["ko"] for x in core.party_members(s)))
        self.b_rev.setVisible(s["inv"].get("revive", 0) > 0 or any(x["ko"] for x in core.party_members(s)))
        self.b_flee.setText(f"Bỏ chạy ({core.combat.flee_chance(s)}%)")
        self.b_flee.setEnabled(can)
