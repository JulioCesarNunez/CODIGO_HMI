from PySide6.QtCore import Qt, QRectF, QVariantAnimation, QEasingCurve, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QPainterPath
from PySide6.QtWidgets import QWidget, QSizePolicy


class AnimacionLlenado(QWidget):
    """Representación ilustrativa de un envase PET; no muestra una medición."""
    sellado_terminado = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self.porcentaje = 0.0
        self.llenando = False
        self.mostrar_tapa = False
        self.posicion_tapa = 0.0
        self.movimiento_tapa = QVariantAnimation(self)
        self.movimiento_tapa.setDuration(1000)
        self.movimiento_tapa.setStartValue(0.0)
        self.movimiento_tapa.setEndValue(1.0)
        self.movimiento_tapa.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.movimiento_tapa.valueChanged.connect(self.mover_tapa)
        self.prensando = False
        self.posicion_prensa = 0.0
        self.prensa = QVariantAnimation(self)
        self.prensa.setDuration(2400)
        self.prensa.setStartValue(0.0)
        self.prensa.setKeyValueAt(0.35, 1.0)
        self.prensa.setKeyValueAt(0.65, 1.0)
        self.prensa.setEndValue(0.0)
        self.prensa.valueChanged.connect(self.mover_prensa)
        self.prensa.finished.connect(self.terminar_prensa)
        self.volumen_ml = 250
        self.color_liquido = QColor('#c28920')
        self.setMinimumSize(220, 130)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def actualizar(self, porcentaje, llenando=False):
        self.porcentaje = max(0, min(100, float(porcentaje)))
        self.llenando = bool(llenando)
        self.update()

    def mover_tapa(self, valor):
        self.posicion_tapa = float(valor)
        self.update()

    def cerrar_tapa(self):
        self.movimiento_tapa.stop()
        self.mostrar_tapa = True
        self.movimiento_tapa.start()

    def reiniciar_tapa(self):
        self.detener_sellado()
        self.movimiento_tapa.stop()
        self.posicion_tapa = 0.0
        self.mostrar_tapa = False
        self.update()

    def iniciar_sellado(self):
        self.movimiento_tapa.stop()
        self.posicion_tapa = 1.0
        self.prensando = True
        self.prensa.start()

    def mover_prensa(self, valor):
        self.posicion_prensa = float(valor)
        self.update()

    def detener_sellado(self):
        self.prensa.stop()
        self.prensando = False
        self.update()

    def terminar_prensa(self):
        self.prensando = False
        self.update()
        self.sellado_terminado.emit()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor('#ffffff'))
        w, h = self.width(), self.height()
        altura = min(240, h - 80); ancho = min(120, altura * .62)
        x, y = w * .31 - ancho / 2, (h - altura) / 2 + 18
        cuerpo = QRectF(x, y, ancho, altura)
        clip = QPainterPath(); clip.addRoundedRect(cuerpo.adjusted(4, 4, -4, -4), 12, 12)
        p.save(); p.setClipPath(clip)
        nivel = (altura - 8) * self.porcentaje / 100
        p.fillRect(QRectF(x + 4, y + altura - 4 - nivel, ancho - 8, nivel), self.color_liquido)
        p.restore()
        p.setPen(QPen(QColor('#8ba3af'), 2)); p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(cuerpo, 14, 14)
        p.drawLine(int(x + 10), int(y), int(x + ancho - 10), int(y))
        if self.llenando:
            p.setPen(QPen(self.color_liquido, 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(int(x + ancho / 2), int(y - 15), int(x + ancho / 2), int(y + altura - 6 - nivel))
        if self.mostrar_tapa:
            tapa_y = y - 7 - 32 * (1 - self.posicion_tapa)
            p.setPen(QPen(QColor('#627d8a'), 1.5))
            p.setBrush(QColor('#d4dfe5'))
            p.drawRoundedRect(QRectF(x - 3, tapa_y, ancho + 6, 9), 3, 3)
            p.setBrush(QColor('#f3f6f8'))
            p.drawEllipse(QRectF(x - 3, tapa_y - 3, ancho + 6, 7))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QRectF(x + ancho * .38, tapa_y - 2, ancho * .22, 4))
        if self.prensando:
            base_y = y - 19 - 26 * (1 - self.posicion_prensa)
            p.setPen(QPen(QColor('#506773'), 2))
            p.setBrush(QColor('#a6bac4'))
            p.drawRect(QRectF(x + ancho / 2 - 5, 0, 10, max(0, base_y)))
            p.drawRoundedRect(QRectF(x - 7, base_y, ancho + 14, 10), 3, 3)
        tx = int(w * .56)
        p.setPen(QColor('#243e4c')); p.setFont(QFont('Bahnschrift', 30, QFont.Weight.Bold))
        p.drawText(QRectF(tx, h / 2 - 45, w - tx, 50), Qt.AlignmentFlag.AlignLeft, f'{self.porcentaje:.0f} %')
        p.setFont(QFont('Segoe UI', 11)); p.setPen(QColor('#556d7a'))
        p.drawText(QRectF(tx, h / 2 + 8, w - tx, 30), Qt.AlignmentFlag.AlignLeft, f'{self.volumen_ml * self.porcentaje / 100:.0f} / {self.volumen_ml} ml')
        p.setFont(QFont('Segoe UI', 9))
        p.drawText(QRectF(tx, h / 2 + 36, w - tx, 30), Qt.AlignmentFlag.AlignLeft, 'Volumen simulado')
        p.end()
