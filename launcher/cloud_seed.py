import json
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import urllib.error
import urllib.request

TIPOS_ESTRUCTURA = [
    "templo_desierto",
    "templo_jungla",
    "iglu",
    "bruja",
    "outpost",
    "barco",
    "aldea",
    "trial_chambers",
    "portal_ruinas",
    "monumento",
]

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


def consultar_colab_seed(url_colab: str, pistas: list, biomas: list) -> dict:
    url = url_colab.strip().rstrip("/") + "/api/crackear"
    cuerpo = json.dumps({"pistas": pistas, "biomas": biomas}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=cuerpo,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "JLauncher-CloudSeed/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=190) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", errors="replace")
        try:
            return json.loads(detalle)
        except Exception:
            raise RuntimeError(f"HTTP {e.code}: {detalle or e.reason}") from e


def guardar_seed(seed_str: str):
    os.makedirs(os.path.dirname(RUTA_SEMILLA), exist_ok=True)
    with open(RUTA_SEMILLA, "w", encoding="utf-8") as f:
        json.dump({"seed": str(seed_str)}, f, indent=2)


def abrir_ventana_cloud_seed(parent=None):
    win = tk.Toplevel(parent) if parent else tk.Tk()
    win.title("JLauncher - Cloud Seed Cracker Real (Colab)")
    win.geometry("580x580")
    if parent:
        win.transient(parent)

    pistas = []
    biomas = []

    frm = ttk.Frame(win, padding=10)
    frm.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frm, text="URL de Google Colab (Cloudflare Tunnel):").pack(anchor=tk.W)
    var_url = tk.StringVar()
    ttk.Entry(frm, textvariable=var_url).pack(fill=tk.X, pady=(2, 8))

    # 1. Sección de estructuras
    box_est = ttk.LabelFrame(
        frm,
        text="1. Pistas de Estructuras (mín. 3-4 templos/outposts/iglús/barcos)",
        padding=6,
    )
    box_est.pack(fill=tk.X, pady=(0, 8))

    f1 = ttk.Frame(box_est)
    f1.pack(fill=tk.X)
    cmb_tipo = ttk.Combobox(f1, values=TIPOS_ESTRUCTURA, state="readonly", width=16)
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

    # 2. Sección de biomas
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

    lbl_res = ttk.Label(frm, text="Esperando cálculo...", font=("Segoe UI", 10, "bold"), wraplength=540)
    lbl_res.pack(pady=8)

    def _limpiar():
        pistas.clear()
        biomas.clear()
        lst_pistas.delete(0, tk.END)
        lst_bio.delete(0, tk.END)
        lbl_res.config(text="Esperando cálculo...")

    def _buscar():
        url = var_url.get().strip()
        if not url.startswith("https://"):
            messagebox.showerror("Falta URL", "Pega la URL https://...trycloudflare.com de Google Colab.", parent=win)
            return
        if len(pistas) < 2:
            messagebox.showwarning("Pocas pistas", "Agrega al menos 3 estructuras para reducir candidatos.", parent=win)
            return
        btn_buscar.config(state=tk.DISABLED)
        lbl_res.config(text="Calculando en Colab (puede tardar 5-30s)...")

        def _worker():
            try:
                res = consultar_colab_seed(url, pistas, biomas)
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
                win.after(0, lambda err=e: messagebox.showerror("Error Colab", str(err), parent=win))
                win.after(0, lambda: lbl_res.config(text="Error al consultar Colab"))
            finally:
                win.after(0, lambda: btn_buscar.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    f_btn = ttk.Frame(frm)
    f_btn.pack(fill=tk.X)
    btn_buscar = ttk.Button(f_btn, text="Calcular Seed Real en Colab", command=_buscar)
    btn_buscar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
    ttk.Button(f_btn, text="Limpiar", command=_limpiar).pack(side=tk.RIGHT)

    if not parent:
        win.mainloop()


if __name__ == "__main__":
    abrir_ventana_cloud_seed()
