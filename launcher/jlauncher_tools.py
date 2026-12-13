import json
import subprocess
import os

# ==========================================
# 1. GENERADOR DE LISTA DE MATERIALES
# ==========================================
def calcular_materiales(bloques_json):
    materiales = {}
    for b in bloques_json:
        tipo = b.get("b", "desconocido").upper()
        materiales[tipo] = materiales.get(tipo, 0) + 1
    return materiales


# ==========================================
# 2. ROTADOR Y ESPEJO 3D
# ==========================================
def rotar_plano_90(bloques_json):
    bloques_rotados = []
    for b in bloques_json:
        dx, dy, dz = b.get("x", 0), b.get("y", 0), b.get("z", 0)
        nuevo_dx, nuevo_dz = -dz, dx
        
        nueva_dir = b.get("d", "")
        if nueva_dir == "N": nueva_dir = "E"
        elif nueva_dir == "E": nueva_dir = "S"
        elif nueva_dir == "S": nueva_dir = "W"
        elif nueva_dir == "W": nueva_dir = "N"
        
        nuevo_bloque = b.copy()
        nuevo_bloque["x"] = nuevo_dx
        nuevo_bloque["z"] = nuevo_dz
        if "d" in nuevo_bloque:
            nuevo_bloque["d"] = nueva_dir
            
        bloques_rotados.append(nuevo_bloque)
    return bloques_rotados


def espejo_plano_z(bloques_json):
    bloques_espejo = []
    for b in bloques_json:
        dx, dy, dz = b.get("x", 0), b.get("y", 0), b.get("z", 0)
        nuevo_dz = -dz
        
        nueva_dir = b.get("d", "")
        if nueva_dir == "N": nueva_dir = "S"
        elif nueva_dir == "S": nueva_dir == "N"
        
        nuevo_bloque = b.copy()
        nuevo_bloque["z"] = nuevo_dz
        if "d" in nuevo_bloque:
            nuevo_bloque["d"] = nueva_dir
            
        bloques_espejo.append(nuevo_bloque)
    return bloques_espejo


# ==========================================
# 3. AUTO-COMMIT Y PUSH A GITHUB AUTOMÁTICO
# ==========================================
def subir_a_github_automatico(mensaje="Auto-backup desde JLauncher"):
    try:
        cwd = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        subprocess.run(["git", "add", "."], cwd=cwd, check=True, capture_output=True)
        
        status = subprocess.run(["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True)
        if not status.stdout.strip():
            return True

        subprocess.run(["git", "commit", "-m", mensaje], cwd=cwd, check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "main"], cwd=cwd, check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError:
        return False


# ==========================================
# 4. IMPORTAR / EXPORTAR ARCHIVO JSON EXTERNO
# ==========================================
def cargar_json_externo(ruta_archivo):
    try:
        if not os.path.exists(ruta_archivo):
            return None

        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            datos = json.load(f)
            
        bloques = datos.get("plano_3d", [])
        materiales = calcular_materiales(bloques)
        
        return {
            "datos_completos": datos,
            "materiales": materiales,
            "total_bloques": len(bloques)
        }
    except Exception:
        return None
