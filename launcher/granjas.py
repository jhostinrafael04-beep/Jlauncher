import json
import re
import socket
import tkinter as tk
from tkinter import ttk, messagebox

BG_CARD = "#1f242d"
BG_INPUT = "#2a303c"
FG_TEXT = "#f3f4f6"
FG_MUTED = "#9ca3af"
FG_OK = "#34d399"
BORDER = "#374151"

DIRS_ORDEN = ["N", "E", "S", "O"]
NOMBRES_DIR = {
    "N": "Norte (-Z)",
    "E": "Este (+X)",
    "S": "Sur (+Z)",
    "O": "Oeste (-X)",
}
FLECHAS_DIR = {"N": "↑", "E": "→", "S": "↓", "O": "←"}

COLORES_BLOQUES = {
    "solid": ("#7b828e", "Bloque sólido"),
    "glass": ("#67d5f5", "Cristal"),
    "leaves": ("#3a8f3e", "Hojas"),
    "water": ("#2b6cff", "Agua"),
    "lava": ("#ff5b14", "Lava"),
    "bed": ("#e03e52", "Cama"),
    "hopper": ("#525866", "Tolva"),
    "chest": ("#c98b3b", "Cofre"),
    "sign": ("#d9b382", "Cartel"),
    "trapdoor": ("#9c6b3b", "Trampilla"),
    "piston": ("#9a9a9a", "Pistón"),
    "observer": ("#3c3f46", "Observador"),
    "redstone": ("#ef233c", "Redstone"),
    "rail": ("#b89b6a", "Riel + Vagoneta"),
    "dirt": ("#7d5432", "Tierra / Arena"),
    "composter": ("#8f5e2e", "Compostador"),
    "magma": ("#b83a00", "Magma"),
    "campfire": ("#ff9e1b", "Hoguera"),
    "mob_spot": ("#a855f7", "Mob (Zombi/Gato/Gólem/Endermite)"),
    "carpet": ("#e5e7eb", "Alfombra / Hongo / Botón"),
    "turtle_egg": ("#c9f29b", "Huevo Tortuga"),
}


def parsear_version(ver_str: str) -> tuple:
    if not ver_str:
        return (26, 3, 0)
    limpia = ver_str.strip().split("-")[0]
    nums = [int(n) for n in re.findall(r"\d+", limpia)]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:3])


def es_compatible(ver_actual: str, min_ver: str, max_ver: str | None) -> bool:
    v_act = parsear_version(ver_actual)
    v_min = parsear_version(min_ver)
    if v_act < v_min:
        return False
    if max_ver is not None and v_act > parsear_version(max_ver):
        return False
    return True


def formatear_cantidad(cantidad: int) -> str:
    if cantidad >= 64:
        stacks = cantidad // 64
        resto = cantidad % 64
        if resto == 0:
            return f"{cantidad} ({stacks} stack{'s' if stacks > 1 else ''})"
        return f"{cantidad} ({stacks}s + {resto})"
    return str(cantidad)


def rotar_plano(bloques: list, orientacion: str) -> list:
    pasos = DIRS_ORDEN.index(orientacion) if orientacion in DIRS_ORDEN else 0
    salida = []
    for x, y, z, tipo, d in bloques:
        rx, rz = x, z
        for _ in range(pasos):
            rx, rz = -rz, rx
        nd = DIRS_ORDEN[(DIRS_ORDEN.index(d) + pasos) % 4] if d in DIRS_ORDEN else d
        salida.append((rx, y, rz, tipo, nd))
    return salida


def _plano_hierro_rapida():
    b = []
    for x in range(-1, 2):
        for z in range(-1, 2):
            b.append((x, 0, z, "solid", ""))
    for x in range(-1, 2):
        b.append((x, 1, -1, "bed", "S"))
    b.append((0, 0, 2, "solid", ""))
    b.append((0, 1, 2, "mob_spot", "N"))
    b.append((0, 3, 2, "solid", ""))
    for y in (1, 2):
        for x in (-2, 2):
            for z in range(-2, 2):
                b.append((x, y, z, "glass", ""))
        for x in range(-1, 2):
            b.append((x, y, -2, "glass", ""))
    for x in range(-2, 3):
        for z in range(-2, 3):
            b.append((x, 3, z, "solid", ""))
    for x in range(-3, 4):
        for z in range(-3, 4):
            if abs(x) == 3 or abs(z) == 3:
                b.append((x, 4, z, "solid", ""))
                b.append((x, 5, z, "leaves", ""))
    b.append((-2, 4, -2, "water", ""))
    b.append((2, 3, 2, "hopper", "E"))
    b.append((1, 3, 2, "hopper", "E"))
    b.append((3, 3, 2, "chest", "N"))
    b.append((2, 4, 2, "sign", ""))
    b.append((1, 4, 2, "sign", ""))
    b.append((2, 5, 2, "lava", ""))
    return b


def _plano_hierro_mega():
    b = []
    # Matadero central 3x3 con tolvas, carteles y lava
    for x in range(-1, 2):
        for z in range(-1, 2):
            b.append((x, 0, z, "hopper", "E"))
    b.append((2, 0, 0, "chest", "N"))
    b.append((2, 0, 1, "chest", "N"))
    for x in range(-1, 2):
        for z in range(-1, 2):
            b.append((x, 1, z, "sign", ""))
    b.append((0, 2, 0, "lava", ""))

    # Tubo de caída central
    for y in range(1, 6):
        for x in range(-2, 3):
            for z in range(-2, 3):
                if (abs(x) == 2 or abs(z) == 2) and not (abs(x) == 2 and abs(z) == 2):
                    b.append((x, y, z, "glass", ""))

    # 4 canales de spawn y agua (N, S, E, O)
    for d in range(2, 7):
        for w in range(-1, 2):
            b.append((w, 5, -d, "solid", ""))
            b.append((w, 5, d, "solid", ""))
            b.append((-d, 5, w, "solid", ""))
            b.append((d, 5, w, "solid", ""))
        for w in (-2, 2):
            b.append((w, 6, -d, "solid", ""))
            b.append((w, 7, -d, "leaves", ""))
            b.append((w, 6, d, "solid", ""))
            b.append((w, 7, d, "leaves", ""))
            b.append((-d, 6, w, "solid", ""))
            b.append((-d, 7, w, "leaves", ""))
            b.append((d, 6, w, "solid", ""))
            b.append((d, 7, w, "leaves", ""))

    # Fuentes de agua en los extremos
    for w in range(-1, 2):
        b.append((w, 6, -6, "water", "S"))
        b.append((w, 6, 6, "water", "N"))
        b.append((-6, 6, w, "water", "E"))
        b.append((6, 6, w, "water", "O"))
        b.append((w, 6, -7, "solid", ""))
        b.append((w, 7, -7, "leaves", ""))
        b.append((w, 6, 7, "solid", ""))
        b.append((w, 7, 7, "leaves", ""))
        b.append((-7, 6, w, "solid", ""))
        b.append((-7, 7, w, "leaves", ""))
        b.append((7, 6, w, "solid", ""))
        b.append((7, 7, w, "leaves", ""))

    # 4 cápsulas de aldeanos + zombi en las 4 esquinas
    for sx, sz, dir_z in [(-5, -5, "S"), (5, -5, "S"), (-5, 5, "N"), (5, 5, "N")]:
        for dx in range(-1, 2):
            b.append((sx + dx, 2, sz, "solid", ""))
            b.append((sx + dx, 3, sz, "bed", dir_z))
            b.append((sx + dx, 4, sz, "glass", ""))
        b.append((sx, 2, sz + (2 if sz < 0 else -2), "solid", ""))
        b.append((sx, 3, sz + (2 if sz < 0 else -2), "mob_spot", dir_z))
    return b


