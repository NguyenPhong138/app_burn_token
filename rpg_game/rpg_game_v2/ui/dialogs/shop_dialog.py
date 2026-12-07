"""Cửa hàng: phía trên bán vật phẩm, phía dưới nâng cấp trang bị (mỗi thành viên một cột)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSpinBox,
                               QVBoxLayout, QWidget)

from game import config as cfg
from game import core
from ..widgets import label, hero_pixmap


class ShopDialog(QDialog):
    """run(cmd) là hàm của cửa sổ chính để chạy lệnh (ghi nhật ký, lưu, cập nhật giao diện)."""

    def __init__(self, parent, state_getter, run):
        super().__init__(parent)
        self.setWindowTitle("Cửa hàng")
        self.setModal(True)
        self.setMinimumSize(900, 640)
        self.state_getter, self.run = state_getter, run
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)
        head = QHBoxLayout()
        head.addWidget(label("Cửa hàng", "name"))
        head.addStretch(1)
        self.gold = label("", "gold")
        head.addWidget(self.gold)
        lay.addLayout(head)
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
        self._build()

    def _build(self):
        s = self.state_getter()
        self.gold.setText(f"{s['gold']} vàng")
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setSpacing(10)

        col.addWidget(label("Vật phẩm", "head"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        for r, it in enumerate(core.town.item_rows(s)):
            grid.addWidget(label(it["name"]), r, 0)
            grid.addWidget(label(it["desc"], "muted", wrap=True), r, 1)
            grid.addWidget(label(f"{it['price']}g · có {it['have']}", "gold"), r, 2)
            spin = QSpinBox()
            spin.setRange(1, 99)
            spin.setFixedWidth(72)
            spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(spin, r, 3)
            b = QPushButton("Mua")
            b.setObjectName("primary")
            b.setEnabled(it["can"])
            b.clicked.connect(lambda _=False, k=it["id"], sp=spin: self._do(f"buy {k} {sp.value()}"))
            grid.addWidget(b, r, 4)
        grid.setColumnStretch(1, 1)
        col.addLayout(grid)

        col.addWidget(label("Nâng cấp trang bị", "head"))
        col.addWidget(label(f"Giá nâng = giá món mới trừ {round(cfg.SELL_REFUND * 100)}% giá món cũ. Bậc tối đa hiện tại: "
                            f"{core.shop_tier_cap(s)}. Bậc 4 mở khi hạ boss Bình thường, bậc 5 khi hạ boss Cựu binh.",
                            "muted", wrap=True))
        cols = QHBoxLayout()
        cols.setSpacing(10)
        for m in core.party_members(s):
            cols.addWidget(self._member_col(s, m), 1)
        col.addLayout(cols)
        col.addStretch(1)
        self.scroll.setWidget(inner)

    def _member_col(self, s, m):
        box = QFrame()
        box.setObjectName("card")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)
        head = QHBoxLayout()
        pic = QLabel()
        pic.setPixmap(hero_pixmap(m["cls"], 1))
        head.addWidget(pic)
        head.addWidget(label(f"{m['name']}\n{core.CLASSES[m['cls']]['label']} · cấp {m['lv']}", "cardTitle"), 1)
        lay.addLayout(head)
        for r in core.town.gear_rows(s, m):
            lay.addWidget(label(f"{r['slot_name']} · bậc {r['tier']}", "head"))
            lay.addWidget(label(f"{r['cur']}" + (f"\n{r['cur_stats']}" if r["cur_stats"] else ""), wrap=True))
            if r["next"]:
                lay.addWidget(label(f"Lên: {r['next']}\n{r['next_stats']}", "muted", wrap=True))
            if r["state"] == "max":
                b = QPushButton("Đã tối đa")
                b.setEnabled(False)
            elif r["state"] == "locked":
                b = QPushButton("Chưa mở bậc này")
                b.setEnabled(False)
            else:
                b = QPushButton(f"Nâng cấp ({r['cost']}g)")
                b.setObjectName("primary")
                b.setEnabled(r["state"] == "ok")
                b.clicked.connect(lambda _=False, c=m["cls"], sl=r["slot"]: self._do(f"gear {c} {sl}"))
            lay.addWidget(b)
        lay.addStretch(1)
        return box
