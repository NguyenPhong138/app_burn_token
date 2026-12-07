"""Màu và stylesheet chung cho toàn giao diện."""
from string import Template

C = dict(bg="#0e1316", panel="#151c20", panel2="#1b242a", line="#2a373e", fg="#ddd8ca", muted="#8d9998",
         brass="#d3a64b", hp="#c8584f", mp="#5b90d2", exp="#7fb56b", bold="#f0e3bd", arts="#b48cf0")
MONO = "Consolas, 'JetBrains Mono', 'Courier New', monospace"
SERIF = "'Almendra', 'Palatino Linotype', Georgia, serif"

QSS = Template("""
* { color: $fg; font-family: 'Segoe UI', 'Alegreya Sans', sans-serif; font-size: 14px; }
QMainWindow, QWidget#root { background: $bg; }
QFrame#side, QFrame#right { background: $panel; border: 0; }
QFrame#side { border-right: 1px solid $line; }
QFrame#right { border-left: 1px solid $line; }
QFrame#dock { background: $panel2; border-top: 1px solid $line; }
QFrame#title { background: $panel2; border-bottom: 1px solid $line; }
QFrame#sceneBox { background: #0b0f11; border-bottom: 1px solid $line; }
QLabel#titleText { font-family: $mono; font-size: 13px; font-weight: 600; }
QLabel#titleWhere { font-family: $mono; font-size: 12px; color: $muted; }
QLabel#name { font-family: $serif; font-size: 24px; font-weight: bold; }
QLabel#head { font-family: $serif; font-size: 15px; color: $brass; }
QLabel#muted, QLabel#barLabel { color: $muted; }
QLabel#barLabel, QLabel#barValue { font-family: $mono; font-size: 12px; }
QLabel#gold { color: $brass; font-family: $mono; }
QLabel#tileCap { color: $muted; font-family: $mono; font-size: 11px; }
QLabel#tileVal { font-family: $mono; font-size: 15px; font-weight: 600; }
QLabel#tileVal[buffed="true"] { color: $brass; }
QFrame#tile { border: 1px solid $line; border-radius: 3px; }
QFrame#enemy { border: 1px solid $line; border-radius: 4px; background: $panel2; }
QFrame#enemy[current="true"] { border: 1px solid $hp; }
QLabel#enemyName { font-family: $serif; font-size: 18px; }
QLabel#lockOn { color: $hp; font-family: $mono; font-size: 16px; font-weight: 600; }
QLabel#lockOff { color: $exp; font-family: $mono; font-size: 14px; }
QProgressBar { background: $bg; border: 1px solid $line; border-radius: 2px; }
QProgressBar#hp::chunk, QProgressBar#ehp::chunk { background: $hp; }
QProgressBar#mp::chunk { background: $mp; }
QProgressBar#exp::chunk { background: $exp; }
QTextBrowser { background: $panel; border: 0; padding: 8px; font-size: 14px; }
QLineEdit { background: $bg; border: 1px solid $line; border-radius: 4px; padding: 6px 8px; font-size: 15px; }
QSpinBox { background: $bg; border: 1px solid $line; border-radius: 4px; padding: 0 2px; font-size: 14px; min-height: 26px; }
QSpinBox::up-button, QSpinBox::down-button { width: 16px; }
QLineEdit:focus { border: 1px solid $brass; }
QPushButton { background: $panel; border: 1px solid $line; border-radius: 3px; padding: 4px 10px; font-size: 13px; }
QPushButton:hover { border-color: $brass; color: $brass; }
QPushButton:disabled { color: #56605f; border-color: #222c31; }
QPushButton#action { padding: 9px 12px; font-size: 14px; font-weight: 600; }
QPushButton#battle { padding: 9px 12px; font-size: 14px; font-weight: 600; border-color: $hp; }
QPushButton#town { padding: 8px 10px; font-size: 13px; font-weight: 600; text-align: left; }
QPushButton#auto:checked { background: $exp; color: $bg; border-color: $exp; }
QFrame#townCol { background: $panel2; border-left: 1px solid $line; }
QLabel#turn { color: $brass; font-weight: 600; font-size: 14px; }
QFrame#member { background: $panel2; border: 1px solid $line; border-radius: 4px; }
QFrame#member[sel="true"] { border: 1px solid $brass; }
QFrame#member[active="true"] { border: 2px solid $brass; }
QLabel#memberName { font-weight: 600; font-size: 13px; }
QFrame#classCard { background: $panel; border: 1px solid $line; border-radius: 6px; }
QFrame#classCard[checked="true"] { border: 2px solid $brass; background: $panel2; }
QLabel#cardHead { color: $brass; font-family: $serif; font-size: 16px; }
QPushButton#battle:hover { background: $hp; color: $bg; }
QPushButton#skill { padding: 9px 14px; font-size: 13px; border-color: $brass; }
QPushButton#potion { padding: 9px 10px; font-size: 13px; border-color: $exp; }
QPushButton#plus { padding: 0 6px; min-width: 18px; font-family: $mono; font-weight: bold; color: $brass; border-color: $brass; }
QPushButton#small { padding: 2px 8px; font-size: 12px; }
QPushButton#danger { border-color: $hp; color: $hp; }
QPushButton#danger:hover { background: $hp; color: $bg; }
QPushButton#primary { background: $brass; color: #1a1507; border: 0; font-weight: bold; padding: 7px 16px; }
QPushButton#primary:disabled { background: #4a4230; color: #1a1507; }
QDialog { background: $bg; }
QFrame#card { background: $panel; border: 1px solid $line; border-radius: 4px; }
QFrame#card[current="true"] { border: 1px solid $brass; }
QLabel#cardTitle { font-family: $serif; font-size: 17px; }
QLabel#avatar { border: 1px solid $line; }
QLabel#sideName { font-family: $serif; font-size: 19px; font-weight: bold; }
QScrollArea { border: 0; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QToolTip { background: $panel2; color: $fg; border: 1px solid $line; padding: 4px; }
""").substitute(C, mono=MONO, serif=SERIF)
