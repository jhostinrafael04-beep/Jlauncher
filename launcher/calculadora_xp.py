# ==========================================
# CALCULADORA DE CURVA DE XP Y TIEMPOS AFK
# Basado en las fórmulas oficiales de Minecraft
# ==========================================

def xp_necesaria_para_nivel(nivel):
    """
    Calcula los puntos de XP totales acumulados necesarios 
    para alcanzar un nivel determinado desde 0.
    Fórmulas oficiales de Mojang:
    - Niveles 0-16: nivel^2 + 6 * nivel
    - Niveles 17-31: 2.5 * nivel^2 - 40.5 * nivel + 360
    - Niveles 32+: 4.5 * nivel^2 - 162.5 * nivel + 2220
    """
    if nivel <= 0:
        return 0
    elif nivel <= 16:
        return (nivel ** 2) + (6 * nivel)
    elif nivel <= 31:
        return int((2.5 * (nivel ** 2)) - (40.5 * nivel) + 360)
    else:
        return int((4.5 * (nivel ** 2)) - (162.5 * nivel) + 2220)

def calcular_xp_entre_niveles(nivel_actual, nivel_objetivo):
    """Calcula cuántos puntos exactos de XP necesitas para ir de tu nivel actual a la meta."""
    if nivel_objetivo <= nivel_actual:
        return 0
    
    xp_actual = xp_necesaria_para_nivel(nivel_actual)
    xp_meta = xp_necesaria_para_nivel(nivel_objetivo)
    
    return xp_meta - xp_actual

def estimar_tiempo_afk(puntos_xp_necesarios, tasa_xp_por_minuto):
    """
    Calcula el tiempo necesario AFK en una granja según la tasa de producción de XP.
    - granja de endermans típica: ~1000 a 2500 XP por minuto (aprox.)
    - torre de mobs clásica: ~300 a 800 XP por minuto
    """
    if tasa_xp_por_minuto <= 0:
        return "Tasa de XP inválida"
    
    minutos_totales = puntos_xp_necesarios / tasa_xp_por_minuto
    horas = int(minutos_totales // 60)
    minutos = int(minutos_totales % 60)
    segundos = int((minutos_totales - int(minutos_totales)) * 60)
    
    tiempo_formateado = ""
    if horas > 0:
        tiempo_formateado += f"{horas} horas, "
    if minutos > 0 or horas > 0:
        tiempo_formateado += f"{minutos} minutos y "
    tiempo_formateado += f"{segundos} segundos"
    
    return tiempo_formateado
