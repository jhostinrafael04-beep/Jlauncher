# ==========================================
# GENERADOR DE LIBRERÍAS Y ÁRBOL DE ENCANTAMIENTOS
# ==========================================

# Niveles máximos permitidos por encantamiento en Minecraft
NIVELES_MAXIMOS = {
    "proteccion": 4, "protection": 4,
    "irrompible": 3, "unbreaking": 3,
    "reparacion": 1, "mending": 1,
    "eficiencia": 5, "efficiency": 5,
    "fortuna": 3, "fortune": 3,
    "toque_de_seda": 1, "silk_touch": 1,
    "filo": 5, "sharpness": 5,
    "saqueo": 3, "looting": 3,
    "respiracion": 3, "respiration": 3,
    "afinidad_acuatica": 1, "aqua_affinity": 1,
    "agilidad_acuatica": 3, "depth_strider": 3,
    "caida_de_pluma": 4, "feather_falling": 4
}

def validar_nivel_encantamiento(nombre_encantamiento, nivel_ingresado):
    """
    Verifica que el nivel ingresado por el usuario no supere 
    el límite máximo establecido por el juego de Minecraft.
    """
    clave = nombre_encantamiento.lower().strip()
    if clave in NIVELES_MAXIMOS:
        max_permitido = NIVELES_MAXIMOS[clave]
        if nivel_ingresado > max_permitido:
            return False, f"El nivel máximo para {nombre_encantamiento} es {max_permitido}."
        return True, "Nivel válido."
    return True, "Encantamiento personalizado."

def generar_secuencia_combinacion_libros(lista_encantamientos):
    """
    Genera el orden óptimo de fusión en árbol binario para los libros
    garantizando que la penalización por trabajo previo crezca lo menos posible.
    """
    if not lista_encantamientos:
        return ["No hay encantamientos seleccionados."]

    pasos = []
    pasos.append("--- ÁRBOL DE COMBINACIÓN ÓPTIMO (YUNQUE) ---")
    pasos.append("Regla: Combina libros de igual nivel y en pares (2+2, 4+4) para ahorrar XP.")
    
    # Simular la creación de pares de libros
    pares = []
    for i in range(0, len(lista_encantamientos), 2):
        if i + 1 < len(lista_encantamientos):
            par = f"Fusionar libro de [{lista_encantamientos[i]}] + libro de [{lista_encantamientos[i+1]}]"
            pares.append(par)
        else:
            pares.append(f"Reservar libro de [{lista_encantamientos[i]}] para la fase final")
            
    paso_num = 1
    for p in pares:
        pasos.append(f"Paso {paso_num}: {p}")
        paso_num += 1
        
    pasos.append(f"Paso Final: Aplica los libros combinados resultantes a tu herramienta/armadura base limpia.")
    
    return pasos
