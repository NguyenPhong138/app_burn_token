#!/usr/bin/env python3
"""Gộp index.html + style.css + game.js + pieces-png/ thành all_in_one.html (một file, chạy offline).

Cách dùng (trong thư mục Chess):
    python build_all_in_one.py
Sau khi chạy, mở all_in_one.html bằng Chrome hoặc Edge.
"""
import base64
import json
import pathlib

root = pathlib.Path(__file__).resolve().parent
html = (root / "index.html").read_text(encoding="utf-8")
css = (root / "style.css").read_text(encoding="utf-8")
js = (root / "game.js").read_text(encoding="utf-8")

# Nhúng toàn bộ ảnh quân cờ dưới dạng data URI, game.js tra cứu qua window.ART_EMBED
embed = {}
for png in sorted((root / "pieces-png").glob("*.png")):
    embed[png.name] = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode("ascii")

link = '<link rel="stylesheet" href="style.css">'
script = '<script src="game.js"></script>'
for needle in (link, script):
    if needle not in html:
        raise SystemExit(f"Không tìm thấy {needle} trong index.html")
if "</script" in js or "</style" in css:
    raise SystemExit("game.js/style.css chứa chuỗi đóng thẻ, không nhúng an toàn")

out = html.replace(link, f"<style>\n{css}\n</style>")
out = out.replace(
    script,
    "<script>window.ART_EMBED = " + json.dumps(embed, ensure_ascii=False) + ";</script>\n"
    f"<script>\n{js}\n</script>",
)
(root / "all_in_one.html").write_text(out, encoding="utf-8")
print(f"Đã tạo all_in_one.html ({len(out)//1024} KB, {len(embed)} ảnh)")
