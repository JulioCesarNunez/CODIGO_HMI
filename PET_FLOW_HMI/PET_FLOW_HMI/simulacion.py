"""Motor de demostración. No accede a GPIO, sensores ni actuadores."""
from PySide6.QtCore import QObject, QTimer, QElapsedTimer, Signal


class SimuladorLlenado(QObject):
    nivel_cambiado = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._reloj = QElapsedTimer()
        self._duracion_ms = 6000
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._avanzar)

    def iniciar(self, volumen_ml):
        if volumen_ml not in (250, 330, 500):
            raise ValueError('Volumen de simulación no válido')
        self.detener()
        # Caudal ilustrativo de 250 ml por 6 segundos; no es calibración física.
        self._duracion_ms = 6000 * volumen_ml / 250
        self._reloj.start()
        self.nivel_cambiado.emit(0.0)
        self._timer.start()

    def _avanzar(self):
        if not self._timer.isActive():
            return
        porcentaje = min(100.0, 100 * self._reloj.elapsed() / self._duracion_ms)
        if porcentaje >= 100:
            self.detener()
        self.nivel_cambiado.emit(porcentaje)

    def detener(self):
        self._timer.stop()
