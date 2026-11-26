# PET FLOW · HMI táctil

Esta versión simula el llenado y sellado. Las reservas son estimaciones guardadas en `datos/reservas.json`, sin sensor de nivel.

## Abrir en esta PC

Extrae la carpeta completa, abre PowerShell dentro de `PET_FLOW_HMI` y ejecuta:

```powershell
& "C:\HMI\.venv\Scripts\python.exe" -B .\hmi_pet.py
```

Este comando usa el entorno existente y trabaja con los datos de la copia extraída.

## Preparar otra PC con Windows

Con Python 3.11 instalado, ejecuta desde la carpeta extraída:

```powershell
py -3.11 -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r .\requirements.txt
& ".\.venv\Scripts\python.exe" -B .\hmi_pet.py
```

El entorno virtual se crea en cada equipo. Para Raspberry Pi se requiere preparar un entorno propio en Raspberry Pi OS con una versión compatible de PySide6.

## Uso

En la bienvenida, toca Iniciar para abrir el proceso o Salir para cerrar la aplicación. Elige una bebida y un envase de 250, 330 o 500 ml. Iniciar llenado descuenta la dosis una sola vez. Detener llenado conserva ese descuento. Al terminar, coloca y confirma la tapa. Luego toca Iniciar sellado. Al terminar el sellado simulado aparece «¡Lista para beber!». Nuevo ciclo permite repetir.

En Reservas, elige un depósito y ajusta los litros con las flechas hasta 15 L. Usa Guardar bebida para registrar el nuevo saldo. Puedes cambiar el nombre con el teclado táctil y seleccionar otro color. El ZIP contiene una copia de las reservas guardadas al empaquetar.

Conserva los cuatro archivos Python juntos y las carpetas datos y recursos en la misma ubicación que hmi_pet.py. Los logos de la bienvenida se cargan desde recursos/ipn.svg y recursos/upiiz.png.