def _plano_aldeanos():
    b = []
    for x in range(-4, 5):
        for z in range(-4, 5):
            b.append((x, 0, z, "water" if (x == 0 and z == 0) else "dirt", ""))
    b.append((0, 1, 0, "composter", ""))
    b.append((0, 2, 0, "solid", ""))
    for y in (1, 2):
        for x in range(-5, 6):
            for z in range(-5, 6):
                if abs(x) == 5 or abs(z) == 5:
                    if z == 5 and x == 0:
                        b.append((x, y, z, "trapdoor", "S"))
                    else:
                        b.append((x, y, z, "glass", ""))
    for x in (-2, -1, 1, 2):
        b.append((x, 0, 7, "bed", "N"))
    b.append((0, -1, 6, "water", "E"))
    b.append((1, -1, 6, "water", "E"))
    b.append((2, -1, 6, "rail", "E"))
    return b


def _plano_raids_moderna():
    b = []
    # Zona inferior de golpeo y recogida segura
    for x in range(-2, 3):
        for z in range(-2, 3):
            b.append((x, 0, z, "hopper" if (abs(x) <= 1 and abs(z) <= 1) else "solid", "S"))
    b.append((0, 0, 3, "chest", "N"))
    b.append((1, 0, 3, "chest", "N"))
    for x in range(-1, 2):
        b.append((x, 1, 2, "trapdoor", "S"))
    b.append((0, 1, -3, "bed", "N"))
    b.append((0, 2, -3, "mob_spot", "S"))
    for x in (-1, 1):
        b.append((x, 2, -3, "glass", ""))
    b.append((0, 3, -3, "solid", ""))

    # Tubo de caída 3x3
    for y in range(2, 10):
        for x in range(-2, 3):
            for z in range(-2, 3):
                if abs(x) == 2 or abs(z) == 2:
                    if not (y == 2 and z == 2 and abs(x) <= 1):
                        b.append((x, y, z, "glass", ""))

    # Plataforma superior 9x9 con agua hacia el centro y lava para Ravagers
    for x in range(-4, 5):
        for z in range(-4, 5):
            if abs(x) <= 1 and abs(z) <= 1:
                continue
            b.append((x, 10, z, "solid", ""))
            if abs(x) == 4 or abs(z) == 4:
                b.append((x, 11, z, "solid", ""))
                b.append((x, 12, z, "leaves", ""))
    for cx, cz in [(-3, -3), (3, -3), (-3, 3), (3, 3)]:
        b.append((cx, 11, cz, "water", ""))
    b.append((0, 12, 0, "sign", ""))
    b.append((0, 13, 0, "lava", ""))
    return b


def _plano_raids_stacking():
    b = []
    # Base inferior de golpeo 1x1 + tolvas
    for x in range(-2, 3):
        for z in range(-2, 3):
            b.append((x, 0, z, "solid", ""))
    b.append((0, 0, 0, "hopper", "S"))
    b.append((0, 0, 1, "hopper", "S"))
    b.append((0, 0, 2, "chest", "N"))
    b.append((0, 1, 1, "trapdoor", "S"))

    # Tubo de caída 1x1
    for y in range(1, 11):
        for dx, dz in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            if not (y == 1 and dz == 1):
                b.append((dx, y, dz, "glass", ""))

    # Cápsulas de aldea escalonadas (Stacking)
    for sx, sy in [(-3, 4), (3, 8)]:
        b.append((sx, sy, 0, "solid", ""))
        b.append((sx, sy + 1, 0, "bed", "N"))
        b.append((sx, sy + 1, 1, "mob_spot", "N"))
        b.append((sx, sy + 2, 0, "glass", ""))

    # Plataforma superior 7x7 de raids con hojas anti-spawn
    for x in range(-3, 4):
        for z in range(-3, 4):
            if x == 0 and z == 0:
                continue
            b.append((x, 11, z, "solid", ""))
            if abs(x) == 3 or abs(z) == 3:
                b.append((x, 12, z, "solid", ""))
                b.append((x, 13, z, "leaves", ""))
    b.append((-2, 12, -2, "water", ""))
    b.append((2, 12, 2, "water", ""))
    return b


def _plano_enderman_xp():
    b = []
    # Zona inferior segura con tolvas 3x3 y techo 2 de alto
    for x in range(-2, 3):
        for z in range(-2, 3):
            b.append((x, 0, z, "hopper" if (abs(x) <= 1 and abs(z) <= 1) else "solid", "S"))
    b.append((0, 0, 3, "chest", "N"))
    b.append((1, 0, 3, "chest", "N"))
    for x in range(-2, 3):
        b.append((x, 1, 2, "trapdoor", "S"))
        b.append((x, 3, 3, "solid", ""))
    for y in range(1, 7):
        for x in range(-2, 3):
            for z in range(-2, 3):
                if abs(x) == 2 or abs(z) == 2:
                    if not (y <= 2 and z == 2 and abs(x) <= 1):
                        b.append((x, y, z, "glass", ""))

    # Plataforma superior de spawn con trampillas abiertas y Endermite
    for x in range(-5, 6):
        for z in range(-5, 6):
            if abs(x) <= 1 and abs(z) <= 1:
                continue
            b.append((x, 7, z, "solid", ""))
    for x in range(-1, 2):
        for z in range(-1, 2):
            if abs(x) == 1 or abs(z) == 1:
                b.append((x, 7, z, "trapdoor", ""))
    b.append((0, 10, 0, "rail", ""))
    b.append((0, 11, 0, "mob_spot", ""))
    b.append((0, 12, 0, "carpet", ""))
    return b


