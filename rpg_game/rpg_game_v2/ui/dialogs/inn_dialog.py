"""Nhà nghỉ: nghỉ hồi đầy cả đội, và quản lý đội hình (chiêu mộ, cho vào đội, cho nghỉ, đổi người)."""
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from game import config as cfg
from game import core
from ..widgets import label, hero_pixmap


class InnDialog(QDialog):
    def __init__(self, parent, state_getter, run):
        super().__init__(parent)
        self.setWindowTitle("Nhà nghỉ")
        self.setModal(True)
        self.setMinimumSize(760, 600)
        self.state_getter, self.run = state_getter, run
        self.swap_out = None   # đang chọn người để đổi ra
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)
        lay.addWidget(label("Nhà nghỉ", "name"))
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        lay.addWidget(self.scroll, 1)
        close = QPushButton("Đóng")
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        lay.addLayout(row)
        self._build()

    def _do(self, cmd):
        self.run(cmd)
        self.swap_out = None
        self._build()

    def _pick_out(self, cls):
        self.swap_out = None if self.swap_out == cls else cls
        self._build()

    def _build(self):
        s = self.state_getter()
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setSpacing(10)

        rest = QHBoxLayout()
        cost = core.rest_cost(s)
        rest.addWidget(label(f"Nghỉ qua đêm: cả đội hồi đầy HP và mana, ai gục cũng đứng dậy. Giá {cost} vàng "
                             f"({cfg.REST_COST_PER_LEVEL} vàng x tổng cấp). Bạn có {s['gold']} vàng.", wrap=True), 1)
        full = all(not m["ko"] and m["hp"] >= core.stats(s, m)["max_hp"] and m["mp"] >= core.stats(s, m)["max_mp"]
                   for m in core.party_members(s))
        b = QPushButton("Ghé (miễn phí)" if full else f"Nghỉ ({cost}g)")
        b.setToolTip("Nghỉ ở nhà nghỉ bắt đầu hành trình mới: 2 loại sự kiện mới cho mỗi khu, báo động về 0")
        b.setObjectName("primary")
        b.setEnabled(full or s["gold"] >= cost)
        b.clicked.connect(lambda _=False: self._do("rest"))
        rest.addWidget(b)
        col.addLayout(rest)

        slots = core.party.slots(s)
        left = core.party.swap_remaining(s)
        col.addWidget(label(f"Đội hình · {len(s['party'])}/{slots} ô", "head"))
        note = "Đội có 3 ô ngay từ đầu (Pháp sư mở khi hạ Phù thủy Morgra). Cho người vào ô trống thì không mất gì; "
        note += "cho nghỉ hoặc đổi người xong phải chờ 1 ngày mới đổi tiếp."
        if left:
            note += f" **Còn {core.fmt_time(left)} nữa mới đổi được.**"
        col.addWidget(label(note.replace("**", ""), "muted", wrap=True))
        if self.swap_out:
            col.addWidget(label(f"Chọn người vào thay {core.member(s, self.swap_out)['name']} ở danh sách bên dưới.", "gold", wrap=True))

        for o in core.party.roster_options(s):
            col.addWidget(self._card(s, o, slots, left))
        col.addStretch(1)
        self.scroll.setWidget(inner)

    def _card(self, s, o, slots, left):
        card = QFrame()
        card.setObjectName("card")
        card.setProperty("current", "true" if o["state"] == "party" else "false")
        row = QHBoxLayout(card)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(10)
        pic = QLabel()
        pic.setPixmap(hero_pixmap(o["cls"], 1.5))
        row.addWidget(pic)
        m = o["member"]
        if m:
            st = core.stats(s, m)
            title = f"{m['name']} · {o['label']} cấp {m['lv']}" + (" · nhân vật chính" if o["main"] else "")
            hp = "gục" if m["ko"] else f"HP {m['hp']}/{st['max_hp']}"
            detail = f"{hp} · ATK {st['atk']} · DEF {st['def']} · RES {st['res']} · DEX {st['dex']}"
        elif o["state"] == "new":
            title = f"{o['label']} · chưa chiêu mộ"
            lead = core.main_member(s)
            detail = f"Chiêu mộ sẽ được cấp {max(1, lead['lv'] - cfg.RECRUIT_LEVEL_GAP)}, tên ngẫu nhiên. " + cfg.CLASSES[o["cls"]]["blurb"]
        else:
            title = f"{o['label']} · chưa mở khóa"
            u = o["unlock"] or ""
            detail = f"Mở khi hạ boss khu {u[5:]}." if u.startswith("boss:") else u
        text = QVBoxLayout()
        text.addWidget(label(title, "cardTitle", wrap=True))
        text.addWidget(label(detail, "muted", wrap=True))
        row.addLayout(text, 1)

        st = o["state"]
        if st == "party" and not o["main"]:
            sw = QPushButton("Bỏ chọn" if self.swap_out == o["cls"] else "Đổi người")
            sw.setEnabled(left == 0)
            sw.clicked.connect(lambda _=False, c=o["cls"]: self._pick_out(c))
            lv = QPushButton("Cho nghỉ")
            lv.setObjectName("danger")
            lv.setEnabled(left == 0)
            lv.clicked.connect(lambda _=False, c=o["cls"]: self._do(f"party leave {c}"))
            row.addWidget(sw)
            row.addWidget(lv)
        elif st in ("bench", "new"):
            if self.swap_out:
                b = QPushButton("Vào thay")
                b.setObjectName("primary")
                b.clicked.connect(lambda _=False, c=o["cls"]: self._do(f"party swap {self.swap_out} {c}"))
                row.addWidget(b)
            else:
                b = QPushButton("Chiêu mộ" if st == "new" else "Vào đội")
                b.setObjectName("primary")
                b.setEnabled(len(s["party"]) < slots)
                b.setToolTip("" if len(s["party"]) < slots else "Đội đã đủ ô. Dùng Đổi người ở thành viên đang trong đội.")
                b.clicked.connect(lambda _=False, c=o["cls"]: self._do(f"party join {c}"))
                row.addWidget(b)
        return card
