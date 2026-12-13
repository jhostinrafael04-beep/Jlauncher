# ==========================================
# CALCULADORA DE YUNQUE Y ENCANTAMIENTOS ÓPTIMOS
# ==========================================

# Costes base aproximados de experiencia por nivel de encantamiento
COSTE_BASE_ENCANTAMIENTOS = {
    "reparacion": 4, "mending": 4,
    "irrompible_3": 4, "unbreaking_3": 4,
    "fortuna_3": 4, "fortune_3": 4,
    "eficiencia_5": 4, "efficiency_5": 4,
    "proteccion_4": 4, "protection_4": 4,
    "filo_5": 5, "sharpness_5": 5,
    "saqueo_3": 4, "looting_3": 4,
    "poder_5": 4, "power_5": 4,
    "infinidad": 8, "infinity": 8,
    "toque_de_seda": 8, "silk_touch": 8
}

def calcular_penalizacion_yunque(trabajos_previos):
    """
    Calcula la penalización por 'trabajo previo' en el yunque.
    Fórmula de Minecraft: (2 * trabajos_previos) + 1
    Si un objeto pasa muchas veces por el yunque, los niveles se multiplican.
    """
    if trabajos_previos <= 0:
        return 0
    # Ejemplo: 0->0, 1->3, 2->7, 3->15, 4->31 (A los 39 niveles sale 'Demasiado caro!')
    penalizacion = 0
    for i in range(trabajos_previos):
        penalizacion = (2 * penalizacion) + 1
    return penalizacion

def simular_coste_combinacion(item_trabajos_previos, libro_trabajos_previos, coste_base_encantamiento):
    """
    Calcula cuántos niveles de XP te costará aplicar un libro a una herramienta,
    y cuál será la nueva penalización del objeto resultante.
    """
    penalizacion_item = calcular_penalizacion_yunque(item_trabajos_previos)
    penalizacion_libro = calcular_penalizacion_yunque(libro_trabajos_previos)
    
    costo_total = penalizacion_item + penalizacion_libro + coste_base_encantamiento
    nuevo_trabajos_previos = max(item_trabajos_previos, libro_trabajos_previos) + 1
    
    demasiado_caro = costo_total >= 40
    
    return {
        "costo_niveles": costo_total,
        "nuevos_trabajos_previos": nuevo_trabajos_previos,
        "demasiado_caro": demasiado_caro
    }

def generar_arbol_combinacion(lista_encantamientos_deseados):
    """
    Toma una lista de encantamientos que le quieres poner a tu arma/herramienta
    y te da los pasos exactos para combinarlos en pares de libros primero,
    evitando disparar el contador de trabajos previos.
    """
    pasos = []
    pasos.append("REGLA DE ORO: Nunca apliques los libros uno por uno directamente al arma final.")
    pasos.append("Paso 1: Combina los libros en parejas (Libro A + Libro B) en yunques separados.")
    pasos.append("Paso 2: Combina las parejas resultantes entre sí para formar libros de 4 encantamientos.")
    pasos.append("Paso 3: Aplica el libro maestro resultante a tu herramienta/armadura completamente nueva.")
    
    pasos.append("\nEncantamientos a aplicar (orden recomendado de mayor a menor coste base):")
    
    # Ordenar por prioridad estimada
    ordenados = sorted(lista_encantamientos_deseados, key=lambda x: COSTE_BASE_ENCANTAMIENTOS.get(x.lower(), 2), reverse=True)
    
    for i, enc in enumerate(ordenados, 1):
        costo = COSTE_BASE_ENCANTAMIENTOS.get(enc.lower(), 2)
        paso_str = f" - Combinar '{enc}' (Costo base aprox: {costo} niveles)"
        pasos.append(paso_str)
        
    return pasos
