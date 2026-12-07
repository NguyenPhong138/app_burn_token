"""Chạy mọi bài kiểm thử: python tests/run_all.py"""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
failed = 0
for name in ("test_engine.py", "test_storage.py", "test_crop.py"):
    r = subprocess.run([sys.executable, os.path.join(here, name)])
    failed += r.returncode != 0
print("TẤT CẢ ĐỀU QUA" if not failed else f"{failed} bộ test lỗi")
sys.exit(1 if failed else 0)
