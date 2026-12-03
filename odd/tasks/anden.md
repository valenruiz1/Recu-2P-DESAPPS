# Andén practical correction
Implement the four operator requests in order, preserving the existing Android stack and user data.
Branch: fix/anden-requests. Delivery: local commits only, one per request plus project preparation. Checks: Gradle build, Android instrumentation tests and emulator screenshots.

## Specs
S1. "**Priorizar visitas.** Agregá un control «Solo batería baja» que muestre unidades con menos de 30 %. El contador debe reflejar el filtro. Al desactivarlo se recuperan todas las unidades, incluso sin red. La selección del filtro debe sobrevivir una rotación."
S2. "**Seguir una unidad entre rondas.** Con G1-02 seleccionado en A, actualizá a B. La ficha debe mostrar Ascensor y 22 %. Si la unidad seleccionada desaparece de la ronda, cerrá su ficha. Filtrar la lista solo cambia la lista."
S3. "**Recordar la inspección.** Desde la ficha, permití marcar una unidad como revisada. Mostrá esa condición al reabrir la ficha. Debe sobrevivir a una actualización y al cierre y reapertura del proceso, incluso sin red. Marcar dos veces debe tener el mismo efecto que marcar una. La identidad es el id del robot."
S4. "**Proteger la integridad del registro.** Considerá la respuesta de la API una entrada externa. Si cualquier batería está fuera de 0..100, rechazá la ronda completa, informá el motivo al operador y conservá la última copia válida también después del reinicio. Una ronda vacía válida debe aceptarse. Usá el escenario invalida para demostrar el rechazo."
S5. "Elegí y refactorizá al menos una parte del diseño cuya distribución de responsabilidades dificulte cumplir el pedido. Podés integrar ese cambio con una funcionalidad. Conservá MVVM, Retrofit, SQLite, la cabecera XML con lectura del sensor y el panel Compose. Eligan qué clases modificar. No se exige migrar frameworks ni incorporar librerías."
S6. "Entregá el proyecto y una nota de hasta ocho líneas con la decisión tomada, el síntoma que la motivó y dos pruebas efectuadas (entrada, acción y resultado observado). Podés usar IA y consultar el código durante el práctico. La defensa posterior será individual."
S7. "Agregá capturas de pantalla con la evidencia de las funcionalidades implementadas."
S8. "la idea es hacer cada uno de los items empezando desde el 1 hasta el 4 e ir comitteandolos en mi github desktop"

## Tasks
T0 | S5,S8 | inline | done | Standard Android layout restored; commit cec30fc. Original assembleDebug passed; installed and launched on API37 emulator, DEMO-01 and live XML tilt visible. Simulator A returns the expected 3 robots.
T1 | S1,S5,S8 | delegated (context backstop) | done | RED missing filter observed; GREEN build/install and public UI checks passed twice, including 29/30 boundary, real rotation and offline restore. Commit: 441cd1f. Native review review-1b4b66e8ebf86edd approved and acknowledgement burned authority for that exact commit.
T2 | S2,S5,S8 | inline | done | RED stale detail reproduced; GREEN assemble/install and item2 UI passed (A→B current detail, filter independence, retired selection closed and not reopened). Commit: 502dd08. Native review review-a1c5630af136655a approved and acknowledgement burned authority for that exact commit.
T3 | S3,S5,S8 | inline | in_progress | RED missing review controls observed. Added independent inspections table keyed by robot id with additive v1→v2 upgrade; build and real installed-upgrade/offline/repeated-mark GREEN checks running. Risk: item 1 (database migration).
T4 | S4,S5,S8 | inline | pending | Validate external snapshots before writes; reject atomically and retain valid cache; own commit pending. Risk: item 1 (persisted data integrity).
T5 | S6,S7 | inline plus independent verifier | pending | Full functional checks, screenshots and <=8-line decision note; evidence pending.

## Log
L1. Original request: "ahi deje en la carpeta un zip que se llama 27112026-main que es el ejercicio que tengo que arreglar. en el read me esta la consigna. hacelo"
L2. User continuation: "si te autorizo a todo, fijate en mi github desktop esta abierto el repo donde voy a hacer el mismo proyecto arreglando sus cambios se llama recu-2p-desapps. la idea es hacer cada uno de los items empezando desde el 1 hasta el 4 e ir comitteandolos en mi github desktop"
L3. Selected repository: /Users/tino/Documents/GitHub/Recu-2P-DESAPPS, initially empty, unborn main, remote origin configured. Original ZIP remains untouched. Authorized Android SDK, AVD and Gradle paths are available; SDK34 installed; no device running initially. No push authorized.
L4. Engram mirror unavailable: the installed memory provider rejected its runtime contract during this session; local file remains the recovery authority. No successful persistent-memory write claimed.
L5. Expected source/test change size: approximately 500–700 authored lines over preparation and four cohesive request commits; no PR or publication is requested. Preserve per-request local slices. Screenshots and device data must come from the test app only, not personal apps.