def _plano_oro_nether():
    b = []
    # Recogida inferior (Entity Cramming / Looting)
    for x in range(-1, 2):
        for z in range(-1, 2):
            b.append((x, 0, z, "hopper", "E"))
            b.append((x, 1, z, "rail", ""))
    b.append((2, 0, 0, "chest", "N"))
    b.append((2, 0, 1, "chest", "N"))

    # Tubo de caída 3x3
    for y in range(1, 6):
        for x in range(-2, 3):
            for z in range(-2, 3):
                if abs(x) == 2 or abs(z) == 2:
                    b.append((x, y, z, "glass", ""))

    # Anillos de magma + trampillas + Huevo de tortuga central
    for x in range(-5, 6):
        for z in range(-5, 6):
            dist = max(abs(x), abs(z))
            if dist >= 3:
                b.append((x, 6, z, "magma", ""))
            elif dist == 2:
                b.append((x, 6, z, "trapdoor", ""))
    b.append((0, 6, 0, "solid", ""))
    b.append((0, 7, 0, "turtle_egg", ""))
    return b


def _plano_polvora_creepers():
    b = []
    # Base de recogida con hogueras y tolvas
    for x in range(-1, 2):
        for z in range(-1, 2):
            b.append((x, 0, z, "hopper", "E"))
            b.append((x, 1, z, "campfire", ""))
    b.append((2, 0, 0, "chest", "N"))

    # 2 pisos de spawn exclusivos para Creepers (techo de trampillas + alfombras + gato)
    for base_y in (2, 5):
        for x in range(-4, 5):
            for z in range(-4, 5):
                if abs(x) <= 1 and abs(z) <= 1:
                    if abs(x) == 1 or abs(z) == 1:
                        b.append((x, base_y, z, "trapdoor", ""))
                    continue
                b.append((x, base_y, z, "solid", ""))
                b.append((x, base_y + 2, z, "trapdoor", ""))
                if (x + z) % 2 == 0:
                    b.append((x, base_y + 1, z, "carpet", ""))
        b.append((0, base_y + 1, 2, "mob_spot", "N"))
    return b


def _plano_torre_mobs():
    b = []
    # Base 2x2 con tolvas y hogueras
    for x in (-1, 0):
        for z in (-1, 0):
            b.append((x, 0, z, "hopper", "E"))
            b.append((x, 1, z, "campfire", ""))
    b.append((1, 0, 0, "chest", "N"))

    # Tubo de caída
    for y in range(1, 5):
        for x in range(-2, 2):
            for z in range(-2, 2):
                if (x in (-2, 1) or z in (-2, 1)) and not (x in (-2, 1) and z in (-2, 1)):
                    b.append((x, y, z, "glass", ""))

    # 2 pisos hidráulicos en diamante con observadores centrales
    for py in (5, 8):
        for x in range(-4, 5):
            for z in range(-4, 5):
                if abs(x) + abs(z) <= 5:
                    if x in (-1, 0) and z in (-1, 0):
                        continue
                    b.append((x, py, z, "solid", ""))
        b.append((0, py + 1, 0, "observer", "U"))
        b.append((0, py + 2, 0, "water", ""))

    # Techo oscuro con hojas anti-spawn
    for x in range(-5, 6):
        for z in range(-5, 6):
            if abs(x) + abs(z) <= 6:
                b.append((x, 11, z, "solid", ""))
                b.append((x, 12, z, "leaves", ""))
    return b


def _plano_cana_bambu():
    b = []
    for x in range(-4, 4):
        b.append((x, 0, -1, "water", ""))
        b.append((x, 0, 0, "dirt", ""))
        b.append((x, -1, 0, "rail", "E"))
        b.append((x, 1, 0, "leaves", ""))
        b.append((x, 1, 1, "piston", "N"))
        b.append((x, 2, 1, "observer", "N"))
        b.append((x, 1, 2, "solid", ""))
        b.append((x, 2, 2, "redstone", ""))
        b.append((x, 1, -1, "glass", ""))
        b.append((x, 2, -1, "glass", ""))
    b.append((4, -1, 0, "hopper", "E"))
    b.append((5, -1, 0, "chest", "N"))
    return b


