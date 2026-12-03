# Andén | Puesto móvil de inspección

Un operador consulta la última ronda de robots de servicio y abre una ficha. El acelerómetro mide la orientación del teléfono que lleva el operador. La flota es simulada.

## Preparación anterior al examen

1. Abrí esta carpeta en Android Studio con JDK 17 y Android SDK 34. Sincronizá Gradle, ejecutá la variante debug en un AVD API 34 o teléfono Android 8+ y confirmá que aparece DEMO-01 en la primera instalación. La primera descarga requiere internet.
2. En una terminal de esta carpeta ejecutá python simulador.py a (en Linux también sirve python3). En otra ejecutá adb reverse tcp:8765 tcp:8765 con un solo dispositivo conectado. El servidor usa únicamente la interfaz local de la computadora.
3. Tocá Actualizar flota. Deben aparecer tres unidades. Abrí G1-02 y verificá Recepción, 76 %. En el AVD, Extended controls → Virtual sensors permite variar la inclinación del teléfono.
4. Para cambiar de ronda, detené el servidor con Ctrl+C y reinicialo con el argumento b, invalida o vacia. Actualizá desde el móvil. Con el servidor detenido podés ensayar desconexión. Restablecé la ronda a antes de empezar.

## Priorizar visitas

Activá **Solo batería baja** para ver únicamente unidades con menos de 30 % (30 % no se incluye). El contador indica las unidades visibles. Al desmarcarlo vuelve la ronda completa, incluso sin red. La selección se conserva al rotar el teléfono; no se exige conservarla al cerrar el proceso. El ViewModel mantiene la ronda completa y deriva la lista visible: filtrar no modifica SQLite ni la ficha abierta.

## Seguir una unidad entre rondas

La ficha se obtiene por el id seleccionado desde la ronda completa actual, no desde una copia del robot ni desde la lista filtrada. G1-02 pasa de Recepción, 76 % en A a Ascensor, 22 % en B sin cerrar su ficha. Si el id desaparece de la ronda, se elimina la selección; volver a una ronda que lo contenga no reabre la ficha automáticamente. El filtro solo modifica la lista.

## Recordar la inspección

Desde la ficha, **Marcar como revisada** guarda una revisión por id. Repetir la acción no la desmarca ni duplica el registro. La condición **Revisada / Sin revisar** se consulta desde SQLite al abrir la ficha y se mantiene al actualizar la ronda y al reiniciar el proceso sin red. Las revisiones viven en una tabla separada del catálogo remoto; reemplazar la ronda no las elimina. La actualización del esquema v1 → v2 crea esa tabla sin borrar `fleet`.

## Proteger el registro

La capa de datos valida todas las baterías antes de reemplazar SQLite: deben estar en `0..100`, incluidos ambos límites. Si una unidad es inválida, se rechaza la ronda completa y se informa su id y batería; lista, ficha y revisiones conservan la última copia válida, incluso al reiniciar sin red. Una respuesta `[]` es válida y reemplaza la ronda por cero unidades. La descarga no escribe datos parciales.

## Entrega

Los cuatro pedidos están en commits separados y ordenados en la rama `fix/anden-requests`. [EXPLICACION.md](EXPLICACION.md) resume las correcciones, la decisión de arquitectura y dos pruebas efectuadas en ocho líneas. Las capturas se omitieron por indicación del usuario. No se modificó el simulador ni se reemplazaron MVVM, Retrofit, SQLite, XML o Compose.

## Comprobaciones UI

**Advertencia: la prueba borra únicamente los datos de `ar.edu.anden`. Usá una instalación debug descartable, no una app con registros que quieras conservar.** Requiere Python 3 (solo stdlib), un emulador iniciado y la app instalada. No instala dependencias ni genera capturas.

```sh
ANDROID_HOME=/Users/tino/Library/Android/sdk ./gradlew :app:assembleDebug --console=plain
/Users/tino/Library/Android/sdk/platform-tools/adb -s emulator-5554 install -r app/build/outputs/apk/debug/app-debug.apk
ANDROID_HOME=/Users/tino/Library/Android/sdk python3 checks/device_checks.py item1
ANDROID_HOME=/Users/tino/Library/Android/sdk python3 checks/device_checks.py item2
ANDROID_HOME=/Users/tino/Library/Android/sdk python3 checks/device_checks.py item3
ANDROID_HOME=/Users/tino/Library/Android/sdk python3 checks/device_checks.py item4
# Con un APK anterior (esquema v1), comprueba también la actualización instalada:
ANDROID_HOME=/Users/tino/Library/Android/sdk python3 checks/device_checks.py item3 --upgrade-from /ruta/al/anden-v1.apk
```

Podés definir `ANDROID_SERIAL` para otro emulador descartable y adaptar `ANDROID_HOME` a tu SDK. La prueba usa el `Handler` y las rondas del simulador real en `127.0.0.1:8766`, redirige temporalmente el puerto 8765 del dispositivo y restaura la redirección y la configuración de rotación al terminar. No detiene el simulador habitual del host en 8765. Comprueba filas y contador exactos, el límite 29/30/76, rotación real, recuperación de todas las filas sin red y actualización a B. El ítem 2 comprueba la ficha fuera del filtro, su actualización A → B y el cierre de la selección retirada. Los helpers `Device` (árbol UiAutomator, pulsaciones, esperas, filas y rotación) y `Simulator.select` permiten extender las pruebas a los siguientes ítems.

La suite cubre el límite del filtro y la rotación, ficha actualizada y cierre por retirada, revisiones repetidas y reinicio sin red, rechazo completo de 145/-1/101, aceptación de 0/100 y ronda vacía persistente. La prueba opcional `--upgrade-from` instala el APK v1, descarga A, instala el APK actual **sin borrar datos** y comprueba la migración desde la UI. La compilación y lint se ejecutan con `./gradlew :app:assembleDebug :app:lintDebug`.

La API GET /fleet devuelve un arreglo JSON con id, sector y battery (entero porcentual). Cada respuesta representa el conjunto completo del momento. El cliente reemplaza su copia SQLite al actualizar. En cada arranque muestra la copia local. No se requiere robot físico, clave ni cuenta.
