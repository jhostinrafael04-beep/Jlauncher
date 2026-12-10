import re
import tkinter as tk
from tkinter import ttk, messagebox


def parsear_version(ver_str: str) -> tuple:
    """Convierte '1.21.4' o '26.3' en tupla comparable (26, 3, 0) > (1, 21, 4)."""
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
        "nota_version": "Funciona igual desde 1.14 hasta 26.4+. Ideal como primera granja del mundo.",
        "materiales": [
            ("Bloques sólidos de construcción", 64),
            ("Camas (cualquier color)", 3),
            ("Bote de madera", 1),
            ("Tolvas (Hoppers)", 3),
            ("Cofres", 2),
            ("Carteles (Signs)", 4),
            ("Puertas de valla (Fence Gates)", 2),
            ("Cubos de agua", 2),
            ("Cubo de lava", 1),
            ("Etiqueta (Name Tag) o ítem para el zombi", 1),
            ("Aldeanos", 3),
            ("Zombi hostil", 1),
        ],
        "pasos": [
            "1. Cava un hoyo de 3x3 y 4 bloques de profundidad (o hazlo elevado 7 bloques sobre el suelo).",
            "2. En el fondo coloca las 3 camas juntas. Deja 2 bloques libres sobre las camas y tapa el techo con bloques sólidos.",
            "3. Mete 3 aldeanos ahí dentro (no necesitan mesa de trabajo ni comida).",
            "4. A 2 bloques de distancia (separado por un hueco de aire de 1 bloque de ancho para que los aldeanos lo vean), coloca al zombi dentro de un bote para que no despawnee (o ponle Name Tag y bloque sólido encima para que no se queme).",
            "5. Encima del techo de los aldeanos, crea una plataforma de 5x5 rodeada de muro de 2 de alto (usa hojas o losas arriba del muro para que el gólem no aparezca fuera).",
            "6. En una esquina coloca 1 cubo de agua para empujar al gólem hacia la esquina opuesta, donde harás el matadero de 2x2.",
            "7. Pon 3 tolvas conectadas a un cofre doble, carteles a la altura de los pies/cuerpo del gólem (en el 2do bloque sobre las tolvas) y el cubo de lava encima de los carteles.",
            "8. Aclara o cubre con hojas/botones cualquier superficie sólida en un radio de 8 bloques alrededor para forzar que el gólem siempre nazca dentro del agua.",
        ],
        "esquema": (
            "VISTA LATERAL SIMPLIFICADA:\n"
            "  [Hojas/Muro] [Agua -----> ][Lava/Cartel] <- Plataforma 5x5\n"
            "  [Bloques   ] [Bloques    ][Tolvas->Cofre]\n"
            "  [Aldeanos x3 + 3 Camas] | [Zombi en bote]\n"
            "\n"
            "REGLA DE ORO:\n"
            "  • Los aldeanos deben poder dormir 1 segundo de noche al inicio\n"
            "    para activar el conteo de 'aldea' y empezar a generar gólems."
        ),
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
        "nota_version": "Compatible hasta 26.4+. Usa la regla de 16+ bloques entre cápsulas de aldeanos.",
        "materiales": [
            ("Bloques sólidos", 320),
            ("Cristal", 128),
            ("Hojas (para anti-spawn)", 192),
            ("Camas", 12),
            ("Tolvas (Hoppers)", 9),
            ("Cofres", 4),
            ("Carteles", 12),
            ("Cubos de agua", 8),
            ("Cubo de lava", 1),
            ("Vagoneta + rieles (para zombi central)", 16),
            ("Aldeanos", 12),
            ("Zombi con Name Tag", 1),
        ],
        "pasos": [
            "1. Construye una cámara central de caída de 4x4 que baje al menos 18 bloques hacia el matadero con tolvas y lava.",
            "2. Alrededor de esa caída, coloca 4 plataformas de agua de 7x7 separadas entre sí por al menos 16 bloques (distancia entre grupos de aldeanos).",
            "3. Debajo de cada plataforma pon una cápsula con 3 aldeanos y 3 camas.",
            "4. Haz un circuito circular de rieles para que 1 zombi en vagoneta pase frente a las 4 cápsulas asustando y soltando la línea de visión (esto reinicia el ciclo y maximiza la tasa).",
            "5. Alternativamente, pon 1 zombi en bote por cada módulo si prefieres cero rieles.",
            "6. Cubre todos los bordes exteriores con hojas para que ningún gólem aparezca fuera de las plataformas.",
        ],
        "esquema": (
            "VISTA SUPERIOR (SEPARACIÓN MÍNIMA 16 BLOQUES ENTRE CÁPSULAS):\n"
            "             [Cápsula Norte: 3 Aldeanos]\n"
            "                         |\n"
            "  [Oeste: 3] --- [Matadero Central] --- [Este: 3]\n"
            "                         |\n"
            "             [Cápsula Sur: 3 Aldeanos]"
        ),
    },
    {
        "id": "aldeanos_impulsesv",
        "nombre": "Granja de Aldeanos Automática (Estilo ImpulseSV)",
        "categoria": "Aldeanos y Esmeraldas",
        "min_ver": "1.14",
        "max_ver": None,
        "eficiencia": "~12 - 15 aldeanos bebés/hora (AFK)",
        "dificultad": "Fácil (20 min)",
        "ubicacion": "Overworld | A >100 bloques de tu centro de trading",
        "nota_version": "Funciona sin cambios hasta 26.4+. Mantén mobGriefing en true.",
        "materiales": [
            ("Bloques de cristal", 80),
            ("Tierra / Césped", 81),
            ("Zanahorias o Patatas", 81),
            ("Camas", 4),
            ("Compostador", 1),
            ("Trampillas (Trapdoors)", 6),
            ("Alfombras (Carpets)", 4),
            ("Cubo de agua", 1),
            ("Vagonetas y rieles (para sacar aldeanos)", 24),
            ("Aldeanos iniciales (al menos 1 granjero)", 2),
        ],
        "pasos": [
            "1. Prepara un cultivo cuadrado de 9x9 con un bloque de agua en el centro y el compostador justo encima del agua (con un bloque sólido encima del compostador para que no lo pisen).",
            "2. Plántalo todo con zanahorias o patatas y rodéalo con un muro de cristal de 2 bloques de alto.",
            "3. En un lado del muro deja una salida de 1x2 bloques. Coloca 2 trampillas abiertas en los lados y 2 en la parte superior del hueco (los bebés pasan, los adultos no).",
            "4. Detrás de esa salida haz una caída de 3 bloques hacia una sala con 4 camas colocadas mirando hacia el hueco (los bebés intentan saltar hacia las camas y caen en una corriente de agua).",
            "5. Mete los 2 aldeanos al cultivo, dales al menos 3 stacks de zanahorias/patatas para acelerar el inicio.",
            "6. Recoge los bebés con corriente de agua hacia un punto de espera con vagonetas a >64 bloques.",
        ],
        "esquema": (
            "VISTA LATERAL:\n"
            "  [Cultivo 9x9 + 2 Aldeanos] -> [Trampilla] -> [Caída 3 blq] | [4 Camas]\n"
            "                                    |\n"
            "                              [Corriente de agua -> Salida]"
        ),
    },
    {
        "id": "raids_moderna",
        "nombre": "Granja de Raids / Tótems / Esmeraldas (Post-1.21)",
        "categoria": "Aldeanos y Esmeraldas",
        "min_ver": "1.21",
        "max_ver": None,
        "eficiencia": "~1,200+ esmeraldas/h + Tótems + Redstone",
        "dificultad": "Media-Alta (40 min)",
        "ubicacion": "Overworld | Océano profundo (Y=63 hasta Y=180)",
        "nota_version": "Diseñada para el sistema de Frasco Ominoso (1.21 hasta 26.4+).",
        "materiales": [
            ("Bloques sólidos / Piedra", 320),
            ("Hojas (Anti-spawn)", 256),
            ("Andamios (Scaffolding)", 128),
            ("Cristal", 64),
            ("Tolvas", 8),
            ("Cofres", 6),
            ("Cubos de agua", 6),
            ("Cubo de lava", 1),
            ("Carteles", 4),
            ("Cama + Aldeano (cebo de aldea)", 2),
            ("Bote", 1),
            ("Espada con Saqueo III (Looting III) y Filo V", 1),
        ],
        "pasos": [
            "1. Sobre un océano (mínimo a 150 bloques de cualquier costa), sube con andamios hasta Y=155.",
            "2. Construye una sala segura de matadero con caída de 24 bloques (o con trampilla para matar a mano con Saqueo III).",
            "3. A 35 bloques arriba o al costado (pero sin otras superficies válidas), coloca una plataforma de spawn de 9x9 rodeada de hojas con corrientes de agua hacia un tubo central de caída.",
            "4. En un cubículo seguro junto al matadero, encierra 1 aldeano con 1 cama.",
            "5. Toma un Frasco Ominoso (Ominous Bottle V obtenido en Outposts o cámaras) junto al aldeano para iniciar la Raid.",
            "6. Los saqueadores caerán directo a tu zona de ataque; los Ravagers se eliminan automáticamente en la parte alta con lava elevada.",
        ],
        "esquema": (
            "CAPAS EN OCÉANO:\n"
            "  Y=190: [Plataforma Spawn 9x9 + Agua] + [Lava para Ravagers]\n"
            "                  |\n"
            "  Y=160: [Zona de golpeo Looting III] <-> [Aldeano + Cama]"
        ),
    },
    {
        "id": "raids_stacking",
        "nombre": "Granja de Raids Stacking (Estilo IanXO4)",
        "categoria": "Aldeanos y Esmeraldas",
        "min_ver": "1.16",
        "max_ver": "1.20.6",
        "eficiencia": "~3,500+ esmeraldas/h + Cientos de Tótems",
        "dificultad": "Media (35 min)",
        "ubicacion": "Overworld | Océano profundo junto a Pillager Outpost",
        "nota_version": "SOLO compatible hasta 1.20.6 (en 1.21+ se parcheó el stacking).",
        "materiales": [
            ("Bloques sólidos", 256),
            ("Hojas", 192),
            ("Andamios", 128),
            ("Tolvas", 6),
            ("Cofres", 4),
            ("Compuerta / Trampillas", 12),
            ("Vagonetas", 24),
            ("Cama y Aldeano", 2),
            ("Cubos de agua", 4),
        ],
        "pasos": [
            "1. Ubica un Pillager Outpost rodeado de océano.",
            "2. Construye el tubo de caída alineado con la zona de spawn de capitanes y sube la plataforma de aldea a Y=160.",
            "3. Coloca el aldeano y las estaciones de trabajo que mueven el centro de la aldea en cada oleada.",
            "4. Golpea en ritmo constante para mantener la raid encadenada sin pausas.",
        ],
        "esquema": (
            "ESTRUCTURA VERTICAL:\n"
            "  [Spawn Raids] -> [Caída] -> [Jugador + Aldeano] -> [Tolvas]"
        ),
    },
    {
        "id": "enderman_xp",
        "nombre": "Granja de Enderman (XP Máxima + Perlas)",
        "categoria": "XP / Combate",
        "min_ver": "1.13",
        "max_ver": None,
        "eficiencia": "Nivel 0 a 30 en ~45 segundos (Máximo XP)",
        "dificultad": "Fácil-Media (25 min)",
        "ubicacion": "El End | Y=1 a 128+ bloques lejos de la isla principal",
        "nota_version": "La granja de XP más rápida del juego desde 1.13 hasta 26.4+.",
        "materiales": [
            ("Hojas (cualquier tipo, para el puente)", 192),
            ("Bloques sólidos (para plataforma)", 320),
            ("Vagoneta", 1),
            ("Riel", 1),
            ("Barrotes de hierro o alfombras dobles", 16),
            ("Tolvas", 9),
            ("Cofres", 4),
            ("Etiqueta (Name Tag)", 1),
            ("Perlas de Ender (para invocar Endermite)", 24),
        ],
        "pasos": [
            "1. Desde el borde de la isla del End, haz un puente de HOJAS de al menos 128 bloques hacia el vacío.",
            "2. Baja hasta Y=1 (con cascada de agua temporal, luego quita el agua) y haz una plataforma segura para el jugador de 5x5 con techo de 2 bloques de alto.",
            "3. A un lado haz un agujero de 3x3 que caiga hasta el vacío, y pon el suelo del pozo de muerte exactamente 43 bloques por debajo de la plataforma de spawn (los Endermen quedan a 1 golpe de vida).",
            "4. Sube 43 bloques (aprox. Y=45) y construye una plataforma de spawn de bloques sólidos de 25x25 alrededor del agujero 3x3.",
            "5. En el centro exacto sobre el agujero 3x3 (a 3 bloques de altura sobre el pozo), coloca un bloque con un riel, lanza perlas hasta que nazca un Endermite, ponle Name Tag y súbelo a la vagoneta.",
            "6. Quita el bloque debajo del riel si hace falta y rodea con trampillas abiertas en el borde del agujero para que los Endermen crean que pueden caminar y caigan directo.",
            "7. Pon tolvas en el fondo (a 1 golpe) con alfombras encima para recoger perlas o quemar el exceso tirándolo al vacío.",
        ],
        "esquema": (
            "CORTE VERTICAL (EN Y=1 SOBRE EL VACÍO):\n"
            "  Y=48:         [Endermite en vagoneta]\n"
            "  Y=45: [Plataforma Spawn 25x25] [Hueco 3x3 con trampillas]\n"
            "                                     | (Caída de 43 bloques)\n"
            "  Y=2 :   [Jugador 2 blq alto]   [Endermen a 1HP + Tolvas]"
        ),
    },
    {
        "id": "oro_xp_nether",
        "nombre": "Granja de Oro y XP AFK (Techo del Nether)",
        "categoria": "XP / Combate",
        "min_ver": "1.16",
        "max_ver": None,
        "eficiencia": "~250 bloques de oro/h + XP automático al nivel 100+",
        "dificultad": "Media-Alta (50 min)",
        "ubicacion": "Nether | Encima de Bedrock (Y=128+) en bioma Nether Wastes",
        "nota_version": "Excelente en 1.16–26.4+. Los Piglins enfadados dan XP aunque mueran sin tu golpe si son golpeados o bajo ciertas condiciones; o usa matadero AFK.",
        "materiales": [
            ("Bloques de Magma", 512),
            ("Cristal", 256),
            ("Bloques sólidos (no inflamables)", 192),
            ("Huevos de Tortuga (Turtle Eggs)", 4),
            ("Trampillas", 16),
            ("Tolvas", 16),
            ("Cofres", 8),
            ("Vagonetas con tolva / Sistema de filtro", 4),
            ("Escaleras + Perlas de Ender (para cruzar bedrock)", 8),
        ],
        "pasos": [
            "1. Sube al techo del Nether (Y=128) usando escaleras contra bedrock Y=127 + Perla de Ender (lleva obsidiana para hacer un portal de regreso o rompe la bedrock con TNT/pistón).",
            "2. Asegúrate de estar en el bioma 'Nether Wastes' (F3).",
            "3. Sube hasta Y=240 con bloques sólidos (así no habrá spawns debajo de la bedrock).",
            "4. Construye 2 o 3 anillos concéntricos de Bloques de Magma (radio 12 a 18 bloques) dejando un pozo central de 5x5.",
            "5. En el centro exacto del pozo (protegido por trampillas abiertas alrededor), pon 2-4 Huevos de Tortuga sobre un bloque sólido rodeado de aire/trampillas.",
            "6. Los Zombified Piglins aparecerán sobre el magma, irán hacia los huevos y caerán por el pozo de 24+ bloques hasta tu zona AFK.",
            "7. Para XP AFK: deja un espacio para golpear con espada de Saqueo III, o haz una cámara de 24 vagonetas (Entity Cramming) con un Piglin testigo arriba para que siempre estén agresivos y suelten XP.",
        ],
        "esquema": (
            "VISTA SUPERIOR (Y=240 EN NETHER WASTES):\n"
            "      [Anillo de Magma] -> [Trampillas] -> [Huevos Tortuga]\n"
            "                               |\n"
            "                   [Pozo central de caída 24 blq]\n"
            "                               |\n"
            "                   [Zona AFK / Entity Cramming]"
        ),
    },
    {
        "id": "polvora_creepers",
        "nombre": "Granja de Pólvora / Creepers (Gatos + Agua)",
        "categoria": "Mobs y Drops",
        "min_ver": "1.18",
        "max_ver": None,
        "eficiencia": "~1,500 - 2,400 pólvora/hora",
        "dificultad": "Media (40 min)",
        "ubicacion": "Overworld | Sobre océano profundo (techo en Y=150+)",
        "nota_version": "Regla 1.18+ (nivel de luz 0 obligatorio). Funciona perfecto hasta 26.4+.",
        "materiales": [
            ("Bloques sólidos opacos", 512),
            ("Trampillas (Trapdoors) para el techo", 384),
            ("Botones o Alfombras (para bloquear arañas)", 128),
            ("Gatos domesticados", 6),
            ("Vagonetas (opcional para centrar gatos)", 6),
            ("Hogueras (Campfires) o bloques de magma", 9),
            ("Tolvas", 9),
            ("Cofres", 4),
            ("Andamios (para subir al punto AFK)", 128),
        ],
        "pasos": [
            "1. Sobre un océano profundo, sube al menos 80 bloques sobre el agua para evitar cuevas submarinas.",
            "2. Construye plataformas circulares o cuadradas (ej. 13x13) con 2 bloques de altura interior.",
            "3. CUBRE TODO EL TECHO de cada piso con trampillas abiertas hacia abajo (reduce la altura a 1.8 bloques: solo caben Creepers y Arañas).",
            "4. Coloca alfombras o botones dejando máximo espacios libres de 1x1 (o separaciones de 2 bloques) en el suelo para impedir que aparezcan Arañas.",
            "5. Pon 1 gato sentado en el centro de cada piso; los Creepers huirán de él y caerán por las zanjas laterales llenas de trampillas abiertas hacia un tubo de caída.",
            "6. En el fondo, coloca tolvas cubiertas con hogueras (Campfires) para matarlos automáticamente y recoger la pólvora.",
            "7. Coloca tu punto AFK exactamente 115 bloques por encima del suelo de las hogueras.",
        ],
        "esquema": (
            "CADA PISO (2 BLOQUES DE ALTO):\n"
            "  Techo: [Trampilla][Trampilla][Trampilla]  (Altura real < 2.0)\n"
            "  Suelo: [Hueco caída] <--- [Creeper huye] <--- [Gato central]\n"
            "  Nota: Alfombras en patrón 3x3 para evitar arañas."
        ),
    },
    {
        "id": "mobs_hidraulica",
        "nombre": "Granja General de Mobs (Torre Hidráulica con Reloj)",
        "categoria": "Mobs y Drops",
        "min_ver": "1.18",
        "max_ver": None,
        "eficiencia": "~3,500+ ítems/hora (Huesos, Flechas, Pólvora, Hilo)",
        "dificultad": "Media (35 min)",
        "ubicacion": "Overworld | Océano profundo (punto AFK a +120 bloques del suelo)",
        "nota_version": "Muy estable en todas las versiones modernas hasta 26.4+.",
        "materiales": [
            ("Bloques sólidos", 640),
            ("Dispensadores (Dispensers)", 6),
            ("Cubos de agua", 6),
            ("Observadores (Observers)", 12),
            ("Tolva + Comparador + Repetidor (para reloj)", 12),
            ("Andamios (para pilar de observadores)", 24),
            ("Tolvas de recogida", 16),
            ("Cofres", 8),
            ("Hogueras o zona de golpeo", 16),
        ],
        "pasos": [
            "1. Haz una plataforma base sobre el océano con un agujero central de 2x2 y 24+ bloques de caída hasta las tolvas con hogueras.",
            "2. Construye 6 pisos en forma de diamante (7 bloques desde el dispensador central hacia cada lado).",
            "3. En el centro de cada piso pon un dispensador mirando hacia arriba con 1 cubo de agua dentro.",
            "4. Conecta todos los dispensadores verticalmente usando observadores alternados mirando hacia abajo.",
            "5. Arriba del todo pon un reloj de tolvas (Etho Hopper Clock) con 12-16 ítems para activar y recoger el agua cada ~7 segundos (tiempo de spawn + barrido).",
            "6. Coloca un techo sólido enorme que sobresalga al menos 12 bloques del borde para garantizar nivel de luz 0 en todos los pisos.",
            "7. Sube a hacer AFK a 110-120 bloques por encima del matadero.",
        ],
        "esquema": (
            "TORRE DIAMANTE DE 6 PISOS:\n"
            "        [Techo gigante anti-luz (+12 blq borde)]\n"
            "   [Reloj] -> [Observadores] -> [Dispensadores c/ Agua]\n"
            "                    |\n"
            "         [6 Pisos en forma de diamante]\n"
            "                    |\n"
            "           [Caída 24 blq -> Hogueras/Tolvas]"
        ),
    },
    {
        "id": "cana_bambu",
        "nombre": "Granja de Caña de Azúcar / Bambú (Observadores)",
        "categoria": "Cultivos",
        "min_ver": "1.14",
        "max_ver": None,
        "eficiencia": "~800 - 1,200 cañas/h (o +3,000 bambú/h) por módulo",
        "dificultad": "Fácil (15 min)",
        "ubicacion": "Overworld | Cerca de tu base (chunks cargados)",
        "nota_version": "Cero pérdida usando vagoneta con tolva bajo la arena/tierra.",
        "materiales": [
            ("Arena o Tierra", 16),
            ("Caña de azúcar o Bambú", 16),
            ("Pistones normales", 16),
            ("Observadores", 16),
            ("Polvo de Redstone", 16),
            ("Cristal", 48),
            ("Rieles propulsores + Rieles normales", 20),
            ("Vagoneta con tolva", 1),
            ("Tolvas y Cofres", 4),
            ("Cubo de agua", 2),
        ],
        "pasos": [
            "1. Haz un canal de agua de 16 bloques de largo (o 2 de 8 bloques) y pon una fila de arena/tierra al lado.",
            "2. Debajo de la fila de arena/tierra, haz un túnel de rieles con rieles propulsores en los extremos y pon 1 vagoneta con tolva circulando (conectada a tolva + cofre en un extremo).",
            "3. Planta la caña o bambú sobre la arena/tierra.",
            "4. Detrás de la caña (a la altura del 2do bloque) coloca una fila de pistones mirando hacia las plantas.",
            "5. Encima de cada pistón (3er bloque) coloca un observador mirando hacia las plantas.",
            "6. Pon una fila de bloques sólidos detrás de los pistones y coloca polvo de Redstone encima de esos bloques (justo detrás de los observadores).",
            "7. Cierra el frente con cristal para que ningún ítem salga volando.",
        ],
        "esquema": (
            "CORTE LATERAL DE LA FILA:\n"
            "  [Cristal]  [Aire]  [Observador <--] [Redstone]\n"
            "  [Cristal]  [Caña]  [Pistón -->    ] [Bloque  ]\n"
            "  [Agua   ]  [Arena/Tierra]\n"
            "             [Vagoneta con Tolva -> Cofre]"
        ),
    },
    {
        "id": "slimes_pantano",
        "nombre": "Granja de Slimes en Pantano (Sin cavar chunks)",
        "categoria": "Mobs y Drops",
        "min_ver": "1.19",
        "max_ver": None,
        "eficiencia": "~500 - 800 bolas de slime/hora",
        "dificultad": "Fácil (20 min)",
        "ubicacion": "Overworld | Bioma Swamp (Pantano) entre Y=51 y Y=69",
        "nota_version": "Desde 1.19 los Slimes aparecen con nivel de luz <= 7 usando hongos marrones.",
        "materiales": [
            ("Bloques sólidos", 256),
            ("Hongos marrones (Brown Mushrooms)", 32),
            ("Bloques de Magma", 32),
            ("Gólems de hierro (para atraer slimes)", 2),
            ("Vallas / Muros (para encerrar gólems)", 16),
            ("Tolvas y Cofres", 8),
            ("Vagoneta con tolva + Rieles", 20),
            ("Andamios (AFK arriba)", 128),
        ],
        "pasos": [
            "1. Busca un bioma Swamp (Pantano) plano e ilumina o inunda los alrededores para reducir spawns de otros mobs.",
            "2. Construye una plataforma de 17x17 a la altura Y=60 (entre Y=51 y Y=69).",
            "3. Cubre toda la plataforma con un techo opaco grande para que quede completamente oscura (nivel de luz 0), PERO coloca Hongos Marrones repartidos cada 3 bloques en el suelo (dan luz 1: permiten Slimes y bloquean otros mobs en 1.19+, o si quieres aún más simplicidad, mantén luz <= 7 sin luz > 0 para otros).",
            "4. En realidad, los Hongos Marrones emiten luz 1 (impide spawn de zombies/esqueletos que requieren luz 0 desde 1.18, pero SÍ permite Slimes de pantano que aceptan luz <= 7).",
            "5. En dos lados de la plataforma, cava zanjas de 2 bloques de ancho llenas de Bloques de Magma con un Gólem de Hierro protegido detrás (los Slimes saltan hacia el gólem y mueren en el magma).",
            "6. Coloca una vagoneta con tolva corriendo debajo de los bloques de magma para recoger las bolas de slime.",
            "7. Ponte AFK 90 bloques arriba de la plataforma (si te alejas >128 no spawnean).",
        ],
        "esquema": (
            "PLATAFORMA EN Y=60 (BIOMA SWAMP):\n"
            "  [Gólem protegido] | [Magma x2] <-- [Plataforma 17x17 c/ Hongos Marrones]\n"
            "                      [Riel + Vagoneta Tolva -> Cofre]"
        ),
    },
]


