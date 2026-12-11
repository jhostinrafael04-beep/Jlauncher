import os
import re
import json
import shutil
import zipfile
import threading
import urllib.parse
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

class PanelMods:
    def __init__(self, parent, launcher_app):
        self.parent = parent
        self.app = launcher_app  # Referencia al launcher principal para usar sus métodos

        self._construir_ui()
        self.refrescar_lista_mods()
        self.refrescar_lista_mundos()

    def _construir_ui(self):
        # 1. Mods instalados
        marco_mods_loc = ttk.LabelFrame(self.parent, text="Mods instalados en tu instancia/versión", padding=(8, 6))
        marco_mods_loc.pack(fill=tk.X, pady=(0, 8))

        self.lista_mods_box = tk.Listbox(
            marco_mods_loc, height=5,
            bg=self.app.BG_INPUT, fg=self.app.FG_TEXT,
            selectbackground=self.app.ACCENT, selectforeground="#0b1116",
            borderwidth=0, highlightthickness=1, highlightbackground=self.app.BORDER,
            font=("Consolas", 9)
        )
        self.lista_mods_box.pack(fill=tk.X, pady=(0, 6))
        self.lista_mods_box.bind("<Double-Button-1>", lambda e: self.alternar_mod_seleccionado())

        fila_btns_mods = ttk.Frame(marco_mods_loc)
        fila_btns_mods.pack(fill=tk.X)
        ttk.Button(fila_btns_mods, text="Activar/Desactivar", command=self.alternar_mod_seleccionado).pack(side=tk.LEFT)
        ttk.Button(fila_btns_mods, text="Eliminar", command=self.eliminar_mod_seleccionado).pack(side=tk.LEFT, padx=(4, 4))
        ttk.Button(fila_btns_mods, text="Fabric API", command=self.app.instalar_fabric_api).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(fila_btns_mods, text="Pack FPS", command=self.app.instalar_pack_fps).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(fila_btns_mods, text="Instalar .mrpack", command=self.app.instalar_mrpack).pack(side=tk.RIGHT)

        # 2. Buscador Modrinth
        marco_modrinth = ttk.LabelFrame(self.parent, text="Buscador Modrinth (con dependencias automáticas)", padding=(8, 6))
        marco_modrinth.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        fila_busq = ttk.Frame(marco_modrinth)
        fila_busq.pack(fill=tk.X, pady=(0, 6))
        self.entrada_modrinth = ttk.Entry(fila_busq)
        self.entrada_modrinth.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.entrada_modrinth.bind("<Return>", lambda e: self.app.buscar_en_modrinth())

        self.combo_tipo_modrinth = ttk.Combobox(fila_busq, values=["Mod", "Shader", "Resource Pack"], state="readonly", width=13)
        self.combo_tipo_modrinth.set("Mod")
        self.combo_tipo_modrinth.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_buscar_modrinth = ttk.Button(fila_busq, text="Buscar", command=self.app.buscar_en_modrinth)
        self.btn_buscar_modrinth.pack(side=tk.RIGHT)

        self.lista_modrinth_box = tk.Listbox(
            marco_modrinth, height=6,
            bg=self.app.BG_INPUT, fg=self.app.FG_TEXT,
            selectbackground=self.app.ACCENT, selectforeground="#0b1116",
            borderwidth=0, highlightthickness=1, highlightbackground=self.app.BORDER,
            font=("Segoe UI", 9)
        )
        self.lista_modrinth_box.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        self.btn_instalar_modrinth = ttk.Button(
            marco_modrinth, text="Instalar seleccionado en esta instancia",
            style="Accent.TButton", command=self.app.instalar_resultado_modrinth
        )
        self.btn_instalar_modrinth.pack(fill=tk.X)

        # 3. Backups de mundos
        marco_backups = ttk.LabelFrame(self.parent, text="Backups de Mundos (.zip)", padding=(8, 6))
        marco_backups.pack(fill=tk.X)

        fila_bkp = ttk.Frame(marco_backups)
        fila_bkp.pack(fill=tk.X)
        self.combo_mundos = ttk.Combobox(fila_bkp, values=[], state="readonly")
        self.combo_mundos.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        ttk.Button(fila_bkp, text="Crear Backup", command=self.app.crear_backup_mundo).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(fila_bkp, text="Abrir Backups", command=self.app.abrir_carpeta_backups).pack(side=tk.RIGHT)

    def refrescar_lista_mods(self):
        self.lista_mods_box.delete(0, tk.END)
        version = self.app.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.app.obtener_dir_instancia(), "mods", version)
        if not os.path.isdir(carpeta):
            return
        archivos = sorted(f for f in os.listdir(carpeta) if f.lower().endswith((".jar", ".jar.disabled")))
        for arch in archivos:
            etiqueta = f"[OFF] {arch[:-9]}" if arch.lower().endswith(".disabled") else f"[ON]  {arch}"
            self.lista_mods_box.insert(tk.END, etiqueta)

    def _archivo_mod_seleccionado(self):
        sel = self.lista_mods_box.curselection()
        if not sel:
            return None, None
        texto = self.lista_mods_box.get(sel[0])
        version = self.app.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.app.obtener_dir_instancia(), "mods", version)
        nombre = (texto[6:] + ".disabled") if texto.startswith("[OFF] ") else texto[6:]
        return carpeta, nombre

    def alternar_mod_seleccionado(self):
        carpeta, nombre = self._archivo_mod_seleccionado()
        if not nombre:
            return
        ruta = os.path.join(carpeta, nombre)
        if not os.path.exists(ruta):
            return
        nuevo = nombre[:-9] if nombre.lower().endswith(".disabled") else (nombre + ".disabled")
        try:
            os.replace(ruta, os.path.join(carpeta, nuevo))
            self.refrescar_lista_mods()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cambiar el estado del mod:\n{e}")

    def eliminar_mod_seleccionado(self):
        carpeta, nombre = self._archivo_mod_seleccionado()
        if not nombre:
            return
        if not messagebox.askyesno("Eliminar mod", f"¿Seguro que quieres borrar '{nombre}'?"):
            return
        try:
            os.remove(os.path.join(carpeta, nombre))
            self.refrescar_lista_mods()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar:\n{e}")

    def refrescar_lista_mundos(self):
        saves = os.path.join(self.app.obtener_dir_instancia(), "saves")
        mundos = []
        if os.path.isdir(saves):
            mundos = sorted(d for d in os.listdir(saves) if os.path.isdir(os.path.join(saves, d)))
        self.combo_mundos.config(values=mundos)
        self.combo_mundos.set(mundos[0] if mundos else "")
