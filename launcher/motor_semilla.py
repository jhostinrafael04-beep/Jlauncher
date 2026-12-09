import math

MASK_64 = 0xFFFFFFFFFFFFFFFF
MASK_32 = 0xFFFFFFFF

# Algunos biomas agregan estructuras/vegetación antes de los minerales, desplazando el índice
DESPLAZAMIENTO_BIOMA = {
    "minecraft:dripstone_caves": 1,
    "minecraft:lush_caves": 2,
    "minecraft:deep_dark": 1,
    "minecraft:mangrove_swamp": 1,
}

# Configuración de generación por mineral (step_index base, salt base, intentos, y_min, y_max, triangular)
CONFIG_MINERALES = {
    "Diamante": {"step": 6, "salt": 60009, "intentos": 4, "y_min": -64, "y_max": 16, "triangular": True},
    "Hierro": {"step": 6, "salt": 60004, "intentos": 10, "y_min": -24, "y_max": 56, "triangular": True},
    "Oro": {"step": 6, "salt": 60006, "intentos": 4, "y_min": -64, "y_max": 32, "triangular": True},
    "Escombros (Netherite)": {"step": 7, "salt": 70014, "intentos": 1, "y_min": 8, "y_max": 24, "triangular": True},
}


class Xoroshiro128PlusPlus:
    def __init__(self, s0: int, s1: int):
        self.s0 = s0 & MASK_64
        self.s1 = s1 & MASK_64
        if (self.s0 | self.s1) == 0:
            self.s0 = 0x9E3779B97F4A7C15
            self.s1 = 0x6A09E667F3BCC909

    @staticmethod
    def rotl(x: int, k: int) -> int:
        return (((x << k) & MASK_64) | (x >> (64 - k))) & MASK_64

    def next_long(self) -> int:
        s0 = self.s0
        s1 = self.s1
        result = (self.rotl((s0 + s1) & MASK_64, 17) + s0) & MASK_64
        s1 ^= s0
        self.s0 = (self.rotl(s0, 49) ^ s1 ^ ((s1 << 21) & MASK_64)) & MASK_64
        self.s1 = self.rotl(s1, 28)
        return result

    def next_int(self, bound: int) -> int:
        if bound <= 0:
            return 0
        r = self.next_long() & MASK_32
        m = r * bound
        l = m & MASK_32
        if l < bound:
            t = (-bound) % bound
            while l < t:
                r = self.next_long() & MASK_32
                m = r * bound
                l = m & MASK_32
        return m >> 32


def mix_stafford13(z: int) -> int:
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK_64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK_64
    return (z ^ (z >> 31)) & MASK_64


class BuscadorSemilla:
    def __init__(self):
        self.cache_chunks = {}
        self.seed_actual = None

    def limpiar_cache_si_cambia_seed(self, seed: int):
        if self.seed_actual != seed:
            self.seed_actual = seed
            self.cache_chunks.clear()

    @staticmethod
    def _obtener_decoration_seed(world_seed: int, block_x: int, block_z: int) -> int:
        lo = (world_seed ^ 0x6A09E667F3BCC909) & MASK_64
        hi = (lo - 0x61C88646808583EB) & MASK_64
        rng = Xoroshiro128PlusPlus(mix_stafford13(lo), mix_stafford13(hi))
        a = (rng.next_long() | 1) & MASK_64
        b = (rng.next_long() | 1) & MASK_64
        return ((block_x * a + block_z * b) ^ world_seed) & MASK_64

    def _crear_rng_feature(self, world_seed: int, chunk_x: int, chunk_z: int, step_index: int, salt: int) -> Xoroshiro128PlusPlus:
        pop_seed = self._obtener_decoration_seed(world_seed, chunk_x * 16, chunk_z * 16)
        feature_seed = (pop_seed + salt + (10000 * step_index)) & MASK_64
        lo = mix_stafford13(feature_seed)
        hi = mix_stafford13((feature_seed - 0x61C88646808583EB) & MASK_64)
        return Xoroshiro128PlusPlus(lo, hi)

    def calcular_chunk(self, world_seed: int, chunk_x: int, chunk_z: int, bioma: str, mineral: str):
        self.limpiar_cache_si_cambia_seed(world_seed)
        clave = (world_seed, chunk_x, chunk_z, bioma, mineral)
        if clave in self.cache_chunks:
            return self.cache_chunks[clave]

        cfg = CONFIG_MINERALES.get(mineral, CONFIG_MINERALES["Diamante"])
        offset = DESPLAZAMIENTO_BIOMA.get(bioma, 0)
        salt_ajustada = cfg["salt"] + offset

        rng = self._crear_rng_feature(world_seed, chunk_x, chunk_z, cfg["step"], salt_ajustada)
        vetas = []

        for _ in range(cfg["intentos"]):
            vx = (chunk_x * 16) + rng.next_int(16)
            vz = (chunk_z * 16) + rng.next_int(16)
            if cfg["triangular"]:
                mitad = (cfg["y_max"] - cfg["y_min"]) // 2
                vy = cfg["y_min"] + rng.next_int(mitad + 1) + rng.next_int(mitad + 1)
            else:
                vy = cfg["y_min"] + rng.next_int(cfg["y_max"] - cfg["y_min"] + 1)
            vetas.append((vx, vy, vz))

        self.cache_chunks[clave] = vetas
        return vetas

    @staticmethod
    def _direccion_relativa(px: float, pz: float, vx: int, vz: int) -> str:
        dx = vx - px
        dz = vz - pz
        dir_z = "Sur (+Z)" if dz > 2 else ("Norte (-Z)" if dz < -2 else "")
        dir_x = "Este (+X)" if dx > 2 else ("Oeste (-X)" if dx < -2 else "")
        partes = [p for p in (dir_z, dir_x) if p]
        return "-".join(partes) if partes else "Debajo/Encima"

    def buscar_cercanos(self, world_seed: int, px: float, py: float, pz: float, bioma: str = "minecraft:plains",
                        mineral: str = "Diamante", radio_chunks: int = 2, solo_mi_capa: bool = False):
        cx_actual = math.floor(px / 16)
        cz_actual = math.floor(pz / 16)
        resultados = []

        for dx in range(-radio_chunks, radio_chunks + 1):
            for dz in range(-radio_chunks, radio_chunks + 1):
                vetas = self.calcular_chunk(world_seed, cx_actual + dx, cz_actual + dz, bioma, mineral)
                for vx, vy, vz in vetas:
                    if solo_mi_capa and abs(vy - py) > 6:
                        continue
                    dist = math.dist((px, py, pz), (vx, vy, vz))
                    direccion = self._direccion_relativa(px, pz, vx, vz)
                    resultados.append({
                        "x": vx,
                        "y": vy,
                        "z": vz,
                        "distancia": round(dist, 1),
                        "direccion": direccion,
                    })

        resultados.sort(key=lambda item: item["distancia"])
        return resultados[:5]
