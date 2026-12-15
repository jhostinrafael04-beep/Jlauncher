import json
import socket
import threading
import time

PUERTO_A_MC = 25600      # JLauncher -> Minecraft (Holograma3D)
PUERTO_DESDE_MC = 25601  # Minecraft -> JLauncher (Tareas, Seeds, Pong)

_suscriptores = {}  # accion -> [callbacks]
_pistas_seed_cache = []
_ultimo_pong = {"ts": 0.0, "capas": 0, "bloques": 0}
_iniciado = False
_lock = threading.Lock()


def suscribir(accion: str, callback):
    """Permite que cualquier pestaña escuche una acción UDP sin abrir otro puerto."""
    with _lock:
        lista = _suscriptores.setdefault(accion, [])
        if callback not in lista:
            lista.append(callback)


def _notificar(accion: str, data: dict):
    with _lock:
        callbacks = list(_suscriptores.get(accion, [])) + list(_suscriptores.get("*", []))
    for cb in callbacks:
        try:
            cb(data)
        except Exception:
            pass


def _despachar_paquete(data: dict):
    accion = data.get("accion", "")

    if accion == "añadir_tarea":
        tarea = data.get("tarea", "").strip()
        if tarea:
            try:
                import gestor_tareas
                gestor_tareas.agregar_tarea_desde_minecraft(tarea)
            except Exception:
                pass

    elif accion == "pista_seed":
        _pistas_seed_cache.append(data)

    elif accion == "pong":
        _ultimo_pong["ts"] = time.time()
        _ultimo_pong["capas"] = int(data.get("capas", 0))
        _ultimo_pong["bloques"] = int(data.get("bloques", 0))

    _notificar(accion, data)


def iniciar_hub_udp():
    """Inicia una sola vez el receptor central en el puerto 25601."""
    global _iniciado
    with _lock:
        if _iniciado:
            return
        _iniciado = True

    def _bucle():
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", PUERTO_DESDE_MC))
        except Exception:
            return

        while True:
            try:
                raw, _ = sock.recvfrom(65536)
                data = json.loads(raw.decode("utf-8", errors="ignore").strip())
                if isinstance(data, dict):
                    _despachar_paquete(data)
            except Exception:
                continue

    threading.Thread(target=_bucle, daemon=True, name="JLauncher-UDP-Hub").start()


def enviar_a_minecraft(payload: dict):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        sock.sendto(raw, ("127.0.0.1", PUERTO_A_MC))
    finally:
        sock.close()


def enviar_holograma(capa_id: str, origen: dict, bloques: list, orientacion: str = "N"):
    """Envía una capa independiente a Minecraft sin borrar las demás capas activas."""
    enviar_a_minecraft({
        "accion": "mostrar",
        "id": capa_id,
        "granja": capa_id,
        "orientacion": orientacion,
        "origen": origen,
        "bloques": bloques,
    })


def ocultar_holograma(capa_id: str = None):
    """Si pasas capa_id oculta solo esa capa; si es None oculta todo."""
    payload = {"accion": "ocultar"}
    if capa_id:
        payload["id"] = capa_id
    enviar_a_minecraft(payload)


def obtener_pistas_seed() -> list:
    return list(_pistas_seed_cache)


def limpiar_pistas_seed():
    _pistas_seed_cache.clear()


def estado_conexion_mc(timeout: float = 1.2) -> dict:
    """Envía un ping real a Holograma3D y espera la respuesta pong."""
    iniciar_hub_udp()
    antes = _ultimo_pong["ts"]
    enviar_a_minecraft({"accion": "ping"})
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