class PanelGranjas:
    def __init__(self, parent, obtener_version_cb):
        self.parent = parent
        self.obtener_version_cb = obtener_version_cb
        self.granjas_filtradas = []
        self.granja_actual = None
        self.checks_materiales = {}  # {(id_granja, idx): BooleanVar}

        self._construir_ui()
        self.actualizar_por_version()

    def _construir_ui(self):
        # Barra superior de filtros
        top = ttk.Frame(self.parent)
        top.pack(fill=tk.X, pady=(0, 6))

        self.lbl_version = ttk.Label(top, text="Versión: --", font=("Segoe UI", 9, "bold"), foreground="#1a4d2e")
        self.lbl_version.pack(side=tk.LEFT)

        self.var_solo_compatibles = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            top,
            text="Solo compatibles",
            variable=self.var_solo_compatibles,
            command=self.aplicar_filtros
        ).pack(side=tk.RIGHT)

        # Filtro categoría + selector de granja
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

        # Sub-pestañas para mantener el tamaño compacto del launcher
        self.sub_nb = ttk.Notebook(self.parent)
        self.sub_nb.pack(fill=tk.BOTH, expand=True)

        self.tab_resumen = ttk.Frame(self.sub_nb, padding=8)
        self.tab_materiales = ttk.Frame(self.sub_nb, padding=8)
        self.tab_montaje = ttk.Frame(self.sub_nb, padding=8)

        self.sub_nb.add(self.tab_resumen, text=" Resumen ")
        self.sub_nb.add(self.tab_materiales, text=" Materiales ")
        self.sub_nb.add(self.tab_montaje, text=" Cómo montarla ")

        # --- SUB-TAB 1: RESUMEN ---
        self.lbl_titulo = ttk.Label(self.tab_resumen, text="", font=("Segoe UI", 10, "bold"), wraplength=410)
        self.lbl_titulo.pack(anchor=tk.W, pady=(0, 6))

        self.txt_resumen = tk.Text(
            self.tab_resumen, wrap=tk.WORD, height=13, font=("Segoe UI", 9),
            relief=tk.FLAT, bg="#f7f7f7", padx=8, pady=8
        )
        self.txt_resumen.pack(fill=tk.BOTH, expand=True)
        self.txt_resumen.config(state=tk.DISABLED)

        # --- SUB-TAB 2: MATERIALES (CHECKLIST CON SCROLL) ---
        barra_mat = ttk.Frame(self.tab_materiales)
        barra_mat.pack(fill=tk.X, pady=(0, 5))

        self.lbl_progreso_mat = ttk.Label(barra_mat, text="0/0 listos", font=("Segoe UI", 9, "bold"))
        self.lbl_progreso_mat.pack(side=tk.LEFT)

        ttk.Button(barra_mat, text="Reiniciar", width=9, command=self.reiniciar_checks).pack(side=tk.RIGHT, padx=(4, 0))
        ttk.Button(barra_mat, text="Copiar lista", width=11, command=self.copiar_materiales).pack(side=tk.RIGHT)

        cont_scroll = ttk.Frame(self.tab_materiales)
        cont_scroll.pack(fill=tk.BOTH, expand=True)

        self.canvas_mat = tk.Canvas(cont_scroll, highlightthickness=0)
        scroll_mat = ttk.Scrollbar(cont_scroll, orient=tk.VERTICAL, command=self.canvas_mat.yview)
        self.frame_checks = ttk.Frame(self.canvas_mat)

        self.frame_checks.bind(
            "<Configure>",
            lambda e: self.canvas_mat.configure(scrollregion=self.canvas_mat.bbox("all"))
        )
        self.canvas_mat.create_window((0, 0), window=self.frame_checks, anchor="nw")
        self.canvas_mat.configure(yscrollcommand=scroll_mat.set)

        self.canvas_mat.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_mat.pack(side=tk.RIGHT, fill=tk.Y)

        # --- SUB-TAB 3: CÓMO MONTARLA ---
        cont_mont = ttk.Frame(self.tab_montaje)
        cont_mont.pack(fill=tk.BOTH, expand=True)

        scroll_mont = ttk.Scrollbar(cont_mont, orient=tk.VERTICAL)
        self.txt_montaje = tk.Text(
            cont_mont, wrap=tk.WORD, font=("Segoe UI", 9),
            yscrollcommand=scroll_mont.set, padx=6, pady=6
        )
        scroll_mont.config(command=self.txt_montaje.yview)
        self.txt_montaje.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_mont.pack(side=tk.RIGHT, fill=tk.Y)

        self.txt_montaje.tag_configure("titulo", font=("Segoe UI", 9, "bold"), foreground="#1a4d2e")
        self.txt_montaje.tag_configure("esquema", font=("Consolas", 8), background="#efefef")
        self.txt_montaje.config(state=tk.DISABLED)

    def actualizar_por_version(self):
        ver = self.obtener_version_cb() or "26.3"
        self.lbl_version.config(text=f"Versión actual: {ver}")
        self.aplicar_filtros()

    def aplicar_filtros(self):
        ver = self.obtener_version_cb() or "26.3"
        cat = self.combo_cat.get()
        solo_comp = self.var_solo_compatibles.get()

        lista = []
        for g in GRANJAS_EFICIENTES:
            if cat != "Todas" and g["categoria"] != cat:
                continue
            compatible = es_compatible(ver, g["min_ver"], g["max_ver"])
            if solo_comp and not compatible:
                continue
            lista.append((g, compatible))

        self.granjas_filtradas = lista
        if not lista:
            self.combo_granja.config(values=["(Sin granjas en este filtro)"])
            self.combo_granja.current(0)
            self.granja_actual = None
            self._limpiar_detalles()
            return

        etiquetas = [
            f"{'✔' if comp else '✖'} {g['nombre']}"
            for g, comp in lista
        ]
        self.combo_granja.config(values=etiquetas)
        self.combo_granja.current(0)
        self.al_seleccionar_granja()

    def al_seleccionar_granja(self, event=None):
        idx = self.combo_granja.current()
        if idx < 0 or idx >= len(self.granjas_filtradas):
            return
        self.granja_actual, compatible = self.granjas_filtradas[idx]
        self._mostrar_detalles(self.granja_actual, compatible)

    def _limpiar_detalles(self):
        self.lbl_titulo.config(text="Sin resultados")
        self.txt_resumen.config(state=tk.NORMAL)
        self.txt_resumen.delete("1.0", tk.END)
        self.txt_resumen.config(state=tk.DISABLED)
        for w in self.frame_checks.winfo_children():
            w.destroy()
        self.txt_montaje.config(state=tk.NORMAL)
        self.txt_montaje.delete("1.0", tk.END)
        self.txt_montaje.config(state=tk.DISABLED)

    def _mostrar_detalles(self, g: dict, compatible: bool):
        ver = self.obtener_version_cb() or "26.3"
        rango = f"{g['min_ver']} → {g['max_ver'] if g['max_ver'] else 'Actual (26.4+)'}"
        estado_ver = f"✔ Compatible con tu versión ({ver})" if compatible else f"✖ NO recomendada para {ver} (solo {rango})"

        self.lbl_titulo.config(text=g["nombre"])

        # 1. Resumen
        self.txt_resumen.config(state=tk.NORMAL)
        self.txt_resumen.delete("1.0", tk.END)
        resumen = (
            f"Estado: {estado_ver}\n"
            f"Versiones válidas: {rango}\n\n"
            f"⚡ Eficiencia: {g['eficiencia']}\n"
            f"🛠 Dificultad: {g['dificultad']}\n"
            f"📍 Dónde construir: {g['ubicacion']}\n\n"
            f"📌 Nota técnica:\n{g['nota_version']}"
        )
        self.txt_resumen.insert("1.0", resumen)
        self.txt_resumen.config(state=tk.DISABLED)

        # 2. Materiales
        for w in self.frame_checks.winfo_children():
            w.destroy()

        gid = g["id"]
        for i, (item, cant) in enumerate(g["materiales"]):
            clave = (gid, i)
            if clave not in self.checks_materiales:
                self.checks_materiales[clave] = tk.BooleanVar(value=False)
            var = self.checks_materiales[clave]
            texto = f"{formatear_cantidad(cant)} — {item}"
            ttk.Checkbutton(
                self.frame_checks,
                text=texto,
                variable=var,
                command=self._actualizar_contador_materiales
            ).pack(anchor=tk.W, pady=1)

        self._actualizar_contador_materiales()
        self.canvas_mat.yview_moveto(0)

        # 3. Cómo montarla
        self.txt_montaje.config(state=tk.NORMAL)
        self.txt_montaje.delete("1.0", tk.END)
        self.txt_montaje.insert(tk.END, "PASOS DE CONSTRUCCIÓN:\n", "titulo")
        for paso in g["pasos"]:
            self.txt_montaje.insert(tk.END, f"{paso}\n\n")
        self.txt_montaje.insert(tk.END, "ESQUEMA / MEDIDAS CLAVE:\n", "titulo")
        self.txt_montaje.insert(tk.END, g["esquema"], "esquema")
        self.txt_montaje.config(state=tk.DISABLED)
        self.txt_montaje.yview_moveto(0)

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
        texto = "\n".join(lineas)
        self.parent.clipboard_clear()
        self.parent.clipboard_append(texto)
        messagebox.showinfo("Copiado", "Lista de materiales copiada al portapapeles.")
