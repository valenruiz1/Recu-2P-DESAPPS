#!/usr/bin/env python3
"""Pruebas UI con stdlib. ADVERTENCIA: borra SOLO los datos de ar.edu.anden.

Requiere un emulador descartable con la app debug instalada. No genera capturas.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "ar.edu.anden"
ALL_A = {
    "AMR-03 · Depósito · 30%",
    "G1-02 · Recepción · 76%",
    "GO2-07 · Pasillo · 29%",
}
LOW_A = {"GO2-07 · Pasillo · 29%"}
ROW = re.compile(r"^[^ ·]+ · .+ · -?\d+%$")


def simulator_module():
    spec = importlib.util.spec_from_file_location("anden_simulator", ROOT / "simulador.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Simulator:
    """Usa ROUNDS/Handler reales; round_name puede cambiar entre actualizaciones."""
    def __init__(self):
        self.module = simulator_module()
        self.round_name = "a"
        self.server = None

    def start(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 8766), self.module.Handler)
        self.server.round_name = self.round_name
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def select(self, round_name):
        assert round_name in self.module.ROUNDS, round_name
        self.round_name = round_name
        if self.server:
            self.server.round_name = round_name

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=3)
            self.server = None


class Device:
    """API reutilizable: tree, wait, tap, rows, expect_rows, rotate y adb."""
    def __init__(self):
        home = os.environ.get("ANDROID_HOME")
        if not home:
            raise RuntimeError("Definí ANDROID_HOME con la ruta del SDK")
        self.binary = str(Path(home) / "platform-tools" / "adb")
        self.serial = os.environ.get("ANDROID_SERIAL", "emulator-5554")

    def adb(self, *args):
        result = subprocess.run(
            [self.binary, "-s", self.serial, *args], capture_output=True,
            text=True, timeout=40,
        )
        if result.returncode:
            raise RuntimeError(f"adb {args}: {result.returncode}\n{result.stdout}{result.stderr}")
        return result.stdout.strip()

    def tree(self):
        output = self.adb("exec-out", "uiautomator", "dump", "/dev/tty")
        start = output.find("<?xml")
        end = output.rfind("</hierarchy>")
        if start < 0 or end < 0:
            raise RuntimeError(f"UiAutomator no devolvió XML: {output}")
        return ET.fromstring(output[start:end + len("</hierarchy>")])

    def wait(self, predicate, description, timeout=25):
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            last = self.tree()
            if predicate(last):
                return last
            time.sleep(0.3)
        texts = [n.get("text") for n in last.iter("node") if n.get("text")]
        raise AssertionError(f"Tiempo agotado: {description}. Textos: {texts}")

    @staticmethod
    def node(tree, text):
        return next((n for n in tree.iter("node") if n.get("text") == text), None)

    @staticmethod
    def rows(tree):
        # Solo las etiquetas completas de botones de filas; no cuenta cabecera ni ficha.
        return {n.get("text") for n in tree.iter("node") if ROW.fullmatch(n.get("text", ""))}

    def tap(self, text):
        tree = self.wait(lambda t: self.node(t, text) is not None, f"control {text!r}")
        node = self.node(tree, text)
        parents = {child: parent for parent in tree.iter() for child in parent}
        while node.get("clickable") != "true" and node in parents:
            node = parents[node]
        assert node.get("clickable") == "true", f"No es pulsable: {text}"
        assert node.get("enabled") == "true", f"No está habilitado: {text}"
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
        self.adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))

    def expect_rows(self, expected):
        self.wait(
            lambda t: self.rows(t) == expected
            and self.node(t, f"Unidades ({len(expected)})") is not None,
            f"filas exactas {sorted(expected)} y contador {len(expected)}",
        )

    def expect_text(self, text):
        return self.wait(lambda t: self.node(t, text) is not None, text)

    def expect_filter(self, checked):
        def matches(tree):
            node = self.node(tree, "Solo batería baja")
            if node is None:
                return False
            parents = {child: parent for parent in tree.iter() for child in parent}
            while node.get("checkable") != "true" and node in parents:
                node = parents[node]
            return node.get("checkable") == "true" and node.get("checked") == str(checked).lower()
        self.wait(matches, f"Solo batería baja seleccionado={checked}")

    def rotate(self, rotation):
        self.adb("shell", "settings", "put", "system", "accelerometer_rotation", "0")
        self.adb("shell", "settings", "put", "system", "user_rotation", str(rotation))
        def oriented(tree):
            node = next(tree.iter("node"))
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
            return ((x2 - x1) > (y2 - y1)) == (rotation in (1, 3))
        self.wait(oriented, f"rotación real {rotation}")


def item1(device, simulator):
    device.expect_rows({"DEMO-01 · Taller (muestra) · 68%"})
    device.tap("Actualizar flota")
    device.expect_text("Actualización recibida")
    device.expect_rows(ALL_A)
    print("PASS: actualización original, tres filas exactas y contador 3", flush=True)

    device.tap("Solo batería baja")
    device.expect_filter(True)
    device.expect_rows(LOW_A)
    print("PASS: 29 incluido; 30 y 76 excluidos; contador 1", flush=True)

    device.rotate(1)
    device.expect_filter(True)
    device.expect_rows(LOW_A)
    device.rotate(0)
    device.expect_filter(True)
    device.expect_rows(LOW_A)
    print("PASS: selección y lista conservadas tras rotación real ida/vuelta", flush=True)

    simulator.stop()
    device.tap("Actualizar flota")
    device.expect_text("Lectura fallida. Podés reintentar.")
    device.expect_filter(True)
    device.expect_rows(LOW_A)
    device.tap("Solo batería baja")
    device.expect_filter(False)
    device.expect_rows(ALL_A)
    print("PASS: actualización sin red conserva copia; desmarcar restaura las tres filas", flush=True)

    simulator.start()
    simulator.select("b")
    device.tap("Actualizar flota")
    device.expect_text("Actualización recibida")
    device.expect_rows({"G1-02 · Ascensor · 22%", "AMR-03 · Carga · 85%"})
    print("PASS: actualización original sigue reemplazando la ronda por B", flush=True)

    device.tap("G1-02 · Ascensor · 22%")
    device.expect_text("Ficha · G1-02")
    device.expect_text("Ascensor · Batería 22%")
    device.expect_rows({"G1-02 · Ascensor · 22%", "AMR-03 · Carga · 85%"})
    device.expect_text("Andén · Inspección de flota")
    device.wait(
        lambda t: any(re.fullmatch(r"Inclinación del terminal · -?\d+°", n.get("text", ""))
                      for n in t.iter("node")),
        "lectura del sensor en la cabecera XML",
    )
    print("PASS: ficha original, filas sin confundir detalle y cabecera XML con sensor", flush=True)


def item2(device, simulator):
    device.tap("Actualizar flota")
    device.expect_rows(ALL_A)
    device.tap("G1-02 · Recepción · 76%")
    device.expect_text("Ficha · G1-02")
    device.expect_text("Recepción · Batería 76%")
    device.tap("Solo batería baja")
    device.expect_rows(LOW_A)
    device.expect_text("Ficha · G1-02")
    device.expect_text("Recepción · Batería 76%")
    print("PASS: filtrar no cierra ni cambia la ficha fuera del filtro", flush=True)

    simulator.select("b")
    device.tap("Actualizar flota")
    device.expect_rows({"G1-02 · Ascensor · 22%"})
    device.expect_text("Ficha · G1-02")
    device.expect_text("Ascensor · Batería 22%")
    print("PASS: la ficha sigue el id G1-02 de A a B, con sector y batería actuales", flush=True)

    device.tap("Solo batería baja")
    simulator.select("a")
    device.tap("Actualizar flota")
    device.expect_rows(ALL_A)
    device.tap("GO2-07 · Pasillo · 29%")
    device.expect_text("Ficha · GO2-07")
    simulator.select("b")
    device.tap("Actualizar flota")
    device.expect_rows({"G1-02 · Ascensor · 22%", "AMR-03 · Carga · 85%"})
    device.wait(lambda t: not any(n.get("text", "").startswith("Ficha ·")
                                 for n in t.iter("node")), "ficha retirada cerrada")
    simulator.select("a")
    device.tap("Actualizar flota")
    device.expect_rows(ALL_A)
    device.wait(lambda t: not any(n.get("text", "").startswith("Ficha ·")
                                 for n in t.iter("node")), "la selección retirada no reaparece sola")
    print("PASS: desaparece GO2-07, se cierra la ficha y no revive al volver a A", flush=True)


def item3(device, simulator):
    device.tap("Actualizar flota")
    device.expect_rows(ALL_A)
    device.tap("G1-02 · Recepción · 76%")
    device.expect_text("Sin revisar")
    device.tap("Marcar como revisada")
    device.expect_text("Revisada")
    device.tap("Marcar como revisada")
    device.expect_text("Revisada")
    device.tap("AMR-03 · Depósito · 30%")
    device.expect_text("Sin revisar")
    device.tap("G1-02 · Recepción · 76%")
    device.expect_text("Revisada")
    print("PASS: revisión por id, reabrir ficha y doble marcado idempotente", flush=True)

    simulator.select("b")
    device.tap("Actualizar flota")
    device.expect_rows({"G1-02 · Ascensor · 22%", "AMR-03 · Carga · 85%"})
    device.expect_text("Ascensor · Batería 22%")
    device.expect_text("Revisada")
    simulator.stop()
    device.adb("shell", "am", "force-stop", PACKAGE)
    device.adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/.PanelActivity")
    device.expect_text("Copia local")
    device.expect_rows({"G1-02 · Ascensor · 22%", "AMR-03 · Carga · 85%"})
    device.tap("G1-02 · Ascensor · 22%")
    device.expect_text("Revisada")
    device.tap("Marcar como revisada")
    device.expect_text("Revisada")
    device.tap("AMR-03 · Carga · 85%")
    device.expect_text("Sin revisar")
    device.tap("G1-02 · Ascensor · 22%")
    device.expect_text("Revisada")
    print("PASS: revisión y ronda B conservadas al reiniciar el proceso sin red", flush=True)


def verify_upgrade(device, simulator, old_apk, current_apk):
    assert Path(old_apk).is_file() and Path(current_apk).is_file(), "Faltan APK de prueba"
    device.adb("install", "-r", str(Path(old_apk).resolve()))
    device.adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/.PanelActivity")
    device.expect_rows({"DEMO-01 · Taller (muestra) · 68%"})
    device.tap("Actualizar flota")
    device.expect_rows(ALL_A)
    simulator.stop()
    device.adb("install", "-r", str(Path(current_apk).resolve()))
    device.adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/.PanelActivity")
    device.expect_text("Copia local")
    device.expect_rows(ALL_A)
    device.tap("G1-02 · Recepción · 76%")
    device.expect_text("Sin revisar")
    device.tap("Marcar como revisada")
    device.expect_text("Revisada")
    print("PASS: actualización instalada SQLite v1→v2 sin borrar la ronda A y revisión operativa sin red", flush=True)
    simulator.start()
    device.adb("shell", "pm", "clear", PACKAGE)


def item4(device, simulator):
    device.tap("Actualizar flota")
    device.expect_rows(ALL_A)
    device.tap("G1-02 · Recepción · 76%")
    device.tap("Marcar como revisada")
    device.expect_text("Revisada")
    simulator.select("invalida")
    device.tap("Actualizar flota")
    device.expect_text("Ronda rechazada: batería de AMR-03 fuera de 0..100 (145%). Se conserva la copia válida.")
    device.expect_rows(ALL_A)
    device.expect_text("Recepción · Batería 76%")
    device.expect_text("Revisada")
    print("PASS: invalida rechazada completa; filas, ficha y revisión de A intactas", flush=True)

    simulator.stop()
    device.adb("shell", "am", "force-stop", PACKAGE)
    device.adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/.PanelActivity")
    device.expect_text("Copia local")
    device.expect_rows(ALL_A)
    device.tap("G1-02 · Recepción · 76%")
    device.expect_text("Revisada")
    print("PASS: rechazo conserva la última ronda válida y revisión al reiniciar sin red", flush=True)
    simulator.start()

    for value in (-1, 101):
        name = f"fuera-{value}"
        simulator.module.ROUNDS[name] = [("G1-02", "Otro sector", 22), ("AMR-03", "Carga", value)]
        simulator.select(name)
        device.tap("Actualizar flota")
        device.expect_text(f"Ronda rechazada: batería de AMR-03 fuera de 0..100 ({value}%). Se conserva la copia válida.")
        device.expect_rows(ALL_A)
        device.expect_text("Recepción · Batería 76%")
        device.expect_text("Revisada")
    print("PASS: -1 y 101 rechazados sin actualización parcial del robot válido", flush=True)

    simulator.module.ROUNDS["limites"] = [("G1-02", "Ascensor", 0), ("AMR-03", "Carga", 100)]
    simulator.select("limites")
    device.tap("Actualizar flota")
    device.expect_text("Actualización recibida")
    device.expect_rows({"G1-02 · Ascensor · 0%", "AMR-03 · Carga · 100%"})
    device.expect_text("Ascensor · Batería 0%")
    device.expect_text("Revisada")
    print("PASS: 0 y 100 aceptados; una ronda válida actualiza la ficha y conserva revisión", flush=True)

    simulator.select("vacia")
    device.tap("Actualizar flota")
    device.expect_text("Actualización recibida")
    device.expect_rows(set())
    device.wait(lambda t: not any(n.get("text", "").startswith("Ficha ·")
                                 for n in t.iter("node")), "ronda vacía cierra ficha")
    simulator.stop()
    device.adb("shell", "am", "force-stop", PACKAGE)
    device.adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/.PanelActivity")
    device.expect_text("Copia local")
    device.expect_rows(set())
    print("PASS: vacia aceptada, ficha cerrada y cero unidades conservadas al reiniciar sin red", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("item", choices=["item1", "item2", "item3", "item4"])
    parser.add_argument("--upgrade-from", type=Path, help="APK anterior con SQLite v1; prueba actualización instalada")
    parser.add_argument("--current-apk", type=Path, default=ROOT / "app/build/outputs/apk/debug/app-debug.apk")
    args = parser.parse_args()
    device = Device()
    simulator = Simulator()
    rotation = {}
    previous_reverse = None
    reverse_changed = False
    try:
        device.adb("get-state")
        for setting in ("accelerometer_rotation", "user_rotation"):
            rotation[setting] = device.adb("shell", "settings", "get", "system", setting)
        for line in device.adb("reverse", "--list").splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[1] == "tcp:8765":
                previous_reverse = parts[2]
        simulator.start()
        device.adb("reverse", "tcp:8765", "tcp:8766")
        reverse_changed = True
        print(f"ADVERTENCIA: se borran SOLO los datos de {PACKAGE} en {device.serial}", flush=True)
        assert device.adb("shell", "pm", "clear", PACKAGE) == "Success"
        device.rotate(0)
        if args.upgrade_from:
            verify_upgrade(device, simulator, args.upgrade_from, args.current_apk)
        device.adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/.PanelActivity")
        globals()[args.item](device, simulator)
        print(f"PASS: {args.item}", flush=True)
    finally:
        simulator.stop()
        if reverse_changed:
            if previous_reverse:
                device.adb("reverse", "tcp:8765", previous_reverse)
            else:
                device.adb("reverse", "--remove", "tcp:8765")
        for setting, value in rotation.items():
            if value == "null":
                device.adb("shell", "settings", "delete", "system", setting)
            else:
                device.adb("shell", "settings", "put", "system", setting, value)


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, RuntimeError, subprocess.TimeoutExpired, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
