#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
#include "generator.h"
#include "util.h"

typedef struct {
    int spacing;
    int sep;
    int salt;
    int triangular;
    int cx;
    int cz;
    int regX;
    int regZ;
    int offX;
    int offZ;
    int bound;
} StructReq;

typedef struct {
    int bx;
    int bz;
    char biome[64];
} BiomeReq;

static inline int floor_div(int a, int b) {
    int q = a / b;
    int r = a % b;
    if (r != 0 && ((r < 0) != (b < 0))) q--;
    return q;
}

static inline uint64_t lcg_step(uint64_t *s) {
    *s = (*s * 0x5DEECE66DULL + 0xBULL) & 0xFFFFFFFFFFFFULL;
    return *s;
}

static inline int next_int(uint64_t *s, int bound) {
    int32_t r = (int32_t)(lcg_step(s) >> 17);
    int32_t m = r % bound;
    while (r - m + (bound - 1) < 0) {
        r = (int32_t)(lcg_step(s) >> 17);
        m = r % bound;
    }
    return m;
}

static inline uint64_t init_region_seed(uint64_t worldSeed, int regX, int regZ, int salt) {
    uint64_t l = worldSeed + (uint64_t)((int64_t)regX * 341873128712LL)
                           + (uint64_t)((int64_t)regZ * 132897987541LL)
                           + (uint64_t)(int64_t)salt;
    return (l ^ 0x5DEECE66DULL) & 0xFFFFFFFFFFFFULL;
}

static int check_low20(uint64_t low20, const StructReq *reqs, int n) {
    for (int i = 0; i < n; i++) {
        if (reqs[i].triangular) continue;
        int bound = reqs[i].bound;
        int mod = 1;
        if ((bound & 7) == 0) mod = 8;
        else if ((bound & 3) == 0) mod = 4;
        else if ((bound & 1) == 0) mod = 2;
        if (mod == 1) continue;

        uint64_t s = init_region_seed(low20, reqs[i].regX, reqs[i].regZ, reqs[i].salt);
        int x_low = (int)((lcg_step(&s) >> 17) & (uint64_t)(mod - 1));
        if (x_low != (reqs[i].offX & (mod - 1))) return 0;
        int z_low = (int)((lcg_step(&s) >> 17) & (uint64_t)(mod - 1));
        if (z_low != (reqs[i].offZ & (mod - 1))) return 0;
    }
    return 1;
}

