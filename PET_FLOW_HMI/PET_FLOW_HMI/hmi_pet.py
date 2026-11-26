"""HMI táctil. Proceso simulado; reservas calculadas sin sensor."""
import sys
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QObject, QEvent, QLockFile, QRectF, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui import QFont, QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel,
    QPushButton, QVBoxLayout, QHBoxLayout, QFrame, QProgressBar, QStackedWidget, QButtonGroup, QDialog, QLineEdit, QSizePolicy, QGraphicsOpacityEffect)
from animacion import AnimacionLlenado
from simulacion import SimuladorLlenado
from inventario import Inventario


class LogoInstitucional(QWidget):
    """Muestra una región de la imagen original sin deformar el escudo."""
    def __init__(self, nombre, franja, parent=None):
        super().__init__(parent)
        self.setAccessibleName(nombre)
        self.setFixedSize(120, 110)
        recursos = Path(__file__).parent / 'recursos'
        self.vector = QSvgRenderer(str(recursos / 'ipn.svg'), self) if nombre == 'IPN' else None
        if self.vector and self.vector.isValid():
            # Escudo vectorial dentro del encabezado oficial, sin el texto lateral.
            self.vector.setViewBox(QRectF(35, 25, 72, 102))
        self.imagen = QImage(str(recursos / 'upiiz.png')) if nombre == 'UPIIZ' else QImage()
        self.franja = franja

    def paintEvent(self, evento):
        pintor = QPainter(self)
        if self.vector and self.vector.isValid():
            proporcion = 72 / 102
            alto = min(self.height(), self.width() / proporcion)
            ancho = alto * proporcion
            destino = QRectF((self.width()-ancho)/2, (self.height()-alto)/2, ancho, alto)
            pintor.setClipRect(destino)
            self.vector.render(pintor, destino)
            return
        if self.imagen.isNull():
            pintor.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.accessibleName())
            return
        origen = QRectF(self.imagen.rect())
        escala = min(self.width() / origen.width(), self.height() / origen.height())
        ancho, alto = origen.width() * escala, origen.height() * escala
        destino = QRectF((self.width() - ancho) / 2, (self.height() - alto) / 2, ancho, alto)
        pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        pintor.drawImage(destino, self.imagen, origen)


class TecladoNombre(QDialog):
    def __init__(self, nombre, parent):
        super().__init__(parent)
        self.setWindowTitle('Nombre de la bebida')
        self.resize(760, 438)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(9)
        self.campo = QLineEdit(nombre)
        self.campo.setMaxLength(24)
        self.campo.setMinimumHeight(46)
        self.campo.setStyleSheet('background:white; border:2px solid #367166; padding:5px; font-size:22px;')
        layout.addWidget(self.campo)
        self.letras = []
        def tecla(fila, texto, accion):
            boton = QPushButton(texto)
            boton.setMinimumSize(60, 60)
            boton.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            boton.setAutoDefault(False)
            boton.clicked.connect(accion)
            fila.addWidget(boton)
            return boton
        for caracteres in ('1234567890', 'qwertyuiop', 'asdfghjklñ', 'zxcvbnm'):
            fila = QHBoxLayout()
            fila.setSpacing(10)
            layout.addLayout(fila)
            for caracter in caracteres:
                b = tecla(fila, caracter, self.insertar)
                if caracter.isalpha():
                    self.letras.append(b)
        fila = QHBoxLayout()
        layout.addLayout(fila)
        tecla(fila, 'Mayus', self.mayusculas).setCheckable(True)
        tecla(fila, 'Espacio', lambda: self.campo.insert(' '))
        tecla(fila, 'Borrar', self.campo.backspace)
        tecla(fila, 'Cancelar', self.reject)
        self.guardar = tecla(fila, 'Guardar nombre', self.accept)
        self.campo.textChanged.connect(lambda t: self.guardar.setEnabled(bool(t.strip())))
        self.campo.setFocus()
        self.campo.selectAll()

    def insertar(self):
        self.campo.insert(self.sender().text())

    def mayusculas(self, activo):
        for boton in self.letras:
            texto = boton.text()
            boton.setText(texto.upper() if activo else texto.lower())


