import json
import os
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, messagebox

ESTRUCTURAS_MC = {
    "templo_desierto": (32, 8, 14357617, 0),
    "iglu":            (32, 8, 14357618, 0),
    "templo_jungla":   (32, 8, 14357619, 0),
    "bruja":           (32, 8, 14357620, 0),
    "outpost":         (32, 8, 165745296, 0),
    "aldea":           (34, 8, 10387312, 0),
    "barco":           (24, 4, 165745295, 0),
    "portal_ruinas":   (40, 15, 34222645, 0),
    "monumento":       (32, 5, 10387313, 1),
    "trial_chambers":  (34, 12, 94251327, 0),
}

BIOMAS_COMUNES = [
    "plains", "ocean", "deep_ocean", "desert", "forest",
    "birch_forest", "dark_forest", "taiga", "savanna",
    "jungle", "swamp", "snowy_plains", "badlands"
]

try:
    import updater
    _DIR_BASE = updater._directorio_juego()
except Exception:
    _DIR_BASE = os.path.dirname(os.path.abspath(__file__))

RUTA_SEMILLA = os.path.join(_DIR_BASE, "seed_actual.json")

# Estado de captura automática en vivo
_auto_lock = threading.Lock()
_auto_pistas = []
_auto_biomas = []
_auto_seed = None
_auto_estado = "Esperando pistas automáticas del juego (camina/vuela en Overworld)..."
_auto_buscando = False
_ultimo_intento_sig = None
_callbacks_estado = []


def _notificar_callbacks():
    for cb in list(_callbacks_estado):
        try:
            cb()
        except Exception:
            pass


def suscribir_estado(cb):
    if cb not in _callbacks_estado:
        _callbacks_estado.append(cb)


def obtener_estado_auto():
    with _auto_lock:
        return {
            "pistas": list(_auto_pistas),
            "biomas": list(_auto_biomas),
            "seed": _auto_seed,
            "estado": _auto_estado,
            "buscando": _auto_buscando,
        }


def reiniciar_auto():
    global _auto_seed, _auto_estado, _auto_buscando, _ultimo_intento_sig
    with _auto_lock:
        _auto_pistas.clear()
        _auto_biomas.clear()
        _auto_seed = None
        _auto_buscando = False
        _ultimo_intento_sig = None
        _auto_estado = "Pistas reiniciadas. Esperando estructuras y biomas del juego..."
    _notificar_callbacks()


