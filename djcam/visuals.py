"""Éléments graphiques de la régie. Aucun dessin dans la fenêtre OBS."""

from collections import deque

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QComboBox, QWidget

VIOLET = "#8B5CF6"
GREEN = "#22C55E"
AMBER = "#F59E0B"
RED = "#EF4444"
MUTED = "#a6a6b0"
LILAC = "#b69aff"

PATHS = {
    "logo": "M12 2 A10 10 0 1 1 11.99 2 M15 2.5L9 13 M22 10L10 10 M19 19L13 8 M9 21.5L15 11 M2 14L14 14 M5 5L11 16",
    "phone": "M8 2h8q2 0 2 2v16q0 2-2 2H8q-2 0-2-2V4q0-2 2-2M11 18h2",
    "video": "M4 5h10q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2 M16 10l6-4v12l-6-4",
    "activity": "M2 12h5l3-9 4 18 3-9h5",
    "refresh": "M20 5v6h-6 M20 11a8 8 0 1 0-2 7",
    "sliders": "M3 7h3m5 0h10M3 17h10m5 0h3 M6 7a2.5 2.5 0 1 1 5 0a2.5 2.5 0 1 1-5 0 M13 17a2.5 2.5 0 1 1 5 0a2.5 2.5 0 1 1-5 0",
    "play": "M6 4l13 8-13 8z",
    "stop": "M5 5h14v14H5z",
    "log": "M4 5h16M4 12h16M4 19h10",
    "check": "M5 12l5 5L20 7",
    "battery": "M4 6h13q2 0 2 2v8q0 2-2 2H4q-2 0-2-2V8q0-2 2-2 M22 10v4",
    "temp": "M9 14V5a3 3 0 0 1 6 0v9a4.5 4.5 0 1 1-6 0 M12 10v7",
    "charge": "M13 2L4 14h7l-1 8 10-13h-8z",
}


def icon(name, color=LILAC, size=20):
    fill = color if name in ("play", "stop") else "none"
    data = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><path stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="{fill}" d="{PATHS[name]}"/></svg>'
    image = QPixmap(size * 2, size * 2)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(data.encode()).render(painter)
    painter.end()
    image.setDevicePixelRatio(2)
    return QIcon(image)


class Choice(QComboBox):
    def __init__(self, items):
        super().__init__()
        for key, value in items.items():
            self.addItem(value, key)
        self.setMinimumContentsLength(4)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(MUTED), 1.6))
        x, y = self.width() - 18, self.height() // 2
        p.drawLine(x - 4, y - 2, x, y + 2)
        p.drawLine(x, y + 2, x + 4, y - 2)
        p.end()


class History(QWidget):
    """60 mesures de rendu de scrcpy. Une coupure laisse un espace vide."""

    def __init__(self):
        super().__init__()
        self.samples = deque(maxlen=60)
        self.setMinimumHeight(72)
        self.setToolTip("Dernières mesures de rendu de scrcpy · échelle de 0 à 60 i/s")

    def add(self, fps):
        self.samples.append(fps)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0, 4, -1, -4)
        for rate in range(0, 61, 15):
            y = rect.bottom() - rect.height() * rate / 60
            p.setPen(QPen(QColor("#39363f"), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(0, y), QPointF(rect.right(), y))
        grad = QLinearGradient(0, 0, 0, rect.bottom())
        grad.setColorAt(0, QColor(139, 92, 246, 128))
        grad.setColorAt(1, QColor(139, 92, 246, 5))
        previous = None
        for i, rate in enumerate(self.samples, 60 - len(self.samples)):
            if rate is None:
                previous = None
                continue
            point = QPointF(rect.width() * i / 59, rect.bottom() - rect.height() * min(rate, 60) / 60)
            p.setPen(QPen(QColor(LILAC), 2.3))
            if previous is not None:
                path = QPainterPath(previous)
                path.lineTo(point)
                path.lineTo(point.x(), rect.bottom())
                path.lineTo(previous.x(), rect.bottom())
                p.fillPath(path, grad)
                p.drawLine(previous, point)
            else:
                p.drawPoint(point)
            previous = point
        if not self.samples:
            p.setPen(QColor(MUTED))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "En attente du flux")
        p.end()


STYLE = """
QWidget {color:#f5f4f8; font-size:14px;}
QMainWindow, QDialog, QWidget#page {background:#121212;}
QFrame#panel {background:#1C1C1C; border:1px solid #303033; border-radius:16px;}
QLabel {background:transparent;}
QLabel#brand {font-size:24px;font-weight:800;letter-spacing:1px;}
QLabel#section {font-size:17px;font-weight:650;}
QLabel#caption {font-size:13px;color:#ababB5;}
QLabel#overline {font-size:11px;font-weight:650;letter-spacing:1.6px;color:#ababB5;}
QLabel#metric {font-size:15px;font-weight:600;}
QLabel#time {font-size:37px;font-weight:600;letter-spacing:1px;}
QLabel#badge {background:#252429;border-radius:14px;padding:7px 13px;font-size:13px;font-weight:600;}
QFrame#divider {background:#333336;max-height:1px;min-height:1px;}
QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {
 border:1px solid #414145;border-radius:9px;background:#272729;
 min-height:36px;padding:0 12px;}
QComboBox, QSpinBox, QDoubleSpinBox {background:#151516;padding:0 9px;}
QComboBox::drop-down {width:27px;border:none;}
QComboBox::down-arrow {image:none;}
QComboBox QAbstractItemView {background:#27272a;selection-background-color:#7045d1;outline:none;padding:4px;}
QPushButton {font-weight:550;}
QPushButton:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {border-color:#78649e;background:#2c2933;}
QPushButton:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {border-color:#ad8aff;}
QPushButton:pressed {background:#3a3349;}
QPushButton#profile {min-height:68px;border-radius:11px;background:#222224;text-align:left;}
QPushButton#profile:hover {background:#2c2933;}
QPushButton#profile:checked {background:#302540;border:2px solid #8B5CF6;}
QPushButton#start {font-size:16px;font-weight:650;background:#8B5CF6;color:white;border:0;min-height:46px;border-radius:11px;}
QPushButton#start:hover {background:#996dff;}
QPushButton#start:pressed {background:#784aca;}
QPushButton#stop {font-size:16px;font-weight:650;background:#451f25;color:#ff9797;border:1px solid #EF4444;min-height:46px;border-radius:11px;}
QPushButton#stop:hover {background:#552327;}
QPushButton:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {color:#88888e;border-color:#343438;}
QPushButton#start:disabled {background:#433360;color:#c0aedf;}
QPlainTextEdit {background:#19191c;border:1px solid #333337;border-radius:8px;padding:10px;}
QToolTip {color:white;background:#2f2c35;border:1px solid #524962;padding:5px;}
QScrollArea {border:none;background:#121212;}
QScrollBar:vertical {background:#121212;width:8px;}
QScrollBar::handle:vertical {background:#494650;border-radius:4px;min-height:30px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
"""