class HmiPet(QMainWindow):
    @property
    def nombres(self):
        return self.inventario.nombres if self.inventario else Inventario.NOMBRES_BASE

    COLORES = ('#c28920', '#ac4266', '#368b77')
    VOLUMENES = (250, 330, 500)
    PALETA = {
        'Rojo': '#d32f36', 'Naranja': '#e17030', 'Ámbar': '#c28920',
        'Amarillo': '#f4cf31', 'Lima': '#a7c939',
        'Verde': '#368b77', 'Verde hoja': '#409640', 'Turquesa': '#28b9ac',
        'Celeste': '#72c3ef', 'Azul': '#367faf',
        'Violeta': '#8055a5', 'Rosa': '#ac4266', 'Café': '#865838',
        'Blanco': '#ffffff', 'Negro': '#202124',
    }

    def __init__(self, ruta_inventario=None):
        super().__init__()
        self.setWindowTitle('PET FLOW | Llenado y reservas • Simulación')
        self.resize(1024, 640)
        self.setMinimumSize(800, 480)
        self.setFont(QFont('Segoe UI', 10))
        self.bebida = self.volumen = self.seleccion = 0
        self.editando = False
        self.valor_previo = 0
        self.fase = 'listo'
        self.porcentaje = 0.0
        self.tapa_confirmada = False
        self.pagina = 'operacion'
        self.tanque = 0
        self.borrador = 0
        self.confirmando = False
        self.mensaje = ''
        self.error_datos = ''
        ruta = Path(ruta_inventario) if ruta_inventario else Path(__file__).parent / 'datos' / 'reservas.json'
        self.inventario = None
        self.candado = QLockFile(str(ruta) + '.lock')
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            if not self.candado.tryLock(0):
                raise RuntimeError('Otra HMI está usando las reservas. Cierre esa ventana y vuelva a abrir.')
            self.inventario = Inventario(ruta)
        except (OSError, ValueError, RuntimeError) as error:
            self.error_datos = 'Reservas bloqueadas: ' + str(error)
        self.simulador = SimuladorLlenado(self)
        self.simulador.nivel_cambiado.connect(self.actualizar_llenado)
        self.construir_interfaz()
        self.refrescar()

    def construir_interfaz(self):
        self.setStyleSheet("""
            QWidget {background:#edf2f4; color:#20362f; font:15px 'Segoe UI';}
            QLabel {background:transparent;}
            QLabel#titulo {font: bold 27px 'Bahnschrift';}
            QLabel#seccion {font-size:19px;font-weight:bold;}
            QFrame#tarjeta {background:white;border:1px solid #ccd6cf;border-radius:12px;}
            QPushButton {background:#ffffff;border:2px solid #93aaa9;border-bottom:4px solid #829b99;border-radius:12px;font-size:18px;
                         padding:5px 10px;color:#20362f;font-weight:600;}
            QPushButton:checked {background:#234957;border:2px solid #234957;color:white;}
            QPushButton:pressed {background:#c0dfd1;}
            QPushButton:disabled {background:#ecefeb;color:#67766e;}
            QPushButton#principal {background:#205264;color:white;font-size:21px;}
            QPushButton#principal:pressed {background:#103e2c;}
            QPushButton#principal:disabled {background:#dee4df;color:#54655c;}
            QProgressBar {background:#dce6df;border:none;border-radius:3px;}
            QProgressBar::chunk {background:#298261;border-radius:3px;}
        """)
        def etiqueta(t,id=''):
            w=QLabel(t); w.setObjectName(id); return w
        def boton(t,fn,id=''):
            w=QPushButton(t); w.setObjectName(id); w.setMinimumHeight(64)
            w.clicked.connect(lambda checked=False: fn()); return w
        def opciones(layout,nombres,fn):
            grupo=QButtonGroup(self); fila=QHBoxLayout(); fila.setSpacing(16)
            for i,nombre in enumerate(nombres):
                w=boton(nombre,lambda i=i:fn(i)); w.setCheckable(True)
                grupo.addButton(w,i); fila.addWidget(w,1)
            layout.addLayout(fila); return grupo
        self.vistas = QStackedWidget()
        self.setCentralWidget(self.vistas)
        bienvenida = QWidget()
        bienvenida.setObjectName('bienvenida')
        bienvenida.setStyleSheet('''
            QWidget#bienvenida {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,
                stop:0 #e2f1eb, stop:0.55 #f1f5f3, stop:1 #f5e9ee);}
            QFrame#tarjeta {background:white; border:1px solid #d8e1dd;
                border-top:5px solid #762042; border-radius:18px;}
            QPushButton {background:#edf6f1; color:#23584a; border:2px solid #a9c9bd;
                border-bottom:4px solid #8ab2a2; border-radius:14px;}
            QPushButton:hover {background:#dcefe5; border-color:#4d917b;}
            QPushButton:pressed {background:#bddfd1; border-bottom:2px solid #4d917b;}
            QPushButton:focus {border-color:#237e80;}
            QPushButton#principal {background:#762042; color:white;
                border:2px solid #762042; border-bottom:4px solid #50142c;}
            QPushButton#principal:hover {background:#913052;}
            QPushButton#principal:pressed {background:#57152f; border-bottom:2px solid #50142c;}
            QPushButton#principal:focus {border-color:#b56a86;}
        ''')
        self.vistas.addWidget(bienvenida)
        bienvenida_layout = QVBoxLayout(bienvenida)
        bienvenida_layout.setContentsMargins(28, 20, 28, 20)
        bienvenida_layout.addStretch()
        tarjeta_inicio = QFrame()
        tarjeta_inicio.setObjectName('tarjeta')
        tarjeta_inicio.setMaximumWidth(1080)
        self.tarjeta_inicio = tarjeta_inicio
        tarjeta_inicio.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        fila_inicio = QHBoxLayout()
        fila_inicio.addStretch()
        fila_inicio.addWidget(tarjeta_inicio, 1)
        fila_inicio.addStretch()
        bienvenida_layout.addLayout(fila_inicio)
        bienvenida_layout.addStretch()
        inicio_layout = QVBoxLayout(tarjeta_inicio)
        self.inicio_layout = inicio_layout
        inicio_layout.setContentsMargins(28, 24, 28, 24)
        inicio_layout.setSpacing(18)
        marca = etiqueta('PET FLOW', 'titulo')
        self.marca_inicio = marca
        marca.setAlignment(Qt.AlignmentFlag.AlignCenter)
        identidad = QHBoxLayout()
        identidad.setSpacing(12)
        self.logo_ipn = LogoInstitucional('IPN', (0, 0.185))
        self.logo_upiiz = LogoInstitucional('UPIIZ', (0.825, 0.175))
        identidad.addWidget(self.logo_ipn)
        identidad.addWidget(marca, 1)
        identidad.addWidget(self.logo_upiiz)
        inicio_layout.addLayout(identidad)
        descripcion = etiqueta('Llenado y sellado · Simulación')
        self.descripcion_inicio = descripcion
        descripcion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inicio_layout.addWidget(descripcion)
        self.iniciar = boton('Iniciar', self.abrir_proceso, 'principal')
        self.salir = boton('Salir', self.close)
        for control in (self.iniciar, self.salir):
            control.setMinimumSize(280, 88)
            inicio_layout.addWidget(control)
        self.efecto_inicio = QGraphicsOpacityEffect(tarjeta_inicio)
        tarjeta_inicio.setGraphicsEffect(self.efecto_inicio)
        self.entrada_inicio = QPropertyAnimation(self.efecto_inicio, b'opacity', self)
        self.entrada_inicio.setDuration(320)
        self.entrada_inicio.setStartValue(0.25)
        self.entrada_inicio.setEndValue(1.0)
        self.entrada_inicio.setEasingCurve(QEasingCurve.Type.OutCubic)
        QTimer.singleShot(0, self.entrada_inicio.start)
        raiz=QWidget(); self.vistas.addWidget(raiz)
        v=QVBoxLayout(raiz); v.setContentsMargins(16,10,16,10); v.setSpacing(8)
        cab=QHBoxLayout(); cab.addWidget(etiqueta('PET FLOW','titulo'))
        cab.addWidget(etiqueta(' /  Simulación')); cab.addStretch()
        self.volver_inicio = boton('Inicio', self.mostrar_inicio)
        cab.addWidget(self.volver_inicio)
        self.nav=boton('Reservas',self.cambiar_pagina); cab.addWidget(self.nav); v.addLayout(cab)
        self.paginas=QStackedWidget(); v.addWidget(self.paginas,1)
        operacion=QWidget(); self.paginas.addWidget(operacion); h=QHBoxLayout(operacion)
        h.setContentsMargins(0,0,0,0); h.setSpacing(12)
        izquierda=QVBoxLayout(); h.addLayout(izquierda,4)
        self.controles_llenado = izquierda
        izquierda.addStretch(1)
        izquierda.addWidget(etiqueta('Elige tu bebida','seccion'))
        self.g_bebida=opciones(izquierda,self.nombres,lambda i:self.elegir('bebida',i))
        izquierda.addWidget(etiqueta('Tamaño del envase','seccion'))
        for boton_bebida in self.g_bebida.buttons():
            boton_bebida.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.g_vol=opciones(izquierda,['250 ml','330 ml','500 ml'],lambda i:self.elegir('volumen',i))
        for opcion in self.g_vol.buttons():
            opcion.setMinimumHeight(70)
        self.saldo=etiqueta(''); self.saldo.setWordWrap(True); izquierda.addWidget(self.saldo)
        self.principal=boton('',self.accion_principal,'principal')
        self.principal.setMinimumHeight(78); izquierda.addWidget(self.principal)
        izquierda.addStretch(2)
        panel=QFrame(); panel.setObjectName('tarjeta'); h.addWidget(panel,2)
        vista=QVBoxLayout(panel); self.estado=etiqueta('','seccion'); vista.addWidget(self.estado)
        self.animacion=AnimacionLlenado(); self.animacion.sellado_terminado.connect(self.terminar_sellado)
        vista.addWidget(self.animacion,1); self.progreso=QProgressBar(); self.progreso.setTextVisible(False)
        self.progreso.setFixedHeight(8); vista.addWidget(self.progreso)
        reservas=QWidget()
        self.paginas.addWidget(reservas)
        cuerpo=QHBoxLayout(reservas)
        cuerpo.setContentsMargins(0,0,0,0)
        cuerpo.setSpacing(18)
        depositos=QVBoxLayout()
        cuerpo.addLayout(depositos, 1)
        depositos.addWidget(etiqueta('Depósitos','seccion'))
        self.g_tanque=QButtonGroup(self)
        for indice,nombre in enumerate(self.nombres):
            opcion=boton(nombre, lambda i=indice: self.elegir_tanque(i))
            opcion.setCheckable(True)
            opcion.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
            self.g_tanque.addButton(opcion,indice)
            depositos.addWidget(opcion,1)

        caja=QFrame()
        caja.setObjectName('tarjeta')
        cuerpo.addWidget(caja, 2)
        editor=QVBoxLayout(caja)
        editor.setContentsMargins(14,10,14,10)
        editor.setSpacing(8)
        self.encabezado_reserva=etiqueta('','seccion')
        editor.addWidget(self.encabezado_reserva)
        editor.addWidget(etiqueta('Saldo después de recargar'))
        self.nivel_reserva=QProgressBar()
        self.nivel_reserva.setRange(0,15000)
        self.nivel_reserva.setTextVisible(False)
        self.nivel_reserva.setFixedHeight(10)
        editor.addWidget(self.nivel_reserva)
        editor.addStretch(1)
        fila=QHBoxLayout()
        fila.setSpacing(12)
        editor.addLayout(fila)
        self.menos=boton('▼',lambda:self.ajustar_litros(-1))
        self.mas=boton('▲',lambda:self.ajustar_litros(1))
        self.menos.setAccessibleName('Disminuir litros')
        self.mas.setAccessibleName('Aumentar litros')
        self.lectura=etiqueta('','titulo')
        self.lectura.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lectura.setMinimumWidth(112)
        fila.addStretch()
        for w in (self.menos,self.lectura,self.mas):
            fila.addWidget(w)
        fila.addStretch()
        for flecha in (self.menos,self.mas):
            flecha.setFixedSize(138,82)
            flecha.setStyleSheet('font-size:30px;')
        self.guardar=boton('Guardar bebida',self.registrar,'principal')
        self.guardar.setMinimumHeight(72)
        editor.addWidget(self.guardar)
        editor.addStretch(2)
        acciones=QHBoxLayout()
        acciones.setSpacing(14)
        self.renombrar=boton('Cambiar nombre',self.editar_nombre)
        self.elegir_color=boton('Cambiar color',self.abrir_colores)
        acciones.addWidget(self.renombrar,1)
        acciones.addWidget(self.elegir_color,1)
        editor.addLayout(acciones)
        self.paleta=QDialog(self)
        self.paleta.setWindowTitle('Color de la bebida')
        self.paleta.resize(740,380)
        color=QVBoxLayout(self.paleta)
        self.titulo_paleta=etiqueta('','seccion')
        color.addWidget(self.titulo_paleta)
        self.muestras={}
        for i,(nombre,hexadecimal) in enumerate(self.PALETA.items()):
            if i % 5 == 0:
                fila=QHBoxLayout(); color.addLayout(fila)
            w=boton('',lambda c=hexadecimal:self.cambiar_color(c))
            w.setAccessibleName(nombre)
            w.setCheckable(True)
            w.setStyleSheet(f'QPushButton {{background:{hexadecimal};border:2px solid #abb9b8;}} QPushButton:checked {{border:5px solid #20362f;}}')
            fila.addWidget(w,1); self.muestras[hexadecimal]=w
        color.addWidget(boton('Volver a reservas',self.paleta.reject))
        self.pintar_bebidas()
        self.aviso=etiqueta(''); self.aviso.setWordWrap(True)
        self.aviso.setStyleSheet('background:#e6ece6;padding:6px 10px;border-radius:6px;')
        v.addWidget(self.aviso)
        self.saldo_editado=None

    def abrir_proceso(self):
        self.pagina = 'operacion'
        self.refrescar()
        self.vistas.setCurrentIndex(1)

    def mostrar_inicio(self):
        if self.fase in ('llenando', 'sellando'):
            return
        self.saldo_editado = None
        self.paleta.reject()
        self.vistas.setCurrentIndex(0)
        self.iniciar.setFocus()
        self.entrada_inicio.stop()
        self.entrada_inicio.start()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if not hasattr(self, 'principal'):
            return
        # Tamaños en píxeles lógicos: ampliar en escritorio sin recortar en 800x480.
        escala = max(1.0, min((self.height() - 40) / 440, self.width() / 800, 1.85))
        self.tarjeta_inicio.setFixedWidth(min(1080, self.width() - 72))
        for logo in (self.logo_ipn, self.logo_upiiz):
            logo.setFixedSize(round(125 * escala), round(110 * escala))
        for control in (self.iniciar, self.salir):
            control.setMinimumHeight(72)
            control.setFixedHeight(round(72 * escala))
            control.setStyleSheet(f'font-size:{round(20 * escala)}px;')
        self.marca_inicio.setStyleSheet(f'font-size:{round(29 * escala)}px; font-weight:bold; color:#245d50;')
        self.descripcion_inicio.setStyleSheet(f'font-size:{round(16 * escala)}px;')
        self.inicio_layout.setSpacing(round(16 * escala))
        extra = max(0, self.height() - 480)
        self.controles_llenado.setSpacing(min(20, 5 + extra // 35))
        for grupo, base in ((self.g_bebida, 78), (self.g_vol, 70)):
            for boton in grupo.buttons():
                boton.setFixedHeight(base + min(36, extra // 12))
        self.principal.setFixedHeight(78 + min(32, extra // 14))

    def elegir(self,campo,i):
        if self.pagina=='operacion' and self.fase in ('listo','detenido'):
            setattr(self,campo,i); self.mensaje=''; self.refrescar()

    def cambiar_pagina(self):
        if self.fase in ('llenando','sellando'): return
        self.pagina='reservas' if self.pagina=='operacion' else 'operacion'
        self.tanque=self.bebida; self.saldo_editado=None; self.mensaje=''; self.refrescar()

    def editar_nombre(self):
        if self.inventario is None:
            return
        dialogo = TecladoNombre(self.nombres[self.tanque], self)
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        nombre = dialogo.campo.text().strip()
        if not nombre:
            return
        nombres = self.nombres.copy()
        nombres[self.tanque] = nombre
        try:
            self.inventario.guardar(self.inventario.saldos, nombres=nombres)
            self.mensaje = 'Nombre guardado.'
        except OSError:
            self.mensaje = 'No se pudo guardar el nombre.'
        self.refrescar()

    def elegir_tanque(self,i):
        self.tanque=i; self.saldo_editado=None; self.mensaje=''; self.refrescar()

    def ajustar_litros(self,paso):
        actual=self.saldo_editado
        if actual is None:
            actual=self.inventario.saldos[self.tanque]
        litros=actual//1000+1 if paso>0 else (actual+999)//1000-1
        self.saldo_editado=1000*max(0,min(15,litros))
        self.refrescar()

    def registrar(self):
        if self.saldo_editado is not None and not self.error_datos:
            self.guardar_reserva(self.saldo_editado)
            if self.inventario.saldos[self.tanque]==self.saldo_editado:
                self.saldo_editado=None
            self.refrescar()

    def abrir_colores(self):
        self.titulo_paleta.setText('Color de ' + self.nombres[self.tanque])
        self.paleta.exec()

    def cambiar_color(self,color):
        if not self.inventario: return
        colores=self.inventario.colores.copy()
        colores[self.tanque]=color
        try:
            self.inventario.guardar(self.inventario.saldos,colores)
            self.paleta.accept()
            self.mensaje='Color actualizado para '+self.nombres[self.tanque]+'.'
        except OSError:
            self.mensaje='No se pudo guardar el color.'
        self.pintar_bebidas()
        self.refrescar()

    def pintar_bebidas(self):
        colores=self.inventario.colores if self.inventario else self.COLORES
        for grupo in (self.g_bebida,self.g_tanque):
            for i,color in enumerate(colores):
                w=grupo.button(i)
                w.setMinimumHeight(max(w.minimumHeight(),78))
                w.setStyleSheet(f'QPushButton {{border-left:7px solid {color}; text-align:left; padding-left:9px;}}')

    def accion_principal(self):
        accion={'listo':self.iniciar_llenado,'detenido':self.iniciar_llenado,
                'llenando':self.detener,'tapa':self.confirmar_tapa,'preparado':self.iniciar_sellado,
                'finalizado':self.reiniciar}.get(self.fase)
        if accion: accion()

    def guardar_reserva(self, cantidad):
        try:
            self.inventario.establecer(self.tanque, cantidad)
            self.mensaje = f'{self.nombres[self.tanque]}: saldo registrado de {cantidad:,} ml.'.replace(',', ' ')
        except OSError:
            self.mensaje = 'No se pudo guardar. El saldo anterior se conserva; revise el acceso a datos/reservas.json.'

    def iniciar_llenado(self):
        if self.fase not in ('listo', 'detenido'): return
        if self.error_datos:
            self.mensaje = self.error_datos; self.refrescar(); return
        volumen = self.VOLUMENES[self.volumen]
        try:
            # Descontar y persistir ANTES del ciclo. Nunca devolver automáticamente una dosis interrumpida.
            self.inventario.descontar(self.bebida, volumen)
        except ValueError:
            self.mensaje = f'No alcanza {self.nombres[self.bebida]} para {volumen} ml. Recargue o elija un envase menor.'
            self.refrescar(); return
        except OSError:
            self.mensaje = 'No se pudo guardar el consumo. Llenado bloqueado; revise datos/reservas.json.'
            self.refrescar(); return
        self.mensaje = f'Descontados {volumen} ml de {self.nombres[self.bebida]}.'
        self.fase = 'llenando'; self.seleccion = 2; self.porcentaje = 0.0; self.tapa_confirmada = False
        self.simulador.iniciar(volumen); self.refrescar()

    def actualizar_llenado(self, porcentaje):
        if self.fase != 'llenando': return
        self.porcentaje = max(0, min(100, porcentaje))
        if self.porcentaje >= 100:
            self.fase = 'tapa'; self.seleccion = 2
        self.refrescar()

    def detener(self):
        if self.fase != 'llenando': return
        self.simulador.detener(); self.fase = 'detenido'; self.editando = False
        self.mensaje = 'Llenado detenido. Se conserva la dosis descontada; ajuste el saldo si fue parcial.'
        self.refrescar()

    def reiniciar(self):
        if self.fase in ('llenando', 'sellando'): return
        self.simulador.detener(); self.fase = 'listo'; self.editando = False
        self.animacion.reiniciar_tapa()
        self.porcentaje = 0.0; self.tapa_confirmada = False; self.seleccion = 0
        self.mensaje = ''
        self.refrescar()

    def confirmar_tapa(self):
        if self.fase == 'tapa':
            self.animacion.cerrar_tapa()
            self.tapa_confirmada = True; self.fase = 'preparado'; self.seleccion = 5; self.refrescar()

    def iniciar_sellado(self):
        if self.fase != 'preparado' or not self.tapa_confirmada: return
        self.fase = 'sellando'; self.seleccion = 5
        self.mensaje = 'Sellado simulado en curso.'
        self.animacion.iniciar_sellado(); self.refrescar()

    def terminar_sellado(self):
        if self.fase != 'sellando': return
        self.fase = 'finalizado'; self.seleccion = 3
        self.mensaje = '¡Lista para beber! Ciclo simulado terminado.'
        self.refrescar()

    def refrescar(self):
        saldos=self.inventario.saldos if self.inventario else [0]*3
        def litros(n): return f'{n/1000:.3f}'.rstrip('0').rstrip('.')
        def marcar(grupo,i):
            grupo.setExclusive(False)
            for w in grupo.buttons(): w.setChecked(grupo.id(w)==i)
            grupo.setExclusive(True)
        reservas=self.pagina=='reservas'
        self.paginas.setCurrentIndex(int(reservas))
        self.nav.setText('Volver al proceso' if reservas else 'Reservas')
        self.nav.setEnabled(self.fase not in ('llenando','sellando'))
        self.volver_inicio.setEnabled(self.fase not in ('llenando','sellando'))
        if reservas:
            self.renombrar.setEnabled(bool(self.inventario))
            self.elegir_color.setEnabled(bool(self.inventario))
            for i,w in enumerate(self.g_tanque.buttons()):
                w.setText(self.nombres[i]+'\n'+(litros(saldos[i])+' / 15 L' if self.inventario else 'Sin datos'))
            marcar(self.g_tanque,self.tanque)
            valor=saldos[self.tanque] if self.saldo_editado is None else self.saldo_editado
            self.encabezado_reserva.setText(self.nombres[self.tanque])
            self.nivel_reserva.setValue(valor)
            self.lectura.setText(litros(valor)+' L' if self.inventario else '—')
            self.menos.setEnabled(bool(self.inventario) and valor>0)
            self.mas.setEnabled(bool(self.inventario) and valor<15000)
            self.guardar.setEnabled(bool(self.inventario) and valor!=saldos[self.tanque])
            for c,w in self.muestras.items():
                w.setEnabled(bool(self.inventario))
                w.setChecked(bool(self.inventario) and self.inventario.colores[self.tanque]==c)
        else:
            estados={'listo':('Listo para llenar','Iniciar llenado'),'detenido':('Llenado detenido','Llenar otro envase'),
                'llenando':('Llenando','Detener llenado'),'tapa':('Coloca la tapa','Confirmar tapa colocada'),
                'preparado':('Tapa colocada','Iniciar sellado'),'sellando':('Sellando','Sellado en curso…'),
                'finalizado':('¡Lista para beber!','Nuevo ciclo')}
            for i, nombre in enumerate(self.nombres):
                boton = self.g_bebida.button(i)
                boton.setAccessibleName(nombre)
                boton.setText(nombre if len(nombre) <= 10 else boton.fontMetrics().elidedText(nombre, Qt.TextElideMode.ElideRight, max(85, boton.width()-26)))
            titulo,accion=estados[self.fase]; self.estado.setText(titulo); self.principal.setText(accion)
            self.principal.setEnabled(self.fase!='sellando' and not (self.error_datos and self.fase in ('listo','detenido')))
            for grupo,indice in ((self.g_bebida,self.bebida),(self.g_vol,self.volumen)):
                marcar(grupo,indice)
                for w in grupo.buttons(): w.setEnabled(self.fase in ('listo','detenido'))
            self.saldo.setText(f'{self.nombres[self.bebida]} · '+(litros(saldos[self.bebida])+' L disponibles (estimados)' if self.inventario else 'Saldo desconocido'))
            self.animacion.color_liquido=QColor((self.inventario.colores if self.inventario else self.COLORES)[self.bebida]); self.animacion.volumen_ml=self.VOLUMENES[self.volumen]
            self.animacion.mostrar_tapa=self.fase in ('tapa','preparado','sellando','finalizado')
            self.animacion.actualizar(self.porcentaje,self.fase=='llenando'); self.progreso.setValue(round(self.porcentaje))
        vacios=', '.join(n for n,s in zip(self.nombres,saldos) if not s)
        self.aviso.setText(self.error_datos or '  ·  '.join(x for x in (self.mensaje,'Recargar: '+vacios if vacios else '') if x)
                           or 'Las reservas se calculan por dosis, sin sensor de nivel.')

    def closeEvent(self, event):
        self.simulador.detener()
        self.animacion.reiniciar_tapa()

        if self.candado.isLocked(): self.candado.unlock()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ventana = HmiPet(); ventana.showMaximized()
    sys.exit(app.exec())








