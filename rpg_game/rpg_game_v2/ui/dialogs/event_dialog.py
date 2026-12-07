"""Hộp sự kiện D20: bối cảnh, mỗi thành viên một phương án (điểm cộng, DC, tỉ lệ, được / mất), và Bỏ qua."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QPushButton, QVBoxLayout

from game import config as cfg
from game import core
from ..theme import C
from ..widgets import label


class EventDialog(QDialog):
    """Sau exec(): choice là class người ra tay, "skip" để bỏ qua, hoặc None nếu đóng (sự kiện vẫn chờ)."""

    def __init__(self, parent, s):
        super().__init__(parent)
        ev = cfg.EVENTS[s["event"]["id"]]
        self.setWindowTitle("Sự kiện")
        self.setModal(True)
        self.setMinimumWidth(640)
        self.choice = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)
        lay.addWidget(label(ev["title"], "name"))
        lay.addWidget(label(ev["scene"], wrap=True))
        j = s["journey"]
        notes = []
        if j["check"]:
            notes.append(f"lần này {j['check']:+d}")
        if j["adv"]:
            notes.append("lợi thế (tung 2 lấy cao)" if j["adv"] > 0 else "bất lợi (tung 2 lấy thấp)")
        hint = "Chọn ai ra tay: tung D20 + điểm cộng, bằng hoặc vượt DC là thành công. Tung 20 luôn được, tung 1 luôn hỏng."
        if notes:
            hint += " Đang có: " + ", ".join(notes) + "."
        lay.addWidget(label(hint, "muted", wrap=True))
        for r in core.explore.event_options(s):
            card = QFrame()
            card.setObjectName("card")
            card.setProperty("current", "false")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            col = QVBoxLayout()
            col.setSpacing(3)
            extra = f" {r['extra']:+d}" if r["extra"] else ""
            head = label(f"{html.escape(r['name'])} · {r['label']} · D20 +{r['bonus']}{extra} vs DC {r['dc']} · "
                         f"<b style='color:{C['brass']}'>{r['chance']}%</b>", "cardTitle")
            head.setTextFormat(Qt.TextFormat.RichText)
            col.addWidget(head)
            col.addWidget(label(r["do"], wrap=True))
            res = label(f"<span style='color:#7fb56b'>✓ {html.escape(r['ok_fx'])}</span>"
                        f"<br><span style='color:#c8584f'>✕ {html.escape(r['fail_fx'])}</span>", "muted", wrap=True)
            res.setTextFormat(Qt.TextFormat.RichText)
            col.addWidget(res)
            row.addLayout(col, 1)
            b = QPushButton("Gục" if r["ko"] else "Ra tay")
            b.setObjectName("primary")
            b.setEnabled(not r["ko"])
            b.clicked.connect(lambda _=False, c=r["cls"]: self._pick(c))
            row.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            lay.addWidget(card)
        bottom = QHBoxLayout()
        skip = QPushButton("Bỏ qua sự kiện")
        skip.clicked.connect(lambda _=False: self._pick("skip"))
        later = QPushButton("Để sau")
        later.setToolTip("Đóng hộp này; sự kiện vẫn chờ, bấm Sự kiện đang chờ để mở lại")
        later.clicked.connect(self.reject)
        bottom.addWidget(skip)
        bottom.addStretch(1)
        bottom.addWidget(later)
        lay.addLayout(bottom)

    def _pick(self, c):
        self.choice = c
        self.accept()