static int check_full48(uint64_t seed48, const StructReq *reqs, int n) {
    for (int i = 0; i < n; i++) {
        uint64_t s = init_region_seed(seed48, reqs[i].regX, reqs[i].regZ, reqs[i].salt);
        int ox, oz;
        if (reqs[i].triangular) {
            ox = (next_int(&s, reqs[i].bound) + next_int(&s, reqs[i].bound)) / 2;
            oz = (next_int(&s, reqs[i].bound) + next_int(&s, reqs[i].bound)) / 2;
        } else {
            ox = next_int(&s, reqs[i].bound);
            oz = next_int(&s, reqs[i].bound);
        }
        if (ox != reqs[i].offX || oz != reqs[i].offZ) return 0;
    }
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    FILE *f = fopen(argv[1], "r");
    if (!f) return 1;

    int n_struct = 0, n_biome = 0;
    if (fscanf(f, "%d %d", &n_struct, &n_biome) != 2) { fclose(f); return 1; }
    if (n_struct <= 0 || n_struct > 64 || n_biome < 0 || n_biome > 32) { fclose(f); return 1; }

    StructReq reqs[64];
    for (int i = 0; i < n_struct; i++) {
        if (fscanf(f, "%d %d %d %d %d %d",
                   &reqs[i].spacing, &reqs[i].sep, &reqs[i].salt,
                   &reqs[i].triangular, &reqs[i].cx, &reqs[i].cz) != 6) {
            fclose(f);
            return 1;
        }
        reqs[i].bound = reqs[i].spacing - reqs[i].sep;
        reqs[i].regX = floor_div(reqs[i].cx, reqs[i].spacing);
        reqs[i].regZ = floor_div(reqs[i].cz, reqs[i].spacing);
        reqs[i].offX = reqs[i].cx - reqs[i].regX * reqs[i].spacing;
        reqs[i].offZ = reqs[i].cz - reqs[i].regZ * reqs[i].spacing;
        if (reqs[i].offX < 0 || reqs[i].offX >= reqs[i].bound ||
            reqs[i].offZ < 0 || reqs[i].offZ >= reqs[i].bound) {
            printf("INVALID_OFFSET %d %d %d\n", i, reqs[i].offX, reqs[i].offZ);
            fclose(f);
            return 0;
        }
    }

    BiomeReq breqs[32];
    for (int i = 0; i < n_biome; i++) {
        if (fscanf(f, "%d %d %63s", &breqs[i].bx, &breqs[i].bz, breqs[i].biome) != 3) {
            fclose(f);
            return 1;
        }
    }
    fclose(f);

    uint32_t *lows = (uint32_t *)malloc((1ULL << 20) * sizeof(uint32_t));
    if (!lows) return 1;
    int n_lows = 0;
    for (uint64_t l = 0; l < (1ULL << 20); l++) {
        if (check_low20(l, reqs, n_struct)) {
            lows[n_lows++] = (uint32_t)l;
        }
    }

    if (n_lows == 0) {
        printf("NO_CANDIDATES\n");
        free(lows);
        return 0;
    }
    if (n_lows > 256) {
        printf("TOO_MANY_LOW %d\n", n_lows);
        free(lows);
        return 0;
    }

    uint64_t found48[64];
    int n_found48 = 0;

    for (int idx = 0; idx < n_lows && n_found48 < 64; idx++) {
        uint64_t low = lows[idx];
        #pragma omp parallel for schedule(dynamic, 131072)
        for (uint64_t hi = 0; hi < (1ULL << 28); hi++) {
            uint64_t cand = (hi << 20) | low;
            if (check_full48(cand, reqs, n_struct)) {
                #pragma omp critical
                {
                    if (n_found48 < 64) found48[n_found48++] = cand;
                }
            }
        }
    }
    free(lows);

    if (n_found48 == 0) {
        printf("NONE_48\n");
        return 0;
    }

    if (n_biome == 0) {
        for (int i = 0; i < n_found48; i++) {
            printf("SEED48 %" PRIu64 "\n", found48[i]);
        }
        return 0;
    }

    int total64 = 0;
    for (int k = 0; k < n_found48 && total64 < 32; k++) {
        uint64_t s48 = found48[k];
        #pragma omp parallel
        {
            Generator g;
            setupGenerator(&g, MC_NEWEST, 0);
            #pragma omp for schedule(dynamic, 256)
            for (uint64_t hi16 = 0; hi16 < 65536ULL; hi16++) {
                uint64_t full = (hi16 << 48) | s48;
                applySeed(&g, DIM_OVERWORLD, full);
                int ok = 1;
                for (int b = 0; b < n_biome; b++) {
                    int bid = getBiomeAt(&g, 1, breqs[b].bx, 64, breqs[b].bz);
                    const char *bname = biome2str(MC_NEWEST, bid);
                    if (!bname || strcmp(bname, breqs[b].biome) != 0) {
                        ok = 0;
                        break;
                    }
                }
                if (ok) {
                    #pragma omp critical
                    {
                        if (total64 < 32) {
                            printf("SEED64 %" PRId64 "\n", (int64_t)full);
                            total64++;
                        }
                    }
                }
            }
        }
    }
    if (total64 == 0) {
        for (int i = 0; i < n_found48; i++) {
            printf("SEED48_ONLY %" PRIu64 "\n", found48[i]);
        }
    }
    return 0;
}
