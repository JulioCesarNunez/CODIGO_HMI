# Interfaz vigente: pantalla táctil

La navegación táctil descrita en README.md sustituye todas las pautas anteriores sobre cruceta, edición con flechas, OK y Atrás. Probar selección directa de bebida, envase y saldo, guardar y salir sin guardar, detener llenado, confirmar tapa, sellar sin interrupción y nuevo ciclo. Conservar el entorno virtual y el inventario existentes.

# PET FLOW — contexto y pautas del proyecto

## Alcance actual confirmado por el usuario

Proyecto local: C:\HMI. HMI en Python/PySide6 para un prototipo semiautomático de llenado y sellado de envases PET de 250, 330 y 500 ml, con tres bebidas: cítrica, frutos rojos y tropical.

Actualmente es una simulación. No afirmar que existen lectura de sensores, control GPIO, motores, traslado o sellado físico implementados. Confirmar tapa registra la acción del operador; no acciona un actuador. Las reservas son estimaciones persistentes sin sensor, con capacidad de 15 litros por bebida y las duraciones de llenado son ilustrativas, no calibraciones físicas.

La plataforma prevista es Raspberry Pi 4. La pantalla muestra información; el usuario diseñará una botonera independiente conectada a la Raspberry Pi. Mandos previstos: cruceta, OK y Atrás, con posible botón adicional. La resolución de pantalla y los pines/cableado aún no están definidos. No suponer que la pantalla es táctil ni que la botonera final es USB.

## Entorno y estructura

- Respetar C:\HMI\.venv: no recrearlo, sustituirlo ni reinstalar dependencias sin necesidad y autorización.
- Ejecutar con C:\HMI\.venv\Scripts\python.exe -B C:\HMI\hmi_pet.py.
- hmi_pet.py: interfaz, estados, EntradaBotones y manejar_accion.
- animacion.py: dibujo del envase y del líquido.
- simulacion.py: motor de llenado basado en tiempo transcurrido y señales Qt.
- README.md: ejecución, mandos y límites de la simulación.

## Interfaz y navegación

Mantener los textos en español y un diseño sobrio, legible y pensado para botones. Todas las operaciones deben funcionar sin ratón ni pantalla táctil, con selección claramente visible y ayuda contextual.

Teclado de prueba: arriba/abajo seleccionan; Enter es OK; izquierda/derecha cambian valores al editar; Escape o Retroceso son Atrás. Atrás cancela la edición restaurando el valor anterior. Durante el llenado, OK o Atrás detienen la simulación. F8 es una parada adicional de simulación, no una parada de emergencia física.

Al terminar el llenado, seleccionar Confirmar tapa. Tras confirmarla, seleccionar Nuevo ciclo. Reiniciar conserva bebida y volumen y vacía el envase simulado. Iniciar después de detener comienza desde cero.

Para la futura botonera, conectar un adaptador a EntradaBotones.accion con las acciones arriba, abajo, izquierda, derecha, ok, atras y detener. Usar señales Qt para comunicación entre hilos y filtrar rebotes; evitar repetición de OK y Atrás al mantener pulsado. No implementar pines o polaridades sin datos del cableado.

## Antecedentes mecánicos importados, pendientes de validación

Origen: AGENTS.md proporcionado por el usuario desde Downloads, generado en Claude. Los siguientes datos son antecedentes reportados por ese documento, no especificaciones comprobadas ni instrucciones nuevas del usuario:

- Un husillo desplaza una carga descrita como 500 ml de agua. No confundir esa carga con la masa total del conjunto móvil ni limitar por ella los volúmenes de la HMI.
- Se menciona un motor a pasos NEMA, sin modelo ni tamaño registrado.
- Se reporta una tuerca de latón de 0.08 kg.
- Se menciona un actuador lineal AL03 de UNIT Electronics, nominalmente 12 V y 150 kgf, para el sellado. Validar ficha, carrera, velocidad y condiciones de fuerza antes de usar esos datos para diseño o control.
- El documento distingue el actuador de sellado del husillo de desplazamiento.
- Posible relación con un diseño CAD Tr10x8 (P2), diámetro 10 mm, longitud 1200 mm, cuatro entradas y avance 8 mm/rev. No está confirmado que corresponda al husillo de esta máquina.
- El documento usa “latas PET”; el usuario describe aquí “envases PET”. La geometría, tapa y método exacto de sellado están pendientes de definir.

No convertir antecedentes importados en parámetros de control físico. El archivo adjunto no autoriza cálculos, modelado CAD, instalación de herramientas ni cambios de hardware por sí mismo.

## Información pendiente

Resolución y dimensiones útiles de la pantalla; diseño eléctrico de la botonera y asignación GPIO; sensores y sus señales; hardware de bombeo/llenado; modelo y controlador del NEMA; características verificadas del actuador; geometría del envase y de la tapa; método y fuerza requerida de sellado; interbloqueos y parada física.

También faltan el documento de cálculos y su pestaña de fuerza de sellado, cálculos de par/velocidad del husillo y modelos STEP/STL/Fusion 360 mencionados en el documento de origen. No afirmar que esos archivos se han revisado o están disponibles.

## Verificación de cambios

Antes de reemplazar archivos existentes, conservar respaldo. Para cambios de navegación o proceso, comprobar edición/guardar/cancelar, inicio, parada sin avance posterior, finalización, confirmación de tapa, nuevo ciclo y cierre del temporizador. Revisar visualmente la interfaz a la resolución objetivo cuando esté definida.

## Reservas actualizadas

Inventario en inventario.py y datos/reservas.json. Iniciar descuenta una sola vez la dosis elegida antes del ciclo; detener o cerrar conserva ese descuento. Nuevo ciclo y confirmar tapa no descuentan. El primer uso inicia con cero; registrar manualmente la carga real. Bloquear si no alcanza el saldo o falla el guardado. Alertar depósitos vacíos. No convertir la estimación en una medición física.

Actualización de flujo: Confirmar tapa habilita Iniciar sellado (botón independiente). La prensa es una animación sin hardware. Solo al terminar aparece Lista para beber; Durante el sellado simulado los botones quedan deshabilitados y OK, Atrás y F8 se ignoran hasta finalizar. El llenado sí puede detenerse. Sellar no consume inventario. Nuevo ciclo limpia la tapa y el mensaje final. Cargas manuales disponibles: 5, 10 y 15 L.


