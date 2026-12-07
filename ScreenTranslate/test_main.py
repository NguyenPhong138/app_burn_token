"""Tự kiểm tra phần logic. Chạy: python test_main.py [--online]"""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication

import main


def test_logic():
    assert main.has_english("Start Game")
    assert not main.has_english("123 / 45")
    data = [[["Xin chào\n", "Hello\n"], ["Thế giới", "World"]], None, "en"]
    assert main.parse_google(data) == "Xin chào\nThế giới"

    assert list(main.chunk_lines(["aaa", "bbb", "c"], max_chars=8)) == [["aaa", "bbb"], ["c"]]

    fake = {"A\nB": "a\nb", "C\nD": "cd", "C": "c", "D": "d"}.__getitem__
    assert main.translate_lines(["A", "B"], fake) == ["a", "b"]
    assert main.translate_lines(["C", "D"], fake) == ["c", "d"]  # Google gộp dòng -> dịch lẻ

    split = [(21, 28, 209, 58, "Press any k"), (205, 30, 290, 56, "key to continue"),
             (22, 110, 317, 56, "Quest completed")]
    assert main.merge_line_items(split) == [(21, 28, 474, 58, "Press any key to continue"),
                                            (22, 110, 317, 56, "Quest completed")]
    far = [(0, 0, 100, 20, "HP"), (500, 0, 100, 20, "MP")]  # cùng hàng nhưng xa: giữ riêng
    assert main.merge_line_items(far) == far
    near = [(0, 0, 100, 20, "New"), (105, 2, 80, 20, "Game")]
    assert main.merge_line_items(near)[0][4] == "New Game"

    img = QImage(5, 3, QImage.Format.Format_RGB32)  # rộng lẻ để có padding mỗi dòng
    img.fill(QColor(10, 20, 30))
    bgr = main.qimage_to_bgr(img)
    assert bgr.shape == (3, 5, 3) and tuple(bgr[2, 4]) == (30, 20, 10)

    base = QImage(200, 60, QImage.Format.Format_RGB32)
    base.fill(Qt.GlobalColor.white)
    out = main.render_translation(base, [((10, 10, 100, 30, "Hi"), "Xin chào")])
    assert out.size() == base.size() and out.pixelColor(12, 12) != QColor(Qt.GlobalColor.white)
    assert base.pixelColor(12, 12) == QColor(Qt.GlobalColor.white)  # ảnh gốc không bị vẽ đè


def test_online():
    img = QImage(900, 200, QImage.Format.Format_RGB32)
    img.fill(Qt.GlobalColor.black)
    painter = QPainter(img)
    painter.setPen(Qt.GlobalColor.white)
    font = QFont("Arial")
    font.setPixelSize(40)
    painter.setFont(font)
    painter.drawText(30, 70, "Press any key to continue")
    painter.drawText(30, 150, "Quest completed")
    painter.end()

    from rapidocr import RapidOCR

    items = main.ocr_items(RapidOCR(), main.qimage_to_bgr(img))
    print("OCR:", items)
    assert len(items) == 2
    texts = main.translate_lines([item[4] for item in items])
    print("Dịch:", texts)
    assert len(texts) == 2 and all(texts)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252, không in được tiếng Việt
    app = QApplication(sys.argv)
    test_logic()
    if "--online" in sys.argv:
        test_online()
    print("OK")