def _buscar_cracker_exe():
    candidatos = [
        os.path.join(getattr(sys, "_MEIPASS", ""), "cracker.exe"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "cracker.exe"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cracker.exe"),
    ]
    for c in candidatos:
        if c and os.path.isfile(c):
            return c
    return None


def calcular_seed_local(pistas: list, biomas: list, hilos: int = 8) -> dict:
    ruta_exe = _buscar_cracker_exe()
    if not ruta_exe:
        raise FileNotFoundError(
            "No se encontró cracker.exe empaquetado. Compila el launcher desde GitHub Actions para incluir el motor."
        )

    reqs = []
    for p in pistas:
        tipo = str(p.get("tipo", "")).lower().strip()
        if tipo not in ESTRUCTURAS_MC:
            continue
        if "cx" in p and "cz" in p:
            cx, cz = int(p["cx"]), int(p["cz"])
        else:
            cx, cz = int(p["x"]) >> 4, int(p["z"]) >> 4
        sp, sep, salt, tri = ESTRUCTURAS_MC[tipo]
        reqs.append((sp, sep, salt, tri, cx, cz))

    if not reqs:
        return {"estado": "faltan_pistas", "mensaje": "Agrega estructuras válidas."}

    ruta_in = None
    try:
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt", encoding="utf-8") as tf:
            tf.write(f"{len(reqs)} {len(biomas)}\n")
            for sp, sep, salt, tri, cx, cz in reqs:
                tf.write(f"{sp} {sep} {salt} {tri} {cx} {cz}\n")
            for b in biomas:
                tf.write(f"{int(b['x'])} {int(b['z'])} {str(b['bioma']).strip()}\n")
            ruta_in = tf.name

        env = os.environ.copy()
        env["OMP_NUM_THREADS"] = str(max(1, int(hilos)))
        cflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

        res = subprocess.run(
            [ruta_exe, ruta_in],
            capture_output=True,
            text=True,
            env=env,
            timeout=240,
            creationflags=cflags,
        )
        lineas = [l.strip() for l in (res.stdout or "").splitlines() if l.strip()]

        seeds64, seeds48 = [], []
        for l in lineas:
            if l.startswith("TOO_MANY_LOW"):
                cant = l.split()[1]
                return {
                    "estado": "faltan_pistas",
                    "mensaje": f"Aún hay {cant} candidatos en los bits bajos (máx 256). Pasa por 1 o 2 estructuras más."
                }
            if l.startswith("INVALID_OFFSET"):
                return {"estado": "error", "mensaje": f"Coordenada de chunk fuera de rango válido ({l})."}
            if l.startswith("SEED64 "):
                seeds64.append(l.split()[1])
            elif l.startswith("SEED48 ") or l.startswith("SEED48_ONLY "):
                seeds48.append(l.split()[1])

        if seeds64:
            return {"estado": "exito", "seed": seeds64[0], "todas_64": seeds64}
        if seeds48:
            return {"estado": "parcial_48", "seed48": seeds48[0], "todas_48": seeds48}
        return {"estado": "no_encontrada", "mensaje": "Ninguna semilla coincide con esas pistas."}
    finally:
        if ruta_in and os.path.exists(ruta_in):
            try:
                os.remove(ruta_in)
            except Exception:
                pass


def guardar_seed(seed_str: str):
    os.makedirs(os.path.dirname(RUTA_SEMILLA), exist_ok=True)
    with open(RUTA_SEMILLA, "w", encoding="utf-8") as f:
        json.dump({"seed": str(seed_str)}, f, indent=2)


def _intentar_auto_crack():
    global _auto_buscando, _ultimo_intento_sig, _auto_estado, _auto_seed
    with _auto_lock:
        if _auto_buscando or _auto_seed is not None:
            return
        if len(_auto_pistas) < 3 or len(_auto_biomas) < 2:
            _auto_estado = (
                f"Capturando solo | Estructuras: {len(_auto_pistas)}/3 | "
                f"Biomas: {len(_auto_biomas)}/2"
            )
            _notificar_callbacks()
            return
        sig = (len(_auto_pistas), min(len(_auto_biomas), 4))
        if sig == _ultimo_intento_sig:
            return
        _ultimo_intento_sig = sig
        _auto_buscando = True
        pistas_copia = list(_auto_pistas)
        biomas_copia = list(_auto_biomas[:4])
        _auto_estado = f"Calculando seed automáticamente ({len(pistas_copia)} estructuras, {len(biomas_copia)} biomas)..."
    _notificar_callbacks()

    def _worker():
        global _auto_buscando, _auto_estado, _auto_seed
        hilos = max(1, (os.cpu_count() or 8) // 2)
        try:
            res = calcular_seed_local(pistas_copia, biomas_copia, hilos=hilos)
            est = res.get("estado")
            with _auto_lock:
                if est == "exito":
                    _auto_seed = res["seed"]
                    guardar_seed(_auto_seed)
                    _auto_estado = f"¡SEED ENCONTRADA AUTOMÁTICAMENTE!: {_auto_seed}"
                elif est == "parcial_48":
                    _auto_estado = f"Seed 48-bit ({res['seed48']}) — camina por otro bioma distinto para 64 bits"
                elif est == "faltan_pistas":
                    _auto_estado = f"Falta 1 estructura más (llevas {len(_auto_pistas)}). Sigue explorando..."
                else:
                    _auto_estado = res.get("mensaje", "Sin coincidencia estándar.")
        except Exception as e:
            with _auto_lock:
                _auto_estado = f"Error motor seed: {e}"
        finally:
            with _auto_lock:
                _auto_buscando = False
            _notificar_callbacks()

    threading.Thread(target=_worker, daemon=True).start()


def registrar_pista_auto(tipo: str, cx: int, cz: int):
    tipo = str(tipo).lower().strip()
    if tipo not in ESTRUCTURAS_MC:
        return
    sp = ESTRUCTURAS_MC[tipo][0]
    reg_x, reg_z = cx // sp, cz // sp

    agregado = False
    with _auto_lock:
        if _auto_seed is not None:
            return
        for p in _auto_pistas:
            if p["tipo"] == tipo and (p["cx"] // sp == reg_x and p["cz"] // sp == reg_z):
                return
        _auto_pistas.append({"tipo": tipo, "cx": cx, "cz": cz})
        agregado = True

    if agregado:
        _intentar_auto_crack()


def registrar_bioma_auto(bioma_raw: str, bx: int, bz: int):
    b = str(bioma_raw).strip().lower()
    if b.startswith("minecraft:"):
        b = b[10:]
    if not b or b in ("the_void", "nether_wastes", "the_end"):
        return

    agregado = False
    with _auto_lock:
        if _auto_seed is not None or len(_auto_biomas) >= 5:
            return
        for ex in _auto_biomas:
            if abs(ex["x"] - bx) < 48 and abs(ex["z"] - bz) < 48:
                return
            if ex["bioma"] == b and len(_auto_biomas) >= 2:
                return
        _auto_biomas.append({"x": int(bx), "z": int(bz), "bioma": b})
        agregado = True

    if agregado:
        _intentar_auto_crack()


def abrir_ventana_cloud_seed(parent=None):
    win = tk.Toplevel(parent) if parent else tk.Tk()
    win.title("JLauncher - Buscador Automático de Seed (Motor Interno)")
    win.geometry("600x600")
    if parent:
        win.transient(parent)

    pistas = []
    biomas = []
    max_hilos = os.cpu_count() or 8
    hilos_def = max(1, max_hilos // 2)

    frm = ttk.Frame(win, padding=10)
    frm.pack(fill=tk.BOTH, expand=True)

    f_top = ttk.Frame(frm)
    f_top.pack(fill=tk.X, pady=(0, 6))
    ttk.Label(f_top, text=f"Motor cubiomes ({max_hilos} hilos) — Usar:").pack(side=tk.LEFT)
    cmb_hilos = ttk.Combobox(
        f_top,
        values=[str(i) for i in (2, 4, 6, 8, 12, max_hilos) if i <= max_hilos],
        state="readonly",
        width=4,
    )
    cmb_hilos.set(str(hilos_def))
    cmb_hilos.pack(side=tk.LEFT, padx=(6, 4))
    ttk.Label(f_top, text="hilos").pack(side=tk.LEFT)

    # 1. Sección estructuras
    box_est = ttk.LabelFrame(
        frm,
        text="1. Pistas de Estructuras (se llenan solas al jugar, o agrega a mano)",
        padding=6,
    )
    box_est.pack(fill=tk.X, pady=(0, 8))

    f1 = ttk.Frame(box_est)
    f1.pack(fill=tk.X)
    cmb_tipo = ttk.Combobox(f1, values=list(ESTRUCTURAS_MC.keys()), state="readonly", width=16)
    cmb_tipo.set("templo_desierto")
    cmb_tipo.pack(side=tk.LEFT, padx=(0, 6))

    ttk.Label(f1, text="Chunk X:").pack(side=tk.LEFT)
    ent_cx = ttk.Entry(f1, width=8)
    ent_cx.pack(side=tk.LEFT, padx=(2, 6))

    ttk.Label(f1, text="Chunk Z:").pack(side=tk.LEFT)
    ent_cz = ttk.Entry(f1, width=8)
    ent_cz.pack(side=tk.LEFT, padx=(2, 6))

    lst_pistas = tk.Listbox(box_est, height=5)
    lst_pistas.pack(fill=tk.X, pady=(6, 0))

    def _add_pista():
        try:
            cx, cz = int(ent_cx.get().strip()), int(ent_cz.get().strip())
        except ValueError:
            messagebox.showerror("Dato inválido", "Chunk X y Chunk Z deben ser números enteros.", parent=win)
            return
        t = cmb_tipo.get()
        pistas.append({"tipo": t, "cx": cx, "cz": cz})
        lst_pistas.insert(tk.END, f"{t} -> Chunk ({cx}, {cz})")
        ent_cx.delete(0, tk.END)
        ent_cz.delete(0, tk.END)

    ttk.Button(f1, text="+ Agregar", command=_add_pista).pack(side=tk.LEFT)

    # 2. Sección biomas
    box_bio = ttk.LabelFrame(frm, text="2. Biomas para sacar los 64 bits (se llenan solos al jugar)", padding=6)
    box_bio.pack(fill=tk.X, pady=(0, 8))

    f2 = ttk.Frame(box_bio)
    f2.pack(fill=tk.X)
    cmb_bio = ttk.Combobox(f2, values=BIOMAS_COMUNES, width=15)
    cmb_bio.set("plains")
    cmb_bio.pack(side=tk.LEFT, padx=(0, 6))

    ttk.Label(f2, text="Bloque X:").pack(side=tk.LEFT)
    ent_bx = ttk.Entry(f2, width=8)
    ent_bx.pack(side=tk.LEFT, padx=(2, 6))

    ttk.Label(f2, text="Bloque Z:").pack(side=tk.LEFT)
    ent_bz = ttk.Entry(f2, width=8)
    ent_bz.pack(side=tk.LEFT, padx=(2, 6))

    lst_bio = tk.Listbox(box_bio, height=3)
    lst_bio.pack(fill=tk.X, pady=(6, 0))

    def _add_bioma():
        try:
            bx, bz = int(ent_bx.get().strip()), int(ent_bz.get().strip())
        except ValueError:
            messagebox.showerror("Dato inválido", "Bloque X y Z deben ser números enteros.", parent=win)
            return
        b = cmb_bio.get().strip()
        if not b:
            return
        biomas.append({"x": bx, "z": bz, "bioma": b})
        lst_bio.insert(tk.END, f"{b} en ({bx}, {bz})")
        ent_bx.delete(0, tk.END)
        ent_bz.delete(0, tk.END)

    ttk.Button(f2, text="+ Agregar", command=_add_bioma).pack(side=tk.LEFT)

    lbl_res = ttk.Label(frm, text="Listo.", font=("Segoe UI", 10, "bold"), wraplength=560)
    lbl_res.pack(pady=8)

    def _cargar_auto_en_vista():
        est = obtener_estado_auto()
        pistas.clear()
        biomas.clear()
        lst_pistas.delete(0, tk.END)
        lst_bio.delete(0, tk.END)
        for p in est["pistas"]:
            pistas.append(dict(p))
            lst_pistas.insert(tk.END, f"[AUTO] {p['tipo']} -> Chunk ({p['cx']}, {p['cz']})")
        for b in est["biomas"]:
            biomas.append(dict(b))
            lst_bio.insert(tk.END, f"[AUTO] {b['bioma']} en ({b['x']}, {b['z']})")
        lbl_res.config(text=est["estado"])

    _cargar_auto_en_vista()

    def _al_cambiar_auto():
        if win.winfo_exists():
            win.after(0, _cargar_auto_en_vista)

    suscribir_estado(_al_cambiar_auto)

    def _limpiar():
        reiniciar_auto()
        _cargar_auto_en_vista()

    def _buscar():
        if len(pistas) < 2:
            messagebox.showwarning("Pocas pistas", "Agrega o explora al menos 3 estructuras.", parent=win)
            return
        hilos = int(cmb_hilos.get())
        btn_buscar.config(state=tk.DISABLED)
        lbl_res.config(text=f"Calculando en segundo plano con {hilos} hilos...")

        def _worker():
            try:
                res = calcular_seed_local(pistas, biomas, hilos=hilos)
                est = res.get("estado")
                if est == "exito":
                    seed = res["seed"]
                    guardar_seed(seed)
                    win.after(0, lambda s=seed: lbl_res.config(text=f"SEED 64-BIT ENCONTRADA: {s}"))
                    win.after(0, lambda s=seed: messagebox.showinfo("Seed Encontrada", f"Seed guardada: {s}", parent=win))
                elif est == "parcial_48":
                    s48 = res["seed48"]
                    guardar_seed(s48)
                    win.after(0, lambda s=s48: lbl_res.config(text=f"SEED 48-BIT (agrega biomas para 64 bits): {s48}"))
                else:
                    msg = res.get("mensaje", "No encontrada")
                    win.after(0, lambda m=msg: lbl_res.config(text=m))
            except Exception as e:
                win.after(0, lambda err=e: messagebox.showerror("Error Motor Seed", str(err), parent=win))
                win.after(0, lambda: lbl_res.config(text="Error al ejecutar cracker.exe"))
            finally:
                win.after(0, lambda: btn_buscar.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    f_btn = ttk.Frame(frm)
    f_btn.pack(fill=tk.X)
    btn_buscar = ttk.Button(f_btn, text="Calcular Seed Ahora", command=_buscar)
    btn_buscar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
    ttk.Button(f_btn, text="Reiniciar Pistas", command=_limpiar).pack(side=tk.RIGHT)

    if not parent:
        win.mainloop()


if __name__ == "__main__":
    abrir_ventana_cloud_seed()
