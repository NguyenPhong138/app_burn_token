"""Cửa sổ chính: thanh trái (đội), giữa (khung cảnh, nhật ký + cột nút thị trấn, thanh nút), thanh phải (đối thủ).
Điều phối lệnh, hoạt cảnh, chọn mục tiêu và Tự động đánh."""
from PySide6.QtCore import QSize, QTimer
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QMainWindow, QPushButton, QVBoxLayout, QWidget

from game import config as cfg
from game import core, storage
from .action_bar import ActionBar, TownColumn
from .dialogs.area_dialog import AreaDialog
from .dialogs.crop_dialog import CropDialog
from .dialogs.event_dialog import EventDialog
from .dialogs.inn_dialog import InnDialog
from .dialogs.new_character import NewCharacterDialog
from .dialogs.shop_dialog import ShopDialog
from .dialogs.slot_dialog import SlotDialog
from .log_view import LogView
from .right_panel import RightPanel
from .scene.scene_view import VIEW_H, SceneView
from .side_panel import SidePanel
from .widgets import label, make_avatar

AUTO_DELAY_MS = 350   # nghỉ giữa các lượt khi Tự động đánh


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("rpg.exe")
        self.resize(1400, 860)
        self.setMinimumSize(1180, 700)
        self.slot = None
        self.state = core.new_game()
        self.busy = False
        self.auto_on = False
        self._was_locked = False
        self._avatar_key = None
        self._save_warned = False
        self._gen = 0   # đổi slot thì tăng, để bỏ các lượt tự động đang hẹn giờ của slot cũ

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_title())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.side = SidePanel(self.add_point, self.upgrade_skill, self.pick_avatar, self._avatar_pixmap)
        body.addWidget(self.side)

        center = QVBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(0)
        box = QFrame()
        box.setObjectName("sceneBox")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        self.scene = SceneView()
        self.scene.setMinimumHeight(VIEW_H * 2)   # luôn đủ chỗ phóng 2 lần, trong trận hay ngoài trận
        self.scene.on_target = self.set_target
        bl.addWidget(self.scene)
        center.addWidget(box, 3)
        mid = QHBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.setSpacing(0)
        self.log = LogView()
        mid.addWidget(self.log, 1)
        self.town = TownColumn(self)
        mid.addWidget(self.town)
        center.addLayout(mid, 2)
        self.actions = ActionBar(self)
        center.addWidget(self.actions)
        body.addLayout(center, 1)

        self.right = RightPanel(self.set_target)
        body.addWidget(self.right)
        outer.addLayout(body, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)
        self._refresh()

    def _build_title(self):
        title = QFrame()
        title.setObjectName("title")
        tl = QHBoxLayout(title)
        tl.setContentsMargins(14, 7, 14, 7)
        tl.addWidget(label("rpg.exe", "titleText"))
        tl.addStretch(1)
        self.where = label("Aldenmere", "titleWhere")
        tl.addWidget(self.where)
        self.slot_lbl = label("", "titleWhere")
        tl.addWidget(self.slot_lbl)
        b = QPushButton("Đổi slot")
        b.setObjectName("small")
        b.clicked.connect(lambda _=False: self.open_slots())
        tl.addWidget(b)
        return title

    # ---------- chạy lệnh ----------
    def command(self, cmd, shown=None):
        """Chạy một lệnh engine, diễn hoạt cảnh rồi mới hiện tin nhắn và cập nhật giao diện."""
        if self.busy or self.slot is None:
            return
        if shown:
            self.log.me(shown)
        out = core.exec_command(self.state, cmd)
        evs = core.events.drain()
        if not evs:
            self._after(out)
            return
        self._set_busy(True)
        self.scene.play(evs, lambda: self._after(out))

    def go(self):
        """Đi tiếp: tới ngã ba (engine chọn 3 loại đường), khung cảnh vẽ 3 nhánh."""
        if self.busy or self.slot is None:
            return
        self.command("go", "Đi tiếp")

    def take_path(self, n):
        s = self.state
        if self.busy or not s.get("fork"):
            return
        kind = s["fork"][n - 1]
        self.command(f"path {n}", f"Đi hướng {cfg.FORK_DIRS[n - 1]} ({cfg.PATHS[kind]['label']})")

    def open_event(self):
        s = self.state
        if self.busy or not s.get("event") or s.get("battle"):
            return
        dlg = EventDialog(self, s)
        if dlg.exec() and dlg.choice:
            if dlg.choice == "skip":
                self.command("choose skip", "Bỏ qua sự kiện")
            else:
                m = core.member(s, dlg.choice)
                self.command(f"choose {dlg.choice}", f"{m['name']} ra tay")

    def hunt(self, boss):
        if self.busy or self.slot is None:
            return
        cmd = "boss" if boss else "hunt"
        if core.lock_remaining(self.state) > 0:
            self.command(cmd)
            return
        self.log.me("Đánh boss" if boss else "Đi săn")
        self._set_busy(True)
        self.scene.walk(lambda: self._start_fight(cmd))

    def _start_fight(self, cmd):
        out = core.exec_command(self.state, cmd)
        self.scene.play(core.events.drain(), lambda: self._after(out))

    def _after(self, out):
        self.log.gm(out)
        self._was_locked = core.lock_remaining(self.state) > 0
        self._save()
        self._set_busy(False)
        self.scene.sync(self.state)
        self._schedule_auto()
        if self.state.get("event") and not self.state.get("battle"):
            QTimer.singleShot(0, self.open_event)   # vừa gặp sự kiện: mở hộp chọn ngay

    def _set_busy(self, on):
        self.busy = on
        self._refresh()

    # ---------- tự động đánh và mục tiêu ----------
    def toggle_auto(self, on):
        self.auto_on = bool(on)
        self._refresh()
        self._schedule_auto()

    def _schedule_auto(self):
        if self.auto_on and self.state.get("battle") and core.auto_allowed(self.state) and not self.busy:
            gen = self._gen
            QTimer.singleShot(AUTO_DELAY_MS, lambda: self._auto_step(gen))

    def _auto_step(self, gen):
        if gen != self._gen or not self.auto_on or self.busy or not self.state.get("battle"):
            return
        if core.combat.current_hero(self.state):
            self.command("auto")

    def set_target(self, i):
        if self.busy or not self.state.get("battle"):
            return
        core.exec_command(self.state, f"target {i}")
        self.scene.sync(self.state)
        self._refresh()

    # ---------- hành động ngoài trận ----------
    def add_point(self, cls, stat):
        self.command(f"add {cls} {stat}")

    def upgrade_skill(self, cls, i):
        self.command(f"upgrade {cls} {i + 1}")

    def open_shop(self):
        if self.busy or not self.state.get("main") or self.state["battle"]:
            return
        ShopDialog(self, lambda: self.state, self.command).exec()

    def open_inn(self):
        if self.busy or not self.state.get("main") or self.state["battle"]:
            return
        InnDialog(self, lambda: self.state, self.command).exec()
        self.scene.sync(self.state)
        self._refresh()

    def open_area(self):
        if self.busy or not self.state.get("main") or self.state["battle"]:
            return
        dlg = AreaDialog(self, self.state)
        if dlg.exec() and dlg.choice:
            n, d = dlg.choice
            self.command(f"area {n} {d}")

    def show_help(self):
        self.log.gm([core.HELP])

    def create_character(self):
        s = self.state
        dlg = NewCharacterDialog(self, s["name"])
        if not dlg.exec():
            self._refresh()
            return
        if s["setup"] == "class":
            s["name"] = dlg.name[:16]
        else:
            core.exec_command(s, dlg.name)
        out = core.exec_command(s, dlg.cls)
        core.events.drain()
        self.log.gm(out)
        self._save()
        self.scene.sync(s)
        self._refresh()

    # ---------- hiển thị ----------
    def _refresh(self):
        s = self.state
        self._refresh_avatar()
        active = core.combat.current_hero(s) if s.get("battle") else None
        self.side.refresh(s, self.busy, active)
        self.right.refresh(s)
        self.actions.refresh(s, self.busy, self.auto_on)
        self.town.refresh(s, self.busy)
        self._update_camp()
        if s.get("main"):
            self.where.setText(core.area_label(s) + (" · đang chiến đấu" if s["battle"] else ""))
        else:
            self.where.setText("Aldenmere")

    def _update_camp(self):
        s = self.state
        left = core.lock_remaining(s) if s.get("main") and s["lock_reason"] == "death" and not s["battle"] else 0
        self.scene.set_camp(left)

    def _tick(self):
        if not self.state.get("main"):
            return
        left = core.lock_remaining(self.state)
        self.right.refresh_lock(self.state)
        self._update_camp()
        if not self.busy and not self.state["battle"]:
            self.actions.refresh(self.state, self.busy, self.auto_on)
        if self._was_locked and left == 0:
            self.log.gm(["Cả đội đã hồi sức xong, có thể đánh tiếp."])
        self._was_locked = left > 0

    def _avatar_pixmap(self, size):
        lead = core.main_member(self.state) if self.state.get("main") else None
        return make_avatar(self.slot, self.state["name"], lead["cls"] if lead else None, size)

    def _refresh_avatar(self):
        path = storage.avatar_path(self.slot) if self.slot else None
        try:
            stamp = path.stat().st_mtime_ns if path is not None and path.exists() else 0
        except OSError:
            stamp = 0
        key = (self.slot, self.state["name"], self.state.get("main"), stamp)
        if key != self._avatar_key:
            self._avatar_key = key
            self.side.avatar.setPixmap(self._avatar_pixmap(64))

    def pick_avatar(self):
        if self.slot is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Chọn ảnh đại diện", "", "Ảnh (*.jpg *.jpeg *.png *.bmp *.webp *.gif);;Tất cả (*)")
        if not path:
            return
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        size = reader.size()
        if size.isValid() and max(size.width(), size.height()) > 3000:
            k = 3000 / max(size.width(), size.height())
            reader.setScaledSize(QSize(int(size.width() * k), int(size.height() * k)))
        img = reader.read()
        if img.isNull():
            self.log.gm(["Không đọc được ảnh này. Hãy chọn file jpg, png, bmp hoặc webp."])
            return
        dlg = CropDialog(self, img)
        if dlg.exec() and dlg.result_image is not None:
            storage.avatars_dir().mkdir(parents=True, exist_ok=True)
            if dlg.result_image.save(str(storage.avatar_path(self.slot)), "PNG"):
                self._avatar_key = None
                self._refresh()
            else:
                self.log.gm(["Không lưu được ảnh đại diện. Kiểm tra quyền ghi vào thư mục lưu."])

    # ---------- slot ----------
    def start(self):
        storage.migrate_legacy()
        dlg = SlotDialog(self, current=None, last=storage.last_slot())
        dlg.exec()
        if dlg.chosen is None:
            self.close()
            return False
        self._load_slot(dlg.chosen)
        return True

    def open_slots(self):
        if self.slot is None or self.busy:
            return
        dlg = SlotDialog(self, current=self.slot)
        dlg.exec()
        if dlg.chosen is not None:
            self._switch(dlg.chosen, discard_current=dlg.deleted_current)
        elif dlg.deleted_current:
            self._switch(self.slot, discard_current=True)

    def _switch(self, n, discard_current=False):
        if self.slot is not None and not discard_current:
            self._save()
        self._load_slot(n)

    def _load_slot(self, n):
        core.events.drain()
        self._gen += 1
        self.auto_on = False
        self.slot = n
        self.state = storage.load_slot(n) or core.new_game()
        storage.set_last_slot(n)
        self._was_locked = core.lock_remaining(self.state) > 0
        self.log.clear()
        self.slot_lbl.setText(f"Slot {n}")
        self.log.gm(core.greeting(self.state))
        self.scene.sync(self.state)
        self._refresh()
        if self.state["setup"]:
            QTimer.singleShot(0, self.create_character)

    def _save(self):
        if self.slot is None:
            return
        if not storage.save_slot(self.slot, self.state) and not self._save_warned:
            self._save_warned = True
            self.log.gm([f"**Không lưu được tiến trình** vào {storage.base_dir()}. Kiểm tra ổ đĩa còn trống và quyền ghi."])
