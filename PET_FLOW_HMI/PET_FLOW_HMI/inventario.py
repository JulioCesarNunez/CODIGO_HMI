"""Saldo estimado en ml. Sin sensores ni control de actuadores."""
import re
import json
import os
import tempfile
from pathlib import Path


class Inventario:
    COLORES_BASE = ('#c28920', '#ac4266', '#368b77')
    NOMBRES_BASE = ('Bebida 1', 'Bebida 2', 'Bebida 3')
    MAX_ML = 15000

    def __init__(self, ruta):
        self.nombres = list(self.NOMBRES_BASE)
        self.ruta = Path(ruta)
        self.colores = list(self.COLORES_BASE)
        self.saldos = [0, 0, 0]
        if self.ruta.exists():
            datos = json.loads(self.ruta.read_text(encoding='utf-8'))
            if not isinstance(datos, dict):
                raise ValueError('Formato de reservas no válido')
            valores = datos.get('saldos_ml')
            if datos.get('version') != 1 or not isinstance(valores, list) or len(valores) != 3:
                raise ValueError('Formato de reservas no válido')
            for valor in valores:
                self.validar(valor)
            self.saldos = valores
            nombres = datos.get('nombres', [])
            if isinstance(nombres, list) and len(nombres) == 3:
                for i, nombre in enumerate(nombres):
                    if isinstance(nombre, str) and 0 < len(nombre.strip()) <= 24:
                        self.nombres[i] = nombre.strip()
            colores = datos.get('colores')
            if isinstance(colores, list) and len(colores) == 3 and all(isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in colores):
                self.colores = colores

    @classmethod
    def validar(cls, valor):
        if type(valor) is not int or not 0 <= valor <= cls.MAX_ML:
            raise ValueError('El saldo debe ser un entero entre 0 y 15000 ml')

    def guardar(self, valores, colores=None, nombres=None):
        nombres = self.nombres if nombres is None else nombres
        colores = self.colores if colores is None else colores
        if not isinstance(valores, list) or len(valores) != 3:
            raise ValueError('Se requieren los tres saldos')
        for valor in valores:
            self.validar(valor)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.ruta.parent,
                                             prefix='.reservas-', suffix='.tmp', delete=False) as f:
                temporal = f.name
                json.dump({'version': 1, 'saldos_ml': valores, 'colores': colores, 'nombres': nombres}, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporal, self.ruta)
            self.saldos = list(valores)
            self.colores = list(colores)
            self.nombres = list(nombres)
        finally:
            if temporal and os.path.exists(temporal):
                os.unlink(temporal)

    def establecer(self, bebida, cantidad):
        self.validar(cantidad)
        valores = self.saldos.copy()
        valores[bebida] = cantidad
        self.guardar(valores)

    def descontar(self, bebida, volumen):
        if type(volumen) is not int or volumen <= 0:
            raise ValueError('Volumen no válido')
        if self.saldos[bebida] < volumen:
            raise ValueError('Líquido insuficiente para este envase')
        self.establecer(bebida, self.saldos[bebida] - volumen)