def _plano_slimes_pantano():
    b = []
    for x in range(-4, 5):
        for z in range(-4, 5):
            if x == 4:
                b.append((x, 0, z, "magma", ""))
                b.append((x, -1, z, "rail", "S"))
            else:
                b.append((x, 0, z, "solid", ""))
                if (x % 3 == 0) and (z % 3 == 0):
                    b.append((x, 1, z, "carpet", ""))
    b.append((4, -1, 5, "hopper", "S"))
    b.append((4, -1, 6, "chest", "N"))
    b.append((6, 1, 0, "mob_spot", "O"))
    for z in (-1, 1):
        b.append((6, 1, z, "glass", ""))
        b.append((6, 2, z, "glass", ""))
    # Techo oscuro de luz 0-1 arriba
    for x in range(-5, 6):
        for z in range(-5, 6):
            b.append((x, 4, z, "solid", ""))
            b.append((x, 5, z, "leaves", ""))
    return b
    GRANJAS_EFICIENTES = [
    {
        "id": "hierro_rapida",
        "nombre": "Granja de Hierro Ultra Rápida (Estilo IanXO4)",
        "categoria": "Recursos / Minerales",
        "min_ver": "1.14",
        "max_ver": None,
        "eficiencia": "~380 - 420 lingotes/hora (1 módulo)",
        "dificultad": "Fácil (15 min)",
        "ubicacion": "Overworld | Cualquier bioma (a >20 bloques de aldeas o camas)",
        "nota_version": "Funciona igual desde 1.14 hasta 26.4+. Los aldeanos deben dormir 1 segundo al inicio.",
        "materiales": [
            ("Bloques sólidos de construcción", 64),
            ("Camas (cualquier color)", 3),
            ("Bote de madera", 1),
            ("Tolvas (Hoppers)", 3),
            ("Cofres", 2),
            ("Carteles (Signs)", 4),
            ("Hojas (anti-spawn)", 32),
            ("Cubos de agua", 2),
            ("Cubo de lava", 1),
            ("Name Tag", 1),
            ("Aldeanos", 3),
            ("Zombi hostil", 1),
        ],
        "pasos": [
            "1. Prepara la cápsula de 3x3 y pon 3 camas juntas mirando al zombi.",
            "2. Encierra a los 3 aldeanos dentro (con paredes de cristal o bloque sólido).",
            "3. A 2 bloques de distancia atrapa al zombi en un bote con techo arriba para que no se queme.",
            "4. Encima construye la plataforma rodeada de muro + hojas arriba (anti-spawn).",
            "5. Pon el agua en la esquina empujando hacia el matadero opuesto con tolvas, carteles y lava.",
        ],
        "plano_3d": _plano_hierro_rapida(),
    },
    {
        "id": "hierro_mega",
        "nombre": "Mega Granja de Hierro (4 Módulos / Cuádruple)",
        "categoria": "Recursos / Minerales",
        "min_ver": "1.16",
        "max_ver": None,
        "eficiencia": "~1,400 - 1,600 lingotes/hora",
        "dificultad": "Media (45 min)",
        "ubicacion": "Overworld | Zona despejada o sobre océano (lejos de aldeas)",
        "nota_version": "Compatible hasta 26.4+. Cada módulo está separado para sumar spawns simultáneos.",
        "materiales": [
            ("Bloques sólidos", 320),
            ("Cristal", 128),
            ("Hojas (anti-spawn)", 192),
            ("Camas", 12),
            ("Tolvas", 9),
            ("Cofres", 4),
            ("Carteles", 12),
            ("Cubos de agua", 8),
            ("Cubo de lava", 1),
            ("Aldeanos", 12),
            ("Zombis con Name Tag", 4),
        ],
        "pasos": [
            "1. Construye el pozo central de 3x3 con las 9 tolvas abajo, carteles encima y lava en el centro.",
            "2. Levanta los 4 canales en cruz con agua empujando hacia el pozo central y bordes con hojas.",
            "3. En las 4 esquinas haz las cápsulas con 3 camas, 3 aldeanos y 1 zombi frente a cada una.",
            "4. Cubre todo el suelo exterior alrededor con hojas o losas para evitar spawns fuera.",
        ],
        "plano_3d": _plano_hierro_mega(),
    },
    {
        "id": "aldeanos_impulsesv",
        "nombre": "Granja de Aldeanos Automática (ImpulseSV)",
        "categoria": "Aldeanos y Esmeraldas",
        "min_ver": "1.14",
        "max_ver": None,
        "eficiencia": "~12 - 15 aldeanos bebés/hora (AFK)",
        "dificultad": "Fácil (20 min)",
        "ubicacion": "Overworld | A >100 bloques de tu centro de trading",
        "nota_version": "Compatible hasta 26.4+. Requiere mobGriefing en true para recoger cultivos.",
        "materiales": [
            ("Cristal", 80),
            ("Tierra / Césped", 81),
            ("Zanahorias o Patatas", 81),
            ("Camas", 4),
            ("Compostador", 1),
            ("Trampillas", 6),
            ("Cubo de agua", 1),
            ("Vagonetas y rieles", 24),
            ("Aldeanos iniciales", 2),
        ],
        "pasos": [
            "1. Haz cultivo de 9x9 con agua al centro, compostador encima y un bloque sólido arriba.",
            "2. Rodea el cultivo con cristal de 2 de alto y una salida de 1x2 con trampillas.",
            "3. Detrás pon 4 camas mirando al hueco y corriente de agua debajo para recoger los bebés.",
            "4. Mete 2 aldeanos granjeros y dales zanahorias o patatas.",
        ],
        "plano_3d": _plano_aldeanos(),
    },
    {
        "id": "raids_moderna",
        "nombre": "Granja de Raids / Tótems / Esmeraldas (Post-1.21)",
        "categoria": "Aldeanos y Esmeraldas",
        "min_ver": "1.21",
        "max_ver": None,
        "eficiencia": "~1,200+ esmeraldas/h + Tótems + Redstone",
        "dificultad": "Media-Alta (40 min)",
        "ubicacion": "Overworld | Océano profundo (Y=155+)",
        "nota_version": "Adaptada al Frasco Ominoso (1.21 hasta 26.4+).",
        "materiales": [
            ("Bloques sólidos", 320),
            ("Hojas", 256),
            ("Cristal", 64),
            ("Tolvas", 9),
            ("Cofres", 4),
            ("Cubos de agua", 4),
            ("Cubo de lava", 1),
            ("Carteles", 4),
            ("Cama + Aldeano", 2),
            ("Espada Saqueo III", 1),
        ],
        "pasos": [
            "1. Sobre océano (>150 bloques de costa), construye la base inferior con 9 tolvas y cofres.",
            "2. Encierra 1 aldeano con 1 cama justo detrás de tu zona de golpeo.",
            "3. Levanta el tubo 3x3 de cristal y arriba haz la plataforma 9x9 con bordes de hojas.",
            "4. Pon agua en las 4 esquinas hacia el tubo y lava en altura para quemar Ravagers; bebe Frasco Ominoso V.",
        ],
        "plano_3d": _plano_raids_moderna(),
    },
    {
        "id": "raids_stacking",
        "nombre": "Granja de Raids Stacking (IanXO4)",
        "categoria": "Aldeanos y Esmeraldas",
        "min_ver": "1.16",
        "max_ver": "1.20.6",
        "eficiencia": "~3,500+ esmeraldas/h + Cientos de Tótems",
        "dificultad": "Media (35 min)",
        "ubicacion": "Overworld | Océano junto a Outpost",
        "nota_version": "SOLO hasta 1.20.6 (parcheada en 1.21+ por cambio de Bad Omen).",
        "materiales": [
            ("Bloques sólidos", 256),
            ("Hojas", 192),
            ("Cristal", 64),
            ("Tolvas", 4),
            ("Cofres", 2),
            ("Trampillas", 6),
            ("Camas y Aldeanos", 4),
        ],
        "pasos": [
            "1. Haz el tubo de caída 1x1 sobre océano con tolvas y trampilla abajo.",
            "2. Coloca las dos cápsulas escalonadas de aldeano con cama a distintas alturas.",
            "3. Arriba construye la plataforma 7x7 rodeada de hojas con agua empujando al agujero central.",
        ],
        "plano_3d": _plano_raids_stacking(),
    },
    {
        "id": "enderman_xp",
        "nombre": "Granja de Enderman (XP Máxima + Perlas)",
        "categoria": "XP / Combate",
        "min_ver": "1.13",
        "max_ver": None,
        "eficiencia": "Nivel 0 a 30 en ~45 segundos",
        "dificultad": "Fácil-Media (25 min)",
        "ubicacion": "El End | Y=1 a 128+ bloques de la isla",
        "nota_version": "La granja de XP más rápida del juego desde 1.13 hasta 26.4+.",
        "materiales": [
            ("Hojas (puente)", 192),
            ("Bloques sólidos", 320),
            ("Vagoneta + Riel", 2),
            ("Trampillas", 12),
            ("Tolvas", 9),
            ("Cofres", 4),
            ("Name Tag", 1),
            ("Perlas de Ender", 24),
        ],
        "pasos": [
            "1. Haz puente de hojas 128 bloques hacia el vacío y baja a Y=1.",
            "2. Arma el pozo 3x3 con tolvas, cofres y tu pasillo cubierto con techo a 2 bloques.",
            "3. Sube el tubo de cristal y construye la plataforma de spawn con trampillas abiertas en el borde.",
            "4. Pon el riel con Endermite con Name Tag encima del centro para atraer a todos.",
        ],
        "plano_3d": _plano_enderman_xp(),
    },
    {
        "id": "oro_xp_nether",
        "nombre": "Granja de Oro y XP AFK (Techo del Nether)",
        "categoria": "XP / Combate",
        "min_ver": "1.16",
        "max_ver": None,
        "eficiencia": "~250 bloques oro/h + XP nivel 100+",
        "dificultad": "Media-Alta (50 min)",
        "ubicacion": "Nether | Techo (Y=240) en bioma Nether Wastes",
        "nota_version": "Compatible hasta 26.4+.",
        "materiales": [
            ("Bloques de Magma", 512),
            ("Cristal", 256),
            ("Bloques sólidos", 192),
            ("Huevos de Tortuga", 1),
            ("Trampillas", 16),
            ("Tolvas", 9),
            ("Cofres", 4),
            ("Vagonetas + Rieles", 24),
        ],
        "pasos": [
            "1. Sube al techo del Nether (Y=128+) en Nether Wastes y sube hasta Y=240.",
            "2. Construye abajo las 9 tolvas con rieles/vagonetas (Entity Cramming) y tubo de cristal 3x3.",
            "3. Arriba pon el anillo de Magma, trampillas abiertas en el pozo y Huevo de Tortuga al centro.",
        ],
        "plano_3d": _plano_oro_nether(),
    },
    {
        "id": "polvora_creepers",
        "nombre": "Granja de Pólvora / Creepers (Gatos)",
        "categoria": "Mobs y Drops",
        "min_ver": "1.18",
        "max_ver": None,
        "eficiencia": "~1,500 - 2,400 pólvora/hora",
        "dificultad": "Media (40 min)",
        "ubicacion": "Overworld | Océano profundo (Y=150+)",
        "nota_version": "Regla de luz 0 (1.18–26.4+).",
        "materiales": [
            ("Bloques sólidos", 512),
            ("Trampillas (techo)", 384),
            ("Alfombras o botones", 128),
            ("Gatos domesticados", 2),
            ("Hogueras", 9),
            ("Tolvas", 9),
            ("Cofres", 4),
        ],
        "pasos": [
            "1. Sube 80+ bloques sobre océano y pon la base de tolvas + hogueras.",
            "2. Construye los pisos de 2 de alto con el techo cubierto de trampillas.",
            "3. Coloca alfombras para evitar arañas y 1 gato sentado cerca del hueco central en cada piso.",
        ],
        "plano_3d": _plano_polvora_creepers(),
    },
    {
        "id": "mobs_hidraulica",
        "nombre": "Granja General de Mobs (Torre Hidráulica)",
        "categoria": "Mobs y Drops",
        "min_ver": "1.18",
        "max_ver": None,
        "eficiencia": "~3,500+ ítems/hora",
        "dificultad": "Media (35 min)",
        "ubicacion": "Overworld | Océano profundo",
        "nota_version": "Muy estable hasta 26.4+.",
        "materiales": [
            ("Bloques sólidos", 640),
            ("Dispensadores", 4),
            ("Cubos de agua", 4),
            ("Observadores", 6),
            ("Tolvas de recogida", 4),
            ("Cofres", 2),
            ("Hogueras", 4),
            ("Hojas", 256),
        ],
        "pasos": [
            "1. Haz el matadero inferior con 4 tolvas, hogueras y tubo central 2x2.",
            "2. Construye los pisos en diamante con dispensadores/observadores al centro con agua.",
            "3. Tapa arriba con techo opaco amplio y cubre la parte superior con hojas.",
        ],
        "plano_3d": _plano_torre_mobs(),
    },
    {
        "id": "cana_bambu",
        "nombre": "Granja de Caña de Azúcar / Bambú (Observadores)",
        "categoria": "Cultivos",
        "min_ver": "1.14",
        "max_ver": None,
        "eficiencia": "~800 - 3,000+ ítems/hora",
        "dificultad": "Fácil (15 min)",
        "ubicacion": "Overworld | Cerca de tu base",
        "nota_version": "Cero pérdida usando vagoneta con tolva debajo.",
        "materiales": [
            ("Arena o Tierra", 16),
            ("Caña o Bambú", 16),
            ("Pistones normales", 16),
            ("Observadores", 16),
            ("Redstone", 16),
            ("Cristal", 48),
            ("Rieles + Vagoneta tolva", 21),
            ("Tolvas y Cofres", 4),
            ("Cubo de agua", 2),
        ],
        "pasos": [
            "1. Haz canal de agua junto a la fila de tierra y pon rieles debajo hacia la tolva y cofre.",
            "2. Coloca pistones detrás en el 2do bloque y observadores arriba en el 3er bloque.",
            "3. Conecta con bloques y Redstone atrás y cierra el frente con cristal.",
        ],
        "plano_3d": _plano_cana_bambu(),
    },
    {
        "id": "slimes_pantano",
        "nombre": "Granja de Slimes en Pantano (Sin cavar)",
        "categoria": "Mobs y Drops",
        "min_ver": "1.19",
        "max_ver": None,
        "eficiencia": "~500 - 800 bolas de slime/hora",
        "dificultad": "Fácil (20 min)",
        "ubicacion": "Overworld | Bioma Swamp (Y=51 a Y=69)",
        "nota_version": "Usa hongos marrones (luz 1) desde 1.19 hasta 26.4+.",
        "materiales": [
            ("Bloques sólidos", 256),
            ("Hongos marrones", 32),
            ("Bloques de Magma", 32),
            ("Gólems de hierro", 1),
            ("Tolvas y Cofres", 4),
            ("Vagoneta tolva + Rieles", 12),
            ("Hojas", 128),
        ],
        "pasos": [
            "1. Haz plataforma en Pantano a Y=60 con techo oscuro arriba cubierto de hojas.",
            "2. Pon hongos marrones cada 3 bloques para impedir otros mobs y dejar salir Slimes.",
            "3. Pon zanja de Magma en el borde con un Gólem de Hierro protegido y riel con vagoneta debajo.",
        ],
        "plano_3d": _plano_slimes_pantano(),
    },
]


