"""Dán ảnh chụp màn hình (Ctrl+V), dịch chữ tiếng Anh trong ảnh sang tiếng Việt.

Cố ý không chụp màn hình, không bắt phím toàn cục, không phủ lên game:
anti-cheat (ACE của Wuthering Waves) có thể coi các việc đó là tool bên thứ ba.
"""
import json
import re
import sys
import urllib.parse
import urllib.request

import numpy as np
from PySide6.QtCore import QObject, QRect, Qt, QThread, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import QApplication, QLabel, QPlainTextEdit, QSizePolicy, QVBoxLayout, QWidget

MIN_SCORE = 0.5
MIN_FONT_PX = 10
GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
GOOGLE_MAX_CHARS = 4000  # Google cắt khoảng 5000 ký tự mỗi lần, chừa khoảng an toàn
TIMEOUT_S = 10
HINT = "Chụp bằng Win+Shift+S, rồi bấm Ctrl+V vào cửa sổ này để dịch."


def has_english(text):
    return bool(re.search(r"[A-Za-z]{2,}", text))


def parse_google(data):
    return "".join(seg[0] for seg in data[0] if seg and seg[0])


def google_translate(text):
    query = urllib.parse.urlencode({"client": "gtx", "sl": "en", "tl": "vi", "dt": "t"})
    body = urllib.parse.urlencode({"q": text}).encode()
    request = urllib.request.Request(
        f"{GOOGLE_URL}?{query}", data=body, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        return parse_google(json.loads(response.read().decode("utf-8")))


def chunk_lines(lines, max_chars=GOOGLE_MAX_CHARS):
    chunk, size = [], 0
    for line in lines:
        if chunk and size + len(line) + 1 > max_chars:
            yield chunk
            chunk, size = [], 0
        chunk.append(line)
        size += len(line) + 1
    if chunk:
        yield chunk


def translate_lines(lines, translate=google_translate):
    """Dịch cả khối trong một request; nếu Google gộp/tách dòng thì dịch lại từng dòng."""
    result = []
    for chunk in chunk_lines(lines):
        parts = [p.strip() for p in translate("\n".join(chunk)).split("\n")]
        if len(parts) != len(chunk):
            parts = [translate(line).strip() for line in chunk]
        result.extend(parts)
    return result


def qimage_to_bgr(image):
    img = image.convertToFormat(QImage.Format.Format_BGR888)
    width, height, stride = img.width(), img.height(), img.bytesPerLine()
    rows = np.frombuffer(img.constBits(), np.uint8).reshape(height, stride)
    return rows[:, : width * 3].reshape(height, width, 3).copy()


def ocr_items(engine, bgr):
    """Trả về [(x, y, w, h, text)] theo pixel ảnh, chỉ giữ dòng tiếng Anh đủ tin cậy."""
    output = engine(bgr)
    if output.boxes is None:
        return []
    items = []
    for box, text, score in zip(output.boxes, output.txts, output.scores):
        if score < MIN_SCORE or not has_english(text):
            continue
        xs, ys = box[:, 0], box[:, 1]
        x, y = int(xs.min()), int(ys.min())
        items.append((x, y, int(xs.max()) - x, int(ys.max()) - y, text))
    return merge_line_items(items)


def join_text(left, right, is_overlapping):
    """Ghép hai mảnh; nếu box chồng nhau thì bỏ phần chữ OCR đọc lặp ("any k" + "key")."""
    if is_overlapping:
        for size in range(min(len(left), len(right)), 0, -1):
            if left.endswith(right[:size]):
                return left + right[size:]
    return f"{left} {right}"


def merge_line_items(items):
    """RapidOCR hay tách một dòng thành nhiều box; dịch rời từng mảnh sẽ sai nghĩa."""
    merged = []
    for x, y, w, h, text in sorted(items, key=lambda item: (item[1], item[0])):
        for i, (mx, my, mw, mh, mtext) in enumerate(merged):
            shared_height = min(y + h, my + mh) - max(y, my)
            gap = x - (mx + mw)
            if shared_height > 0.5 * min(h, mh) and -mw < gap < 0.6 * min(h, mh):
                left, top = min(x, mx), min(y, my)
                right, bottom = max(x + w, mx + mw), max(y + h, my + mh)
                merged[i] = (left, top, right - left, bottom - top,
                             join_text(mtext, text, gap < 0))
                break
        else:
            merged.append((x, y, w, h, text))
    return merged


def fit_font(base, text, rect):
    """Thu nhỏ chữ cho vừa chiều ngang ô gốc, không nhỏ hơn MIN_FONT_PX."""
    font = QFont(base)
    size = max(MIN_FONT_PX, int(rect.height() * 0.8))
    font.setPixelSize(size)
    while size > MIN_FONT_PX and QFontMetrics(font).horizontalAdvance(text) > rect.width():
        size -= 1
        font.setPixelSize(size)
    return font


class Worker(QObject):
    done = Signal(list)
    failed = Signal(str)

    def __init__(self):
        super().__init__()
        self.engine = None

    def run(self, image):
        try:
            if self.engine is None:
                from rapidocr import RapidOCR  # nạp model mất vài giây, chỉ làm lần đầu

                self.engine = RapidOCR()
            items = ocr_items(self.engine, qimage_to_bgr(image))
            texts = translate_lines([item[4] for item in items]) if items else []
            self.done.emit([(item, vi) for item, vi in zip(items, texts)])
        except Exception as exc:  # biên luồng: lỗi gì cũng phải báo về, nếu không app kẹt busy
            self.failed.emit(f"{type(exc).__name__}: {exc}")


def render_translation(image, pairs):
    """Vẽ chữ Việt đè lên đúng vị trí chữ Anh trên một bản sao của ảnh."""
    result = image.convertToFormat(QImage.Format.Format_RGB32)
    painter = QPainter(result)
    painter.setPen(Qt.GlobalColor.white)
    for (x, y, w, h, _en), vi in pairs:
        rect = QRect(x, y, w, h)
        font = fit_font(QFont("Segoe UI"), vi, rect)
        # tiếng Việt thường dài hơn: nới ô sang phải thay vì cắt chữ
        width = max(w, QFontMetrics(font).horizontalAdvance(vi) + 4)
        box = QRect(x, y, width, h)
        painter.fillRect(box, QColor(0, 0, 0, 220))
        painter.setFont(font)
        painter.drawText(box, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, vi)
    painter.end()
    return result


class Window(QWidget):
    request = Signal(QImage)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dịch ảnh chụp màn hình")
        self.resize(1000, 700)
        self.pixmap = None
        self.source = None
        self.is_busy = False

        self.status = QLabel(HINT)
        self.view = QLabel()
        self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view.setMinimumSize(1, 1)  # cho phép thu nhỏ cửa sổ dưới cỡ ảnh
        self.view.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.text = QPlainTextEdit(readOnly=True)
        self.text.setMaximumHeight(160)
        layout = QVBoxLayout(self)
        layout.addWidget(self.status)
        layout.addWidget(self.view, 1)
        layout.addWidget(self.text)

        self.worker_thread = QThread(self)
        self.worker = Worker()
        self.worker.moveToThread(self.worker_thread)
        self.request.connect(self.worker.run)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker_thread.start()

        QShortcut(QKeySequence.StandardKey.Paste, self, self.paste)

    def paste(self):
        if self.is_busy:
            return
        image = QApplication.clipboard().image()
        if image.isNull():
            self.status.setText("Clipboard chưa có ảnh. " + HINT)
            return
        self.is_busy = True
        self.source = image
        self.show_image(image)
        self.text.clear()
        self.status.setText("Đang dịch... (lần đầu chậm vài giây vì nạp model OCR)")
        self.request.emit(image)

    def on_done(self, pairs):
        self.is_busy = False
        if not pairs:
            self.status.setText("Không thấy chữ tiếng Anh trong ảnh. " + HINT)
            return
        self.show_image(render_translation(self.source, pairs))
        self.text.setPlainText("\n".join(f"{item[4]}  →  {vi}" for item, vi in pairs))
        self.status.setText(f"Đã dịch {len(pairs)} dòng. " + HINT)

    def on_failed(self, error):
        self.is_busy = False
        self.status.setText(f"Lỗi dịch, kiểm tra mạng rồi bấm Ctrl+V lại. ({error})")

    def show_image(self, image):
        self.pixmap = QPixmap.fromImage(image)
        self.fit_view()

    def fit_view(self):
        if self.pixmap is not None:
            self.view.setPixmap(self.pixmap.scaled(
                self.view.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_view()

    def closeEvent(self, event):
        self.worker_thread.quit()
        self.worker_thread.wait()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
