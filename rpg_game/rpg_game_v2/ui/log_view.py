"""Khung nhật ký: hiện tin nhắn GM. Ký hiệu nhẹ: **đậm**, `mã`, khối ``` cho bảng canh cột."""
import html
import re

from PySide6.QtWidgets import QTextBrowser

from .theme import C, MONO


def _inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", rf'<b style="color:{C["bold"]}">\1</b>', t)
    t = re.sub(r"`([^`]+)`", rf'<span style="font-family:{MONO};color:{C["brass"]}">\1</span>', t)
    t = t.replace("phép", f'<span style="color:{C["arts"]}">phép</span>')
    return t


def fmt_gm(text):
    parts = text.split("```")
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            code = html.escape(part.strip("\n"), quote=False)
            out.append(f'<pre style="font-family:{MONO}; font-size:13px; background-color:{C["bg"]}; margin:4px 0">{code}</pre>')
        else:
            for line in part.split("\n"):
                if line:
                    out.append(f'<p style="margin:0 0 3px 0">{_inline(line)}</p>')
    return "".join(out)


def msg_html(kind, body_html):
    tag, color = ("Bạn", C["muted"]) if kind == "me" else ("GM", C["brass"])
    return (f'<table width="100%" cellspacing="0" cellpadding="3"><tr>'
            f'<td width="36" valign="top" style="color:{color}; font-family:{MONO}; font-size:12px">{tag}</td>'
            f'<td valign="top">{body_html}</td></tr></table>')


class LogView(QTextBrowser):
    MAX_BLOCKS = 600  # giữ nhật ký gọn, bỏ bớt dòng cũ

    def __init__(self):
        super().__init__()
        self.setOpenLinks(False)
        self.document().setMaximumBlockCount(self.MAX_BLOCKS)

    def add(self, kind, body_html):
        self.append(msg_html(kind, body_html))
        bar = self.verticalScrollBar()
        bar.setValue(bar.maximum())

    def me(self, text):
        self.add("me", f'<span style="color:{C["muted"]}">{html.escape(text)}</span>')

    def gm(self, lines):
        for t in lines:
            self.add("gm", fmt_gm(t))
