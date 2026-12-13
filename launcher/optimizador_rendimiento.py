import os
import shutil

def obtener_uso_memoria_pc():
    """Calcula el uso aproximado de memoria RAM en el sistema."""
    try:
        import psutil
        mem = psutil.virtual_memory()
        return {
            "total_gb": round(mem.total / (1024**3), 2),
            "usado_gb": round(mem.used / (1024**3), 2),
            "porcentaje": mem.percent
        }
    except ImportError:
        return {"error": "Librería 'psutil' no instalada. Ejecuta 'pip install psutil'"}

def limpiar_archivos_temporales_minecraft():
    """
    Limpia archivos basura de la carpeta .minecraft 
    (como logs antiguos o crash-reports) para liberar espacio.
    """
    try:
        appdata = os.getenv('APPDATA')
        if not appdata:
            return "No se encontró AppData."
            
        minecraft_dir = os.path.join(appdata, ".minecraft")
        if not os.path.exists(minecraft_dir):
            return "No se encontró la carpeta .minecraft."

        carpetas_a_limpiar = ["logs", "crash-reports"]
        archivos_borrados = 0

        for carpeta in carpetas_a_limpiar:
            ruta_carpeta = os.path.join(minecraft_dir, carpeta)
            if os.path.exists(ruta_carpeta):
                for archivo in os.listdir(ruta_carpeta):
                    ruta_archivo = os.path.join(ruta_carpeta, archivo)
                    try:
                        if os.path.isfile(ruta_archivo):
                            os.remove(ruta_archivo)
                            archivos_borrados += 1
                    except Exception:
                        pass
                        
        return f"¡Limpieza exitosa! Se eliminaron {archivos_borrados} archivos temporales (logs y reportes de error)."
    except Exception as e:
        return f"Error al limpiar la carpeta: {e}"
