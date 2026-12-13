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
                    "mensaje": f"Aún hay {cant} candidatos en los bits bajos (máx 256). Agrega 1 o 2 estructuras más (templo_desierto / outpost / iglu / bruja / barco)."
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
        return {"estado": "no_encontrada", "mensaje": "Ninguna semilla coincide con esas pistas. Revisa que cada chunk sea la esquina de inicio."}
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


def abrir_ventana_cloud_seed(parent=None):
    win = tk.Toplevel(parent) if parent else tk.Tk()
    win.title("JLauncher - Buscador Real de Seed (Motor Interno)")
    win.geometry("580x560")
    if parent:
        win.transient(parent)

    pistas = []
    biomas = []
    max_hilos = os.cpu_count() or 8
    hilos_def = max(1, max_hilos // 2)

    frm = ttk.Frame(win, padding=10)
    frm.pack(fill=tk.BOTH, expand=True)

    f_top = ttk.Frame(frm)
    f_top.pack(fill=tk.X, pady=(0, 8))
    ttk.Label(f_top, text=f"Motor integrado cubiomes (tu PC tiene {max_hilos} hilos) — Usar:").pack(side=tk.LEFT)
    cmb_hilos = ttk.Combobox(
        f_top,
        values=[str(i) for i in (2, 4, 6, 8, 12, max_hilos) if i <= max_hilos],
        state="readonly",
        width=4,
    )
    cmb_hilos.set(str(hilos_def))
    cmb_hilos.pack(side=tk.LEFT, padx=(6, 4))
    ttk.Label(f_top, text="hilos (mitad = cero lag en Minecraft)").pack(side=tk.LEFT)

    # 1. Sección estructuras
    box_est = ttk.LabelFrame(
        frm,
        text="1. Pistas de Estructuras (4-5 templos/outposts/iglús/barcos = ~2-6 segs)",
        padding=6,
    )
    box_est.pack(fill=tk.X, pady=(0, 8))

    f1 = ttk.Frame(box_est)
    f1.pack(fill=tk.X)
    cmb_tipo = ttk.Combobox(f1, values=list(ESTRUCTURAS_MC.keys()), state="readonly", width=16)
    cmb_tipo.set("outpost")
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
    box_bio = ttk.LabelFrame(frm, text="2. Biomas para sacar los 64 bits (2 o 3)", padding=6)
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

    lbl_res = ttk.Label(frm, text="Listo para buscar en segundo plano.", font=("Segoe UI", 10, "bold"), wraplength=540)
    lbl_res.pack(pady=8)

    def _limpiar():
        pistas.clear()
        biomas.clear()
        lst_pistas.delete(0, tk.END)
        lst_bio.delete(0, tk.END)
        lbl_res.config(text="Listo para buscar en segundo plano.")

    def _buscar():
        if len(pistas) < 2:
            messagebox.showwarning("Pocas pistas", "Agrega al menos 3 estructuras (ideal 4-5).", parent=win)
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
    btn_buscar = ttk.Button(f_btn, text="Calcular Seed en Segundo Plano", command=_buscar)
    btn_buscar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
    ttk.Button(f_btn, text="Limpiar", command=_limpiar).pack(side=tk.RIGHT)

    if not parent:
        win.mainloop()


if __name__ == "__main__":
    abrir_ventana_cloud_seed()
