import os
import json

# Archivo local donde se guardarán las tareas del JLauncher
RUTA_TAREAS = os.path.join(os.path.dirname(__file__), "tareas_guardadas.json")

def cargar_tareas():
    """Lee todas las tareas guardadas desde el archivo JSON local."""
    if os.path.exists(RUTA_TAREAS):
        try:
            with open(RUTA_TAREAS, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error al leer las tareas: {e}")
            return []
    return []

def guardar_tareas(lista_tareas):
    """Guarda la lista completa de tareas en el archivo JSON local."""
    try:
        with open(RUTA_TAREAS, "w", encoding="utf-8") as f:
            json.dump(lista_tareas, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error al guardar las tareas: {e}")
        return False

def agregar_tarea_desde_minecraft(texto_tarea):
    """
    Función llamada cuando el servidor UDP recibe un comando 
    desde el juego (ej: /jtodo Farmeando shulkers).
    """
    if not texto_tarea.strip():
        return False

    tareas = cargar_tareas()
    
    # Crear la nueva tarea pendiente
    nueva = {
        "texto": texto_tarea.strip(),
        "completada": False
    }
    
    tareas.append(nueva)
    guardar_tareas(tareas)
    print(f"[JLauncher Tareas] Tarea añadida desde el juego: '{texto_tarea}'")
    return True

def alternar_estado_tarea(indice):
    """Cambia el estado de una tarea entre pendiente (False) y completada (True)."""
    tareas = cargar_tareas()
    if 0 <= indice < len(tareas):
        tareas[indice]["completada"] = not tareas[indice]["completada"]
        guardar_tareas(tareas)
    return tareas

def eliminar_tarea(indice):
    """Elimina una tarea de la lista."""
    tareas = cargar_tareas()
    if 0 <= indice < len(tareas):
        tareas.pop(indice)
        guardar_tareas(tareas)
    return tareas
