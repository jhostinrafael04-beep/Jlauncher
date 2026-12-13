#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "generator.h"
#include "util.h"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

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

static int obtener_hilos(void) {
    const char *env = getenv("OMP_NUM_THREADS");
    int n = 0;
    if (env && *env) n = atoi(env);
    if (n <= 0) {
        SYSTEM_INFO si;
        GetSystemInfo(&si);
        n = (int)si.dwNumberOfProcessors;
    }
    if (n < 1) n = 1;
    if (n > 64) n = 64;
    return n;
}

typedef struct {
    uint64_t low;
    const StructReq *reqs;
    int n_struct;
    uint64_t next_hi;
    CRITICAL_SECTION cs;
    uint64_t *found48;
    int *n_found48;
} Task48;

static DWORD WINAPI worker48(LPVOID arg) {
    Task48 *t = (Task48 *)arg;
    const uint64_t limit = (1ULL << 28);
    const uint64_t chunk = 131072ULL;

    for (;;) {
        uint64_t start, end;
        EnterCriticalSection(&t->cs);
        if (*(t->n_found48) >= 64 || t->next_hi >= limit) {
            LeaveCriticalSection(&t->cs);
            break;
        }
        start = t->next_hi;
        end = start + chunk;
        if (end > limit) end = limit;
        t->next_hi = end;
        LeaveCriticalSection(&t->cs);

        for (uint64_t hi = start; hi < end; hi++) {
            uint64_t cand = (hi << 20) | t->low;
            if (check_full48(cand, t->reqs, t->n_struct)) {
                EnterCriticalSection(&t->cs);
                if (*(t->n_found48) < 64) {
                    t->found48[(*(t->n_found48))++] = cand;
                }
                LeaveCriticalSection(&t->cs);
            }
        }
    }
    return 0;
}

typedef struct {
    uint64_t s48;
    const BiomeReq *breqs;
    int n_biome;
    uint64_t next_hi16;
    CRITICAL_SECTION cs;
    int *total64;
} Task64;

static DWORD WINAPI worker64(LPVOID arg) {
    Task64 *t = (Task64 *)arg;
    Generator *g = (Generator *)malloc(sizeof(Generator));
    if (!g) return 1;
    setupGenerator(g, MC_NEWEST, 0);

    const uint64_t limit = 65536ULL;
    const uint64_t chunk = 256ULL;

    for (;;) {
        uint64_t start, end;
        EnterCriticalSection(&t->cs);
        if (*(t->total64) >= 32 || t->next_hi16 >= limit) {
            LeaveCriticalSection(&t->cs);
            break;
        }
        start = t->next_hi16;
        end = start + chunk;
        if (end > limit) end = limit;
        t->next_hi16 = end;
        LeaveCriticalSection(&t->cs);

        for (uint64_t hi16 = start; hi16 < end; hi16++) {
            uint64_t full = (hi16 << 48) | t->s48;
            applySeed(g, DIM_OVERWORLD, full);
            int ok = 1;
            for (int b = 0; b < t->n_biome; b++) {
                int bid = getBiomeAt(g, 1, t->breqs[b].bx, 64, t->breqs[b].bz);
                const char *bname = biome2str(MC_NEWEST, bid);
                if (!bname || strcmp(bname, t->breqs[b].biome) != 0) {
                    ok = 0;
                    break;
                }
            }
            if (ok) {
                EnterCriticalSection(&t->cs);
                if (*(t->total64) < 32) {
                    printf("SEED64 %" PRId64 "\n", (int64_t)full);
                    (*(t->total64))++;
                }
                LeaveCriticalSection(&t->cs);
            }
        }
    }
    free(g);
    return 0;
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

    int n_threads = obtener_hilos();
    HANDLE handles[64];

    uint64_t found48[64];
    int n_found48 = 0;

    Task48 t48;
    t48.reqs = reqs;
    t48.n_struct = n_struct;
    t48.found48 = found48;
    t48.n_found48 = &n_found48;
    InitializeCriticalSection(&t48.cs);

    for (int idx = 0; idx < n_lows && n_found48 < 64; idx++) {
        t48.low = lows[idx];
        t48.next_hi = 0;
        for (int i = 0; i < n_threads; i++) {
            handles[i] = CreateThread(NULL, 0, worker48, &t48, 0, NULL);
        }
        for (int i = 0; i < n_threads; i++) {
            if (handles[i]) {
                WaitForSingleObject(handles[i], INFINITE);
                CloseHandle(handles[i]);
            }
        }
    }
    DeleteCriticalSection(&t48.cs);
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
    Task64 t64;
    t64.breqs = breqs;
    t64.n_biome = n_biome;
    t64.total64 = &total64;
    InitializeCriticalSection(&t64.cs);

    for (int k = 0; k < n_found48 && total64 < 32; k++) {
        t64.s48 = found48[k];
        t64.next_hi16 = 0;
        for (int i = 0; i < n_threads; i++) {
            handles[i] = CreateThread(NULL, 0, worker64, &t64, 0, NULL);
        }
        for (int i = 0; i < n_threads; i++) {
            if (handles[i]) {
                WaitForSingleObject(handles[i], INFINITE);
                CloseHandle(handles[i]);
            }
        }
    }
    DeleteCriticalSection(&t64.cs);

    if (total64 == 0) {
        for (int i = 0; i < n_found48; i++) {
            printf("SEED48_ONLY %" PRIu64 "\n", found48[i]);
        }
    }
    return 0;
}
