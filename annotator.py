import os
import json
from dataclasses import dataclass, asdict
from typing import List, Optional, Tuple

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPixmap, QPen, QPainter
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFileDialog, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QListWidget, QLineEdit, QMessageBox
)

SUPPORTED_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


@dataclass
class Box:
    label: str
    x1: float
    y1: float
    x2: float
    y2: float


class ImageCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)

        self.pixmap: Optional[QPixmap] = None
        self.img_path: Optional[str] = None

        self.boxes: List[Box] = []
        self.current_label: str = "element"

        self._dragging = False
        self._start: Optional[QPointF] = None
        self._end: Optional[QPointF] = None

    def load_image(self, path: str):
        pm = QPixmap(path)
        if pm.isNull():
            raise RuntimeError(f"Failed to load image: {path}")
        self.pixmap = pm
        self.img_path = path
        self.boxes = []
        self._dragging = False
        self._start = None
        self._end = None
        self.update()

    def set_label(self, label: str):
        self.current_label = label.strip() or "element"

    def set_boxes(self, boxes: List[Box]):
        self.boxes = boxes
        self.update()

    def mousePressEvent(self, event):
        if not self.pixmap or event.button() != Qt.LeftButton:
            return
        self._dragging = True
        self._start = QPointF(event.position())
        self._end = QPointF(event.position())
        self.update()

    def mouseMoveEvent(self, event):
        if not self.pixmap:
            return
        if self._dragging:
            self._end = QPointF(event.position())
            self.update()

    def mouseReleaseEvent(self, event):
        if not self.pixmap or event.button() != Qt.LeftButton:
            return
        if not self._dragging:
            return

        self._dragging = False
        self._end = QPointF(event.position())

        rect = self._current_rect()
        if rect:
            # Clamp and ensure min size
            x1, y1, x2, y2 = rect
            if abs(x2 - x1) >= 3 and abs(y2 - y1) >= 3:
                self.boxes.append(Box(self.current_label, x1, y1, x2, y2))

        self._start = None
        self._end = None
        self.update()

    def keyPressEvent(self, event):
        # Delete last box (simple MVP)
        if event.key() in (Qt.Key_Backspace, Qt.Key_Delete):
            if self.boxes:
                self.boxes.pop()
                self.update()

    def _current_rect(self) -> Optional[Tuple[float, float, float, float]]:
        if not self._start or not self._end:
            return None
        x1 = min(self._start.x(), self._end.x())
        y1 = min(self._start.y(), self._end.y())
        x2 = max(self._start.x(), self._end.x())
        y2 = max(self._start.y(), self._end.y())

        # Clamp to image bounds (as displayed)
        w = self.width()
        h = self.height()
        x1 = max(0, min(w, x1))
        x2 = max(0, min(w, x2))
        y1 = max(0, min(h, y1))
        y2 = max(0, min(h, y2))
        return (x1, y1, x2, y2)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.black)

        if not self.pixmap:
            painter.setPen(Qt.white)
            painter.drawText(self.rect(), Qt.AlignCenter, "Open a folder to start")
            return

        # Scale image to fit widget
        scaled = self.pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        # Center it
        xoff = (self.width() - scaled.width()) / 2
        yoff = (self.height() - scaled.height()) / 2
        painter.drawPixmap(int(xoff), int(yoff), scaled)

        # Important: boxes are in widget coordinates, but image is centered+scaled.
        # For an MVP, we annotate in *widget coordinates* and later convert to image coords.
        # We'll handle conversion in MainWindow using the same scaling math.

        # Draw boxes
        pen = QPen(Qt.green, 2)
        painter.setPen(pen)
        for b in self.boxes:
            painter.drawRect(QRectF(b.x1, b.y1, b.x2 - b.x1, b.y2 - b.y1))
            painter.drawText(QPointF(b.x1 + 4, b.y1 + 14), b.label)

        # Draw current drag box
        if self._dragging and self._start and self._end:
            pen2 = QPen(Qt.yellow, 2, Qt.DashLine)
            painter.setPen(pen2)
            rect = self._current_rect()
            if rect:
                x1, y1, x2, y2 = rect
                painter.drawRect(QRectF(x1, y1, x2 - x1, y2 - y1))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Local Bounding Box Annotator (Offline)")

        self.canvas = ImageCanvas()
        self.file_list = QListWidget()
        self.status = QLabel("Ready")

        self.label_input = QLineEdit("element")
        self.label_input.setPlaceholderText("Label/class (e.g., button, textbox, menu)")

        self.btn_open = QPushButton("Open Folder")
        self.btn_prev = QPushButton("Prev")
        self.btn_next = QPushButton("Next")
        self.btn_save = QPushButton("Save (JSON + YOLO)")
        self.btn_export_classes = QPushButton("Export classes.txt")

        self.btn_open.clicked.connect(self.open_folder)
        self.btn_prev.clicked.connect(self.prev_image)
        self.btn_next.clicked.connect(self.next_image)
        self.btn_save.clicked.connect(self.save_annotations)
        self.btn_export_classes.clicked.connect(self.export_classes)

        self.file_list.currentRowChanged.connect(self.on_select_image)
        self.label_input.textChanged.connect(self.canvas.set_label)

        self.image_paths: List[str] = []
        self.current_index: int = -1
        self.classes: List[str] = []  # stable order for YOLO class IDs

        left = QVBoxLayout()
        left.addWidget(self.btn_open)
        left.addWidget(QLabel("Images"))
        left.addWidget(self.file_list)
        left.addWidget(QLabel("Current label/class"))
        left.addWidget(self.label_input)
        left.addWidget(self.btn_save)
        left.addWidget(self.btn_export_classes)
        left.addStretch(1)
        left.addWidget(QLabel("Tips:\n- Drag to draw box\n- DEL to remove last box\n- Next/Prev to navigate"))

        nav = QHBoxLayout()
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.btn_next)
        nav.addStretch(1)
        nav.addWidget(self.status)

        right = QVBoxLayout()
        right.addWidget(self.canvas, 1)
        right.addLayout(nav)

        root = QHBoxLayout()
        root.addLayout(left, 0)
        root.addLayout(right, 1)

        w = QWidget()
        w.setLayout(root)
        self.setCentralWidget(w)
        self.resize(1200, 800)

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select image folder")
        if not folder:
            return

        paths = []
        for name in sorted(os.listdir(folder)):
            if name.lower().endswith(SUPPORTED_EXT):
                paths.append(os.path.join(folder, name))

        if not paths:
            QMessageBox.warning(self, "No images", f"No supported images found in:\n{folder}")
            return

        self.image_paths = paths
        self.file_list.clear()
        for p in paths:
            self.file_list.addItem(os.path.basename(p))
        self.file_list.setCurrentRow(0)
        self.status.setText(f"Loaded {len(paths)} images")

    def on_select_image(self, row: int):
        if row < 0 or row >= len(self.image_paths):
            return
        self.current_index = row
        path = self.image_paths[row]
        self.load_image_and_existing_annotations(path)

    def load_image_and_existing_annotations(self, img_path: str):
        self.canvas.load_image(img_path)
        boxes = self._load_json_boxes(img_path)
        self.canvas.set_boxes(boxes)
        self.status.setText(os.path.basename(img_path))

    def prev_image(self):
        if self.current_index > 0:
            self.file_list.setCurrentRow(self.current_index - 1)

    def next_image(self):
        if self.current_index < len(self.image_paths) - 1:
            self.file_list.setCurrentRow(self.current_index + 1)

    def _ann_base(self, img_path: str) -> str:
        base, _ = os.path.splitext(img_path)
        return base

    def _json_path(self, img_path: str) -> str:
        return self._ann_base(img_path) + ".json"

    def _yolo_path(self, img_path: str) -> str:
        return self._ann_base(img_path) + ".txt"

    def _load_json_boxes(self, img_path: str) -> List[Box]:
        jp = self._json_path(img_path)
        if not os.path.exists(jp):
            return []
        try:
            with open(jp, "r", encoding="utf-8") as f:
                data = json.load(f)
            boxes = []
            for b in data.get("boxes", []):
                boxes.append(Box(b["label"], b["x1"], b["y1"], b["x2"], b["y2"]))
            # update classes list
            for b in boxes:
                if b.label not in self.classes:
                    self.classes.append(b.label)
            return boxes
        except Exception:
            return []

    def _ensure_class(self, label: str) -> int:
        if label not in self.classes:
            self.classes.append(label)
        return self.classes.index(label)

    def _widget_to_image_coords(self, x: float, y: float) -> Tuple[float, float]:
        """
        Convert widget coordinates -> original image pixel coords,
        taking into account aspect-fit scaling and centering.
        """
        pm = self.canvas.pixmap
        if pm is None:
            return (x, y)

        wW, wH = self.canvas.width(), self.canvas.height()
        iW, iH = pm.width(), pm.height()

        # scale factor for KeepAspectRatio fit
        scale = min(wW / iW, wH / iH)
        dispW, dispH = iW * scale, iH * scale
        xoff = (wW - dispW) / 2
        yoff = (wH - dispH) / 2

        # clamp into displayed image area
        x = max(xoff, min(xoff + dispW, x))
        y = max(yoff, min(yoff + dispH, y))

        # map back to image pixels
        ix = (x - xoff) / scale
        iy = (y - yoff) / scale
        ix = max(0, min(iW, ix))
        iy = max(0, min(iH, iy))
        return (ix, iy)

    def save_annotations(self):
        if self.current_index < 0:
            return
        img_path = self.image_paths[self.current_index]
        pm = self.canvas.pixmap
        if pm is None:
            return

        # Convert boxes from widget coords -> image coords
        converted: List[Box] = []
        for b in self.canvas.boxes:
            x1, y1 = self._widget_to_image_coords(b.x1, b.y1)
            x2, y2 = self._widget_to_image_coords(b.x2, b.y2)
            converted.append(Box(b.label, float(x1), float(y1), float(x2), float(y2)))

        # Save JSON
        jp = self._json_path(img_path)
        payload = {
            "image": os.path.basename(img_path),
            "image_width": pm.width(),
            "image_height": pm.height(),
            "boxes": [asdict(b) for b in converted],
        }
        with open(jp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        # Save YOLO (one .txt per image)
        yp = self._yolo_path(img_path)
        iW, iH = pm.width(), pm.height()
        lines = []
        for b in converted:
            cls = self._ensure_class(b.label)
            x1, y1, x2, y2 = b.x1, b.y1, b.x2, b.y2
            # Normalize
            xc = ((x1 + x2) / 2.0) / iW
            yc = ((y1 + y2) / 2.0) / iH
            ww = abs(x2 - x1) / iW
            hh = abs(y2 - y1) / iH
            lines.append(f"{cls} {xc:.6f} {yc:.6f} {ww:.6f} {hh:.6f}")

        with open(yp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))

        self.status.setText(f"Saved: {os.path.basename(jp)} + {os.path.basename(yp)}")

    def export_classes(self):
        if not self.image_paths:
            QMessageBox.information(self, "No data", "Load images first.")
            return

        # Put classes.txt in the same folder as images
        folder = os.path.dirname(self.image_paths[0])
        path = os.path.join(folder, "classes.txt")
        with open(path, "w", encoding="utf-8") as f:
            for c in self.classes:
                f.write(c + "\n")
        self.status.setText("Exported classes.txt")

if __name__ == "__main__":
    app = QApplication([])
    mw = MainWindow()
    mw.show()
    app.exec()