class PanelGranjas:
    def __init__(self, parent, obtener_version_cb, puerto_holograma=25600):
        self.parent = parent
        self.obtener_version_cb = obtener_version_cb
        self.puerto_holograma = puerto_holograma
        self.granjas_filtradas = []
        self.granja_actual = None
        self.checks_materiales = {}
        self.pos_jugador = None
        self.ancla_mundo = None
        self._celdas_dibujadas = []

        self._construir_ui()
        self.actualizar_por_version()

    def _construir_ui(self):
        top = ttk.Frame(self.parent)
        top.pack(fill=tk.X, pady=(0, 6))

        self.lbl_version = ttk.Label(top, text="Versión: --", font=("Segoe UI", 9, "bold"), foreground=FG_OK)
        self.lbl_version.pack(side=tk.LEFT)

        self.var_solo_compatibles = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            top,
            text="Solo compatibles con mi versión",
            variable=self.var_solo_compatibles,
            command=self.aplicar_filtros
        ).pack(side=tk.RIGHT)

        fila_sel = ttk.Frame(self.parent)
        fila_sel.pack(fill=tk.X, pady=(0, 6))

        categorias = ["Todas"] + sorted({g["categoria"] for g in GRANJAS_EFICIENTES})
        self.combo_cat = ttk.Combobox(fila_sel, values=categorias, state="readonly", width=19)
        self.combo_cat.set("Todas")
        self.combo_cat.pack(side=tk.LEFT, padx=(0, 6))
        self.combo_cat.bind("<<ComboboxSelected>>", lambda e: self.aplicar_filtros())

        self.combo_granja = ttk.Combobox(fila_sel, state="readonly")
        self.combo_granja.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.combo_granja.bind("<<ComboboxSelected>>", self.al_seleccionar_granja)

        self.sub_nb = ttk.Notebook(self.parent)
        self.sub_nb.pack(fill=tk.BOTH, expand=True)

        self.tab_resumen = ttk.Frame(self.sub_nb, padding=8)
        self.tab_materiales = ttk.Frame(self.sub_nb, padding=8)
        self.tab_plano = ttk.Frame(self.sub_nb, padding=8)
        self.tab_montaje = ttk.Frame(self.sub_nb, padding=8)

        self.sub_nb.add(self.tab_resumen, text=" Resumen ")
        self.sub_nb.add(self.tab_materiales, text=" Materiales ")
        self.sub_nb.add(self.tab_plano, text=" Plano / Dirección ")
        self.sub_nb.add(self.tab_montaje, text=" Pasos ")

        # Resumen
        self.lbl_titulo = ttk.Label(self.tab_resumen, text="", font=("Segoe UI", 10, "bold"), wraplength=500)
        self.lbl_titulo.pack(anchor=tk.W, pady=(0, 6))

        self.txt_resumen = tk.Text(
            self.tab_resumen, wrap=tk.WORD, height=16, font=("Segoe UI", 9),
            relief=tk.FLAT, bg=BG_INPUT, fg=FG_TEXT, padx=10, pady=8, highlightthickness=1, highlightbackground=BORDER
        )
        self.txt_resumen.pack(fill=tk.BOTH, expand=True)
        self.txt_resumen.config(state=tk.DISABLED)

        # Materiales
        barra_mat = ttk.Frame(self.tab_materiales)
        barra_mat.pack(fill=tk.X, pady=(0, 5))
        self.lbl_progreso_mat = ttk.Label(barra_mat, text="0/0 listos", font=("Segoe UI", 9, "bold"), foreground=FG_OK)
        self.lbl_progreso_mat.pack(side=tk.LEFT)
        ttk.Button(barra_mat, text="Reiniciar", width=9, command=self.reiniciar_checks).pack(side=tk.RIGHT, padx=(4, 0))
        ttk.Button(barra_mat, text="Copiar lista", width=11, command=self.copiar_materiales).pack(side=tk.RIGHT)

        cont_scroll = ttk.Frame(self.tab_materiales)
        cont_scroll.pack(fill=tk.BOTH, expand=True)
        self.canvas_mat = tk.Canvas(cont_scroll, highlightthickness=0, bg=BG_CARD)
        scroll_mat = ttk.Scrollbar(cont_scroll, orient=tk.VERTICAL, command=self.canvas_mat.yview)
        self.frame_checks = ttk.Frame(self.canvas_mat)
        self.frame_checks.bind("<Configure>", lambda e: self.canvas_mat.configure(scrollregion=self.canvas_mat.bbox("all")))
        self.canvas_mat.create_window((0, 0), window=self.frame_checks, anchor="nw")
        self.canvas_mat.configure(yscrollcommand=scroll_mat.set)
        self.canvas_mat.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_mat.pack(side=tk.RIGHT, fill=tk.Y)

        # Plano por capas + Ancla mundo + Emisor UDP
        ctrl_plano = ttk.Frame(self.tab_plano)
        ctrl_plano.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(ctrl_plano, text="Frente:").pack(side=tk.LEFT)
        self.combo_dir = ttk.Combobox(ctrl_plano, values=[NOMBRES_DIR[d] for d in DIRS_ORDEN], state="readonly", width=12)
        self.combo_dir.current(0)
        self.combo_dir.pack(side=tk.LEFT, padx=(4, 8))
        self.combo_dir.bind("<<ComboboxSelected>>", lambda e: self.dibujar_plano())

        ttk.Label(ctrl_plano, text="Capa Y:").pack(side=tk.LEFT)
        self.combo_capa = ttk.Combobox(ctrl_plano, state="readonly", width=6)
        self.combo_capa.pack(side=tk.LEFT, padx=(4, 8))
        self.combo_capa.bind("<<ComboboxSelected>>", lambda e: self.dibujar_plano())

        ttk.Button(ctrl_plano, text="Anclar aquí (Mi pos.)", command=self.anclar_en_pos_actual).pack(side=tk.RIGHT)

        btns_holo = ttk.Frame(self.tab_plano)
        btns_holo.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(btns_holo, text="Enviar Holograma al Juego (UDP)", style="Accent.TButton", command=self.enviar_holograma_al_juego).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(btns_holo, text="Ocultar", width=9, command=self.ocultar_holograma_en_juego).pack(side=tk.RIGHT)

        self.lbl_holo_estado = ttk.Label(
            self.tab_plano,
            text="Haz clic en un bloque del plano para ver su coordenada exacta y dirección.",
            foreground=FG_MUTED,
            font=("Segoe UI", 8)
        )
        self.lbl_holo_estado.pack(anchor=tk.W, pady=(0, 4))

        self.canvas_plano = tk.Canvas(self.tab_plano, bg="#141820", height=250, highlightthickness=1, highlightbackground=BORDER)
        self.canvas_plano.pack(fill=tk.BOTH, expand=True)
        self.canvas_plano.bind("<Button-1>", self._al_clicar_plano)

        # Pasos
        cont_mont = ttk.Frame(self.tab_montaje)
        cont_mont.pack(fill=tk.BOTH, expand=True)
        scroll_mont = ttk.Scrollbar(cont_mont, orient=tk.VERTICAL)
        self.txt_montaje = tk.Text(
            cont_mont, wrap=tk.WORD, font=("Segoe UI", 9),
            bg=BG_INPUT, fg=FG_TEXT, relief=tk.FLAT,
            yscrollcommand=scroll_mont.set, padx=8, pady=8, highlightthickness=1, highlightbackground=BORDER
        )
        scroll_mont.config(command=self.txt_montaje.yview)
        self.txt_montaje.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_mont.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_montaje.tag_configure("titulo", font=("Segoe UI", 9, "bold"), foreground=FG_OK)
        self.txt_montaje.config(state=tk.DISABLED)

    def _orientacion_actual(self) -> str:
        idx = self.combo_dir.current()
        return DIRS_ORDEN[idx] if 0 <= idx < len(DIRS_ORDEN) else "N"

    def actualizar_posicion_jugador(self, px: int, py: int, pz: int):
        self.pos_jugador = (px, py, pz)

    def anclar_en_pos_actual(self):
        if not self.pos_jugador:
            messagebox.showinfo("Esperando posición", "Entra a un mundo o servidor primero para detectar tu posición (X, Y, Z).")
            return
        self.ancla_mundo = self.pos_jugador
        self.lbl_holo_estado.config(
            text=f"✔ Anclado en X:{self.ancla_mundo[0]} Y:{self.ancla_mundo[1]} Z:{self.ancla_mundo[2]} — Haz clic en cualquier bloque.",
            foreground=FG_OK
        )
        self.dibujar_plano()

    def actualizar_por_version(self):
        ver = self.obtener_version_cb() or "26.3"
        self.lbl_version.config(text=f"Versión seleccionada: {ver}")
        self.aplicar_filtros()

    def aplicar_filtros(self):
        ver = self.obtener_version_cb() or "26.3"
        cat = self.combo_cat.get()
        solo_comp = self.var_solo_compatibles.get()

        lista = []
        for g in GRANJAS_EFICIENTES:
            if cat != "Todas" and g["categoria"] != cat:
                continue
            comp = es_compatible(ver, g["min_ver"], g["max_ver"])
            if solo_comp and not comp:
                continue
            lista.append((g, comp))

        self.granjas_filtradas = lista
        if not lista:
            self.combo_granja.config(values=["(Sin granjas en este filtro)"])
            self.combo_granja.current(0)
            self.granja_actual = None
            return

        self.combo_granja.config(values=[f"{'✔' if c else '✖'} {g['nombre']}" for g, c in lista])
        self.combo_granja.current(0)
        self.al_seleccionar_granja()

    def al_seleccionar_granja(self, event=None):
        idx = self.combo_granja.current()
        if idx < 0 or idx >= len(self.granjas_filtradas):
            return
        self.granja_actual, compatible = self.granjas_filtradas[idx]
        self._mostrar_detalles(self.granja_actual, compatible)

    def _mostrar_detalles(self, g: dict, compatible: bool):
        ver = self.obtener_version_cb() or "26.3"
        rango = f"{g['min_ver']} → {g['max_ver'] if g['max_ver'] else 'Actual (26.4+)'}"
        estado = f"✔ Compatible con {ver}" if compatible else f"✖ NO recomendada para {ver} (solo {rango})"

        self.lbl_titulo.config(text=g["nombre"])
        self.txt_resumen.config(state=tk.NORMAL)
        self.txt_resumen.delete("1.0", tk.END)
        self.txt_resumen.insert("1.0", (
            f"Estado: {estado}\n"
            f"Versiones válidas: {rango}\n\n"
            f"⚡ Eficiencia: {g['eficiencia']}\n"
            f"🛠 Dificultad: {g['dificultad']}\n"
            f"📍 Dónde construir: {g['ubicacion']}\n\n"
            f"📌 Nota técnica:\n{g['nota_version']}"
        ))
        self.txt_resumen.config(state=tk.DISABLED)

        for w in self.frame_checks.winfo_children():
            w.destroy()
        gid = g["id"]
        for i, (item, cant) in enumerate(g["materiales"]):
            clave = (gid, i)
            if clave not in self.checks_materiales:
                self.checks_materiales[clave] = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                self.frame_checks,
                text=f"{formatear_cantidad(cant)} — {item}",
                variable=self.checks_materiales[clave],
                command=self._actualizar_contador_materiales
            ).pack(anchor=tk.W, pady=1)
        self._actualizar_contador_materiales()
        self.canvas_mat.yview_moveto(0)

        capas = sorted({y for _, y, _, _, _ in g.get("plano_3d", [])})
        self.combo_capa.config(values=[str(c) for c in capas] if capas else ["0"])
        self.combo_capa.current(0)
        self.dibujar_plano()

        self.txt_montaje.config(state=tk.NORMAL)
        self.txt_montaje.delete("1.0", tk.END)
        self.txt_montaje.insert(tk.END, "PASOS DE CONSTRUCCIÓN:\n\n", "titulo")
        for paso in g["pasos"]:
            self.txt_montaje.insert(tk.END, f"{paso}\n\n")
        self.txt_montaje.config(state=tk.DISABLED)
        self.txt_montaje.yview_moveto(0)

    def dibujar_plano(self):
        self.canvas_plano.delete("all")
        self._celdas_dibujadas = []
        if not self.granja_actual:
            return
        plano = self.granja_actual.get("plano_3d", [])
        if not plano:
            return

        ori = self._orientacion_actual()
        rotados = rotar_plano(plano, ori)
        try:
            capa_y = int(self.combo_capa.get())
        except ValueError:
            capa_y = 0

        bloques_capa = [(x, z, tipo, d) for x, y, z, tipo, d in rotados if y == capa_y]
        if not bloques_capa:
            self.canvas_plano.create_text(220, 120, text=f"Capa Y+{capa_y} vacía", fill=FG_TEXT)
            return

        xs = [x for x, _, _, _ in bloques_capa]
        zs = [z for _, z, _, _ in bloques_capa]
        min_x, max_x = min(xs), max(xs)
        min_z, max_z = min(zs), max(zs)

        ancho_c = max(self.canvas_plano.winfo_width(), 500)
        alto_c = max(self.canvas_plano.winfo_height(), 250)
        cols = max_x - min_x + 1
        filas = max_z - min_z + 1
        celda = max(14, min(28, (ancho_c - 175) // max(cols, 1), (alto_c - 34) // max(filas, 1)))

        ox, oy = 14, 24
        ancla_txt = f"Ancla: {self.ancla_mundo}" if self.ancla_mundo else "Sin ancla (usa 'Anclar aquí')"
        self.canvas_plano.create_text(
            ox, 11, anchor="w", fill="#7fe3ff", font=("Segoe UI", 8, "bold"),
            text=f"Capa Y+{capa_y} | Frente: {NOMBRES_DIR[ori]} | {ancla_txt}"
        )

        tipos_vistos = set()
        for x, z, tipo, d in bloques_capa:
            tipos_vistos.add(tipo)
            color, _ = COLORES_BLOQUES.get(tipo, ("#cccccc", tipo))
            px1 = ox + (x - min_x) * celda
            py1 = oy + (z - min_z) * celda
            px2, py2 = px1 + celda, py1 + celda
            es_centro = (x == 0 and z == 0)
            self.canvas_plano.create_rectangle(
                px1, py1, px2, py2,
                fill=color,
                outline="#facc15" if es_centro else "#1e293b",
                width=2 if es_centro else 1
            )
            if d in FLECHAS_DIR:
                self.canvas_plano.create_text(
                    (px1 + px2) // 2, (py1 + py2) // 2,
                    text=FLECHAS_DIR[d], fill="white", font=("Segoe UI", max(8, celda // 2), "bold")
                )
            self._celdas_dibujadas.append((px1, py1, px2, py2, x, capa_y, z, tipo, d))

        lx = ox + cols * celda + 14
        ly = 26
        for tipo in sorted(tipos_vistos):
            color, nombre = COLORES_BLOQUES.get(tipo, ("#cccccc", tipo))
            self.canvas_plano.create_rectangle(lx, ly, lx + 11, ly + 11, fill=color, outline="#555")
            self.canvas_plano.create_text(lx + 16, ly + 5, anchor="w", text=nombre, fill=FG_TEXT, font=("Segoe UI", 8))
            ly += 15

    def _al_clicar_plano(self, event):
        for px1, py1, px2, py2, dx, dy, dz, tipo, d in self._celdas_dibujadas:
            if px1 <= event.x <= px2 and py1 <= event.y <= py2:
                _, nombre = COLORES_BLOQUES.get(tipo, ("", tipo))
                dir_txt = f" | Mirando a: {NOMBRES_DIR[d]}" if d in NOMBRES_DIR else ""
                if self.ancla_mundo:
                    wx = self.ancla_mundo[0] + dx
                    wy = self.ancla_mundo[1] + dy
                    wz = self.ancla_mundo[2] + dz
                    pos_txt = f"Mundo: X:{wx} Y:{wy} Z:{wz}"
                else:
                    pos_txt = f"Relativo: dx={dx:+d}, dy={dy:+d}, dz={dz:+d}"
                self.lbl_holo_estado.config(text=f"▶ {nombre}{dir_txt} | {pos_txt}", foreground=FG_OK)
                break

    def enviar_holograma_al_juego(self):
        if not self.granja_actual:
            return
        ori = self._orientacion_actual()
        rotados = rotar_plano(self.granja_actual.get("plano_3d", []), ori)
        origen = self.ancla_mundo or self.pos_jugador or (0, 0, 0)
        payload = {
            "accion": "mostrar",
            "granja": self.granja_actual["id"],
            "orientacion": ori,
            "origen": {"x": origen[0], "y": origen[1], "z": origen[2]},
            "bloques": [
                {"x": x, "y": y, "z": z, "b": tipo, "d": d}
                for x, y, z, tipo, d in rotados
            ],
        }
        self._enviar_udp(payload)
        self.lbl_holo_estado.config(
            text=f"✔ Plano enviado ({NOMBRES_DIR[ori]} - {len(rotados)} bloques) en origen {origen}",
            foreground=FG_OK
        )

    def ocultar_holograma_en_juego(self):
        self._enviar_udp({"accion": "ocultar"})
        self.lbl_holo_estado.config(text="Holograma ocultado.", foreground=FG_MUTED)

    def _enviar_udp(self, data: dict):
        try:
            mensaje = json.dumps(data, separators=(",", ":")).encode("utf-8")
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(mensaje, ("127.0.0.1", self.puerto_holograma))
        except Exception as e:
            messagebox.showerror("Error UDP", f"No se pudo enviar al juego:\n{e}")

    def _actualizar_contador_materiales(self):
        if not self.granja_actual:
            self.lbl_progreso_mat.config(text="0/0 listos")
            return
        gid = self.granja_actual["id"]
        total = len(self.granja_actual["materiales"])
        listos = sum(
            1 for i in range(total)
            if self.checks_materiales.get((gid, i), tk.BooleanVar(value=False)).get()
        )
        self.lbl_progreso_mat.config(text=f"{listos}/{total} listos")

    def reiniciar_checks(self):
        if not self.granja_actual:
            return
        gid = self.granja_actual["id"]
        for i in range(len(self.granja_actual["materiales"])):
            if (gid, i) in self.checks_materiales:
                self.checks_materiales[(gid, i)].set(False)
        self._actualizar_contador_materiales()

    def copiar_materiales(self):
        if not self.granja_actual:
            return
        lineas = [f"Materiales - {self.granja_actual['nombre']}:"]
        for item, cant in self.granja_actual["materiales"]:
            lineas.append(f"- {formatear_cantidad(cant)}: {item}")
        self.parent.clipboard_clear()
        self.parent.clipboard_append("\n".join(lineas))
        messagebox.showinfo("Copiado", "Lista de materiales copiada al portapapeles.")
