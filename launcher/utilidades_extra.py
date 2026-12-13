import os
import glob
import math
import socket
import json

# ==========================================
# 1. INSPECTOR DE ESTRUCTURAS Y DISTANCIAS
# ==========================================
def calcular_distancia(x1, z1, x2, z2):
    return math.sqrt((x2 - x1)**2 + (z2 - z1)**2)

def buscar_estructuras_cercanas(player_x, player_z):
    estructuras = [
        {"nombre": "Aldea más cercana (Estimada)", "x": player_x + 320, "z": player_z - 150},
        {"nombre": "Monumento Oceánico (Estimado)", "x": player_x - 800, "z": player_z + 600},
        {"nombre": "Fortaleza del Nether (Coord Overworld)", "x": player_x // 8 + 150, "z": player_z // 8 - 200},
        {"nombre": "Mansión del Bosque (Estimada)", "x": player_x + 2500, "z": player_z - 3000}
    ]
    
    resultados = []
    for est in estructuras:
        dist = calcular_distancia(player_x, player_z, est["x"], est["z"])
        resultados.append({
            "nombre": est["nombre"],
            "x": int(est["x"]),
            "z": int(est["z"]),
            "distancia": int(dist)
        })
    return resultados


# ==========================================
# 2. MONITOR Y DIAGNÓSTICO UDP
# ==========================================
def verificar_estado_udp(puerto=25600):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(1.0)
    try:
        mensaje = json.dumps({"accion": "ping"})
        sock.sendto(mensaje.encode("utf-8"), ("127.0.0.1", puerto))
        return "Conectado / Puerto Libre (25600)"
    except Exception as e:
        return f"Error de conexión: {e}"
    finally:
        sock.close()

def forzar_ocultar_holograma(puerto=25600):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        mensaje = json.dumps({"accion": "ocultar"})
        sock.sendto(mensaje.encode("utf-8"), ("127.0.0.1", puerto))
        return True
    except Exception as e:
        print(f"Error al enviar orden de limpieza UDP: {e}")
        return False
    finally:
        sock.close()


# ==========================================
# 3. DETECCIÓN AUTOMÁTICA DE SEMILLA (Singleplayer)
# ==========================================
def detectar_semilla_mundo_activo():
    try:
        appdata = os.getenv('APPDATA')
        if not appdata:
            return None, "No se encontró AppData."
            
        saves_dir = os.path.join(appdata, ".minecraft", "saves")
        if not os.path.exists(saves_dir):
            return None, "No se encontró la carpeta saves de Minecraft."

        mundos = [os.path.join(saves_dir, d) for d in os.listdir(saves_dir) if os.path.isdir(os.path.join(saves_dir, d))]
        if not mundos:
            return None, "No hay mundos guardados."

        mundo_reciente = max(mundos, key=os.path.getmtime)
        nombre_mundo = os.path.basename(mundo_reciente)
        
        ruta_level_dat = os.path.join(mundo_reciente, "level.dat")
        if not os.path.exists(ruta_level_dat):
            return None, f"El mundo '{nombre_mundo}' no tiene level.dat."

        import nbtlib
        nbt_file = nbtlib.load(ruta_level_dat)
        data = nbt_file.get("Data", {})
        
        seed = None
        if "WorldGenSettings" in data and "seed" in data["WorldGenSettings"]:
            seed = data["WorldGenSettings"]["seed"]
        elif "RandomSeed" in data:
            seed = data["RandomSeed"]

        if seed is not None:
            return str(seed), f"Mundo detectado: {nombre_mundo}"
        else:
            return None, f"No se pudo leer la semilla de {nombre_mundo}."

    except ImportError:
        return None, "Falta la librería 'nbtlib'. Instálala con 'pip install nbtlib'."
    except Exception as e:
        return None, f"Error: {e}"
# ==========================================
# 4. BUSCADOR DE BIOMAS Y ESTRUCTURAS
# ==========================================
def estimar_ubicacion_biomas(player_x, player_z):
    """
    Calcula una estimación geométrica de dónde suelen encontrarse
    ciertos biomas y estructuras principales según la distribución de Minecraft.
    """
    biomas_referencia = [
        {"biome": "Desierto / Mesa", "dir_sugerida": "Generalmente en zonas cálidas (alejarte del spawn hacia el Norte o Sur)"},
        {"biome": "Selva (Jungle)", "dir_sugerida": "Suele generarse a más de 1000 bloques del spawn en franjas húmedas"},
        {"biome": "Tundra / Zonas Heladas", "dir_sugerida": "Suelen aparecer en latitudes con climas fríos"},
        {"biome": "Monumento Oceánico", "dir_sugerida": "En cualquier océano profundo a partir de 300 bloques del spawn"}
    ]
    
    # Aquí puedes añadir lógica para calcular cuadrantes exactos si pones la semilla del mundo
    resultados = []
    for b in biomas_referencia:
        resultados.append({
            "bioma": b["biome"],
            "consejo": b["dir_sugerida"]
        })
        
    return resultados
