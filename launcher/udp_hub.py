import json
import socket
import threading
import time

try:
    import gestor_tareas
except ImportError:
    gestor_tareas = None

PUERTO_HOLOGRAMA = 25600

_suscriptores = {}
_ultimo_pong = {"ts": 0.0, "capas": 0, "bloques": 0}
_mundo_actual = ""
_lock = threading.Lock()


def suscribir(evento: str, callback):
    with _lock:
        lista = _suscriptores.setdefault(evento, [])
        if callback not in lista:
            lista.append(callback)


def _notificar(evento: str, data):
    with _lock:
        cbs = list(_suscriptores.get(evento, []))
    for cb in cbs:
        try:
            cb(data)
        except Exception:
            pass


def obtener_mundo_actual() -> str:
    return _mundo_actual


def procesar_mensaje_entrante(mensaje: str) -> bool:
    """Procesa mensajes UDP extra que llegan por el puerto del radar (25599)."""
    global _mundo_actual

    if mensaje.startswith("MUNDO|"):
        mundo_id = mensaje.split("|", 1)[1].strip()
        if mundo_id and mundo_id != _mundo_actual:
            _mundo_actual = mundo_id
            _notificar("MUNDO", mundo_id)
        return True

    if mensaje.startswith("WP|"):
        partes = mensaje.split("|")
        if len(partes) >= 6:
            mundo_id = partes[6].strip() if len(partes) >= 7 else _mundo_actual
            wp = {
                "nombre": partes[1].strip() or "Punto",
                "x": int(float(partes[2])),
                "y": int(float(partes[3])),
                "z": int(float(partes[4])),
                "dim": partes[5].strip() or "Overworld",
                "mundo_id": mundo_id,
            }
            _notificar("WP", wp)
        return True

    if mensaje.startswith("TODO|"):
        texto = mensaje.split("|", 1)[1].strip()
        if texto and gestor_tareas:
            gestor_tareas.agregar_tarea_desde_minecraft(texto)
        _notificar("TODO", texto)
        return True

    if mensaje.startswith("PONG|"):
        partes = mensaje.split("|")
        capas = int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else 0
        bloques = int(partes[2]) if len(partes) > 2 and partes[2].isdigit() else 0
        _ultimo_pong["ts"] = time.time()
        _ultimo_pong["capas"] = capas
        _ultimo_pong["bloques"] = bloques
        _notificar("PONG", dict(_ultimo_pong))
        return True

    return False


def enviar_a_holograma(payload: dict, puerto: int = PUERTO_HOLOGRAMA):
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(raw, ("127.0.0.1", puerto))


def enviar_capa(capa_id: str, origen: tuple, bloques: list, orientacion: str = "N", puerto: int = PUERTO_HOLOGRAMA):
    ox, oy, oz = int(origen[0]), int(origen[1]), int(origen[2])
    enviar_a_holograma({
        "accion": "mostrar",
        "id": capa_id,
        "granja": capa_id,
        "orientacion": orientacion,
        "origen": {"x": ox, "y": oy, "z": oz},
        "bloques": bloques,
    }, puerto=puerto)


def ocultar_capa(capa_id: str = None, puerto: int = PUERTO_HOLOGRAMA):
    payload = {"accion": "ocultar"}
    if capa_id:
        payload["id"] = capa_id
    enviar_a_holograma(payload, puerto=puerto)


def configurar_sobrantes(activo: bool, puerto: int = PUERTO_HOLOGRAMA):
    enviar_a_holograma({"accion": "sobrantes", "activo": bool(activo)}, puerto=puerto)


def comprobar_conexion_holograma(timeout: float = 1.2, puerto: int = PUERTO_HOLOGRAMA) -> dict:
    antes = _ultimo_pong["ts"]
    enviar_a_holograma({"accion": "ping"}, puerto=puerto)
    inicio = time.time()
    while time.time() - inicio < timeout:
        if _ultimo_pong["ts"] > antes:
            return {
                "conectado": True,
                "capas": _ultimo_pong["capas"],
                "bloques": _ultimo_pong["bloques"],
            }
        time.sleep(0.05)
    return {"conectado": False, "capas": 0, "bloques": 0}
