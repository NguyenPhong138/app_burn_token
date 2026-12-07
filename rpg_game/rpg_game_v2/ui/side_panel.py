"""Thanh trái: thẻ từng thành viên (bấm để xem chi tiết), rồi chi tiết người đang chọn: chỉ số (nút + cộng điểm),
kỹ năng (nút Nâng), trang bị. Avatar của slot hiện ở nhân vật chính; đồng đội hiện hình pixel."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from game import config as cfg
from game import core
from .theme import C
from .widgets import AvatarLabel, Bar, Tile, kv_row, label, repolish, hero_pixmap

STAT_TIPS = {
    "atk": "Sức tấn công. Mỗi điểm +1.",
    "def": "Giảm sát thương vật lý: trừ thẳng DEF (vẫn nhận tối thiểu 5% ATK quái). Mỗi điểm +1.",
    "res": "Kháng phép: mỗi điểm RES giảm 1% sát thương phép. Mỗi điểm +1.",
    "dex": "Đi trước, né đòn, và góp vào tỉ lệ trốn thoát của đội. Mỗi điểm +1.",
    "luck": "Chí mạng và rớt đồ. Mỗi điểm +1.",
}


class MemberCard(QFrame):
    """Thẻ nhỏ của một thành viên: hình, tên, cấp, thanh HP/MP."""

    def __init__(self, on_click):
        super().__init__()
        self.setObjectName("member")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.on_click = on_click
        self.cls = None
        row = QHBoxLayout(self)
        row.setContentsMargins(6, 5, 8, 5)
        row.setSpacing(8)
        self.pic = QLabel()
        self.pic.setFixedSize(40, 46)
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.pic)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.name = label("", "memberName")
        self.hp, self.mp = Bar("HP", "hp"), Bar("MP", "mp")
        for b in (self.hp, self.mp):
            b.name.setVisible(False)
            b.value.setVisible(False)
            b.bar.setFixedHeight(5)
        col.addWidget(self.name)
        col.addWidget(self.hp)
        col.addWidget(self.mp)
        row.addLayout(col, 1)

    def set(self, s, m, pixmap, selected, active):
        self.cls = m["cls"]
        st = core.stats(s, m)
        tag = " · gục" if m["ko"] else ""
        pts = f" · <span style='color:{C['brass']}'>{m['points']}đ</span>" if m["points"] else ""
        self.name.setTextFormat(Qt.TextFormat.RichText)
        self.name.setText(f"{html.escape(m['name'])} <span style='color:{C['muted']}'>{core.CLASSES[m['cls']]['label']} "
                          f"{m['lv']}{tag}</span>{pts}")
        self.hp.set(m["hp"], st["max_hp"])
        self.mp.set(m["mp"], st["max_mp"])
        self.pic.setPixmap(pixmap)
        self.setProperty("sel", "true" if selected else "false")
        self.setProperty("active", "true" if active else "false")
        repolish(self)
        self.setToolTip(f"HP {m['hp']}/{st['max_hp']} · MP {m['mp']}/{st['max_mp']}")

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.cls:
            self.on_click(self.cls)


class SidePanel(QFrame):
    def __init__(self, on_add, on_upgrade, on_avatar, avatar_pixmap):
        super().__init__()
        self.setObjectName("side")
        self.setFixedWidth(300)
        self.on_add, self.on_upgrade = on_add, on_upgrade
        self.avatar_pixmap = avatar_pixmap      # hàm(size) -> QPixmap avatar của slot
        self.selected = None
        self._last_active = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(14, 14, 14, 14)
        col.setSpacing(10)

        self.avatar = AvatarLabel(64, on_avatar)
        self.title = label("Lữ khách", "sideName", wrap=True)
        self.sub = label("", "muted", wrap=True)
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addStretch(1)
        names.addWidget(self.title)
        names.addWidget(self.sub)
        names.addStretch(1)
        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(self.avatar)
        head.addLayout(names, 1)
        col.addLayout(head)

        w, self.gold = kv_row("Vàng")
        self.gold.setObjectName("gold")
        col.addWidget(w)
        w, self.status = kv_row("Thuốc")
        col.addWidget(w)

        col.addWidget(label("Đội hình", "head"))
        self.cards = [MemberCard(self.select) for _ in range(cfg.PARTY_MAX)]
        for c in self.cards:
            col.addWidget(c)

        self.detail_head = label("", "head")
        col.addWidget(self.detail_head)
        self.b_hp, self.b_mp, self.b_exp = Bar("HP", "hp"), Bar("MP", "mp"), Bar("EXP", "exp")
        for b in (self.b_hp, self.b_mp, self.b_exp):
            col.addWidget(b)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.tiles = {}
        for i, k in enumerate(("atk", "def", "res", "dex", "luck")):
            t = Tile(core.STAT_LABEL[k], lambda _=False, st=k: self._add(st), STAT_TIPS[k])
            self.tiles[k] = t
            grid.addWidget(t, i // 3, i % 3)
        col.addLayout(grid)
        plus_row = QHBoxLayout()
        plus_row.setSpacing(6)
        self.plus_hp = QPushButton(f"+{cfg.STAT_POINT_VALUE['hp']} HP")
        self.plus_mp = QPushButton(f"+{cfg.STAT_POINT_VALUE['mp']} MP")
        for b, st in ((self.plus_hp, "hp"), (self.plus_mp, "mp")):
            b.setObjectName("plus")
            b.setMinimumHeight(24)
            b.clicked.connect(lambda _=False, k=st: self._add(k))
            plus_row.addWidget(b)
        col.addLayout(plus_row)
        w, self.points = kv_row("Điểm kỹ năng")
        self.points.setTextFormat(Qt.TextFormat.RichText)
        col.addWidget(w)
        w, self.effects = kv_row("Hiệu ứng")
        col.addWidget(w)

        col.addWidget(label("Kỹ năng", "head"))
        self.skills = []
        for i in range(core.NUM_SKILLS):
            r = QHBoxLayout()
            lb = label("", wrap=True)
            lb.setTextFormat(Qt.TextFormat.RichText)
            up = QPushButton(f"Nâng\n{cfg.SKILL_UPGRADE_COST}đ")
            up.setObjectName("small")
            up.setToolTip(f"Nâng kỹ năng, tốn {cfg.SKILL_UPGRADE_COST} điểm")
            up.clicked.connect(lambda _=False, k=i: self._upgrade(k))
            r.addWidget(lb, 1)
            r.addWidget(up, 0, Qt.AlignmentFlag.AlignTop)
            col.addLayout(r)
            self.skills.append((lb, up))

        col.addWidget(label("Trang bị", "head"))
        self.gear = {}
        for slot, text in (("w", "Vũ khí"), ("a", "Giáp"), ("b", "Giày")):
            w, v = kv_row(text)
            self.gear[slot] = v
            col.addWidget(w)
        col.addStretch(1)
        scroll.setWidget(inner)
        lay.addWidget(scroll)
        self._state, self._busy = None, False

    def _add(self, stat):
        if self.selected:
            self.on_add(self.selected, stat)

    def _upgrade(self, i):
        if self.selected:
            self.on_upgrade(self.selected, i)

    def select(self, cls):
        self.selected = cls
        if self._state:
            self.refresh(self._state, self._busy, self._last_active)

    def refresh(self, s, busy=False, active=None):
        self._state, self._busy = s, busy
        lead = core.main_member(s) if s.get("main") else None
        if lead is None:
            self.title.setText(s["name"] or "Lữ khách")
            self.sub.setText("Chưa chọn class")
            for c in self.cards:
                c.setVisible(False)
            return
        self.title.setText(s["name"])
        self.sub.setText(f"{core.CLASSES[lead['cls']]['label']} · cấp {lead['lv']}")
        self.gold.setText(str(s["gold"]))
        pot = []
        if s["pot_buff"]["atk"] > 0:
            pot.append(f"Sức mạnh {s['pot_buff']['atk']} trận")
        if s["pot_buff"]["def"] > 0:
            pot.append(f"Bền da {s['pot_buff']['def']} trận")
        self.status.setText(", ".join(pot) if pot else "không")

        members = core.party_members(s)
        # chỉ tự chuyển sang người đang tới lượt khi lượt vừa đổi, để người chơi xem/cộng điểm người khác không bị kéo về
        if active and active != self._last_active:
            self.selected = active
        self._last_active = active
        if self.selected not in s["party"]:
            self.selected = active or s["main"]
        for i, card in enumerate(self.cards):
            if i < len(members):
                m = members[i]
                pm = self.avatar_pixmap(36) if m["cls"] == s["main"] else \
                    hero_pixmap(m["cls"], 1)
                card.set(s, m, pm, m["cls"] == self.selected, m["cls"] == active)
                card.setVisible(True)
            else:
                card.setVisible(False)

        m = core.member(s, self.selected)
        st = core.stats(s, m)
        pts = m["points"]
        can_add = pts > 0 and not busy
        self.detail_head.setText(f"{m['name']} · {core.CLASSES[m['cls']]['label']} cấp {m['lv']}")
        self.b_hp.set(m["hp"], st["max_hp"])
        self.b_mp.set(m["mp"], st["max_mp"])
        self.b_exp.set(m["exp"], core.next_exp(m["lv"]))
        for k, t in self.tiles.items():
            t.set(st[k], k in st["buffed"], can_add)
        self.plus_hp.setVisible(can_add)
        self.plus_mp.setVisible(can_add)
        self.points.setText(f'<span style="color:{C["brass"]}"><b>{pts}</b></span>' if pts else "0")
        eff = []
        b = s["battle"]
        if b:
            eff += [f"{f['label']} {max(0, f['turns'] - 1)} lượt" for f in b["buffs"].get(m["cls"], {}).values()]
            if b["shield"].get(m["cls"]):
                eff.append(f"Khiên {b['shield'][m['cls']]}")
            if b["poison"].get(m["cls"]):
                eff.append(f"Trúng độc {b['poison'][m['cls']]['turns']} lượt")
            if b["hot"].get(m["cls"]):
                eff.append(f"Hồi theo lượt {b['hot'][m['cls']]['turns']}")
        if m["ko"]:
            eff.insert(0, "Đã gục")
        self.effects.setText(", ".join(eff) if eff else "không")
        for i, (lb, up) in enumerate(self.skills):
            info = core.skill_info(s, i, m)
            name, desc = html.escape(info["name"]), html.escape(info["desc"])
            if info["unlocked"]:
                lb.setText(f'<b style="color:{C["bold"]}">{name}</b> <span style="color:{C["muted"]}">· bậc {info["up"]}/{cfg.SKILL_MAX_UPGRADE}'
                           f' · {info["cost"]} mana</span><br><span style="color:{C["muted"]}">{desc}</span>')
            else:
                lb.setText(f'<span style="color:{C["muted"]}"><b>{name}</b><br>Mở ở cấp {info["req"]}</span>')
            up.setVisible(info["unlocked"] and info["up"] < cfg.SKILL_MAX_UPGRADE and pts >= cfg.SKILL_UPGRADE_COST and not busy)
        for slot, lb in self.gear.items():
            t = m["gear"][slot]
            lb.setText(core.gear_item(m["cls"], slot, t)["name"] + f" (bậc {t})" if t else "chưa có")
