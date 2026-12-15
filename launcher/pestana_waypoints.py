import json
import math
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import udp_hub
except ImportError:
    udp_hub = None


class PanelWaypoints:
    def __init__(self, parent, launcher_app):
        self.parent = parent
        self.app = launcher_app
        self.mundo_activo = "general"

        self._construir_ui()
        self.cargar_waypoints()

    def _construir_ui(self):
        bg_input = getattr(self.app, "BG_INPUT", "#2a303c")
        fg_text = getattr(self.app, "FG_TEXT", "#f3f4f6")
        accent = getattr(self.app, "ACCENT", "#10b981")
        border = getattr(self.app, "BORDER", "#374151")
        fg_ok = getattr(self.app, "FG_OK", "#34d399")
        es_privada = getattr(self.app, "ES_PRIVADA", True)

        if es_privada:
            fila_perfil = ttk.Frame(self.parent)
            fila_perfil.pack(fill=tk.X, pady=(0, 6))
            ttk.Label(fila_perfil, text="Mundo / Servidor:", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
            self.combo_mundo = ttk.Combobox(fila_perfil, state="readonly")
            self.combo_mundo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))
            self.combo_mundo.bind("<<ComboboxSelected>>", self._al_cambiar_combo_mundo)

        marco_wp_add = ttk.LabelFrame(self.parent, text="Guardar Marcador / Waypoint (o usa /guardar en el chat)", padding=(10, 8))
        marco_wp_add.pack(fill=tk.X, pady=(0, 8))

        fila_wp1 = ttk.Frame(marco_wp_add)
        fila_wp1.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(fila_wp1, text="Nombre:").pack(side=tk.LEFT)
        self.wp_nombre = ttk.Entry(fila_wp1, width=18)
        self.wp_nombre.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))
        ttk.Label(fila_wp1, text="Dim:").pack(side=tk.LEFT)
        self.wp_dim = ttk.Combobox(fila_wp1, values=["Overworld", "Nether", "End"], state="readonly", width=10)
        self.wp_dim.set("Overworld")
        self.wp_dim.pack(side=tk.RIGHT)

        fila_wp2 = ttk.Frame(marco_wp_add)
        fila_wp2.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(fila_wp2, text="X:").pack(side=tk.LEFT)
        self.wp_x = ttk.Entry(fila_wp2, width=8)
        self.wp_x.pack(side=tk.LEFT, padx=(4, 8))
        ttk.Label(fila_wp2, text="Y:").pack(side=tk.LEFT)
        self.wp_y = ttk.Entry(fila_wp2, width=7)
        self.wp_y.pack(side=tk.LEFT, padx=(4, 8))
        ttk.Label(fila_wp2, text="Z:").pack(side=tk.LEFT)
        self.wp_z = ttk.Entry(fila_wp2, width=8)
        self.wp_z.pack(side=tk.LEFT, padx=(4, 8))
        if es_privada:
            ttk.Button(fila_wp2, text="Usar pos. actual", command=self.rellenar_waypoint_actual).pack(side=tk.RIGHT)

        fila_wp3 = ttk.Frame(marco_wp_add)
        fila_wp3.pack(fill=tk.X)
        ttk.Button(fila_wp3, text="Guardar Waypoint", style="Accent.TButton", command=self.agregar_waypoint).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        if es_privada and udp_hub and hasattr(udp_hub, "enviar_capa"):
            ttk.Button(fila_wp3, text="Ver en 3D", command=self.proyectar_waypoint_3d).pack(side=tk.LEFT, padx=(0, 4))
            ttk.Button(fila_wp3, text="Ocultar 3D", command=self.ocultar_waypoint_3d).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(fila_wp3, text="Eliminar seleccionado", command=self.eliminar_waypoint).pack(side=tk.RIGHT)

        marco_wp_list = ttk.LabelFrame(self.parent, text="Waypoints guardados (haz clic para calcular Portal Nether)", padding=(10, 8))
        marco_wp_list.pack(fill=tk.BOTH, expand=True)

        self.lista_wp_box = tk.Listbox(
            marco_wp_list, height=9,
            bg=bg_input, fg=fg_text,
            selectbackground=accent, selectforeground="#0b1116",
            borderwidth=0, highlightthickness=1, highlightbackground=border,
            font=("Consolas", 9)
        )
        self.lista_wp_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.lista_wp_box.bind("<<ListboxSelect>>", lambda e: self.actualizar_info_waypoint())

        self.lbl_wp_info = ttk.Label(
            marco_wp_list,
            text="Selecciona un Waypoint para ver su coordenada equivalente de Portal Nether (X÷8, Z÷8).",
            wraplength=500, justify=tk.LEFT, foreground=fg_ok, font=("Consolas", 9)
        )
        self.lbl_wp_info.pack(fill=tk.X)

        if es_privada and udp_hub and hasattr(udp_hub, "suscribir"):
            udp_hub.suscribir(
                "MUNDO",
                lambda mid: self.parent.after(0, lambda m=mid: self.cambiar_mundo_activo(m, ocultar_3d=True)) if self.parent.winfo_exists() else None
            )
            udp_hub.suscribir(
                "WP",
                lambda wp: self.parent.after(0, lambda d=wp: self.agregar_waypoint_desde_juego(d)) if self.parent.winfo_exists() else None
            )

    @staticmethod
    def _limpiar_id(mundo_id: str) -> str:
        limpio = re.sub(r"[^a-zA-Z0-9._-]", "_", str(mundo_id or "").strip())
        return limpio or "general"

    def _ruta_waypoints(self, mundo_id: str = None):
        mid = self._limpiar_id(mundo_id if mundo_id is not None else self.mundo_activo)
        nombre = "waypoints.json" if mid == "general" else f"waypoints_{mid}.json"
        return os.path.join(self.app.obtener_dir_instancia(), nombre)

    def _refrescar_combo_mundos(self):
        if not hasattr(self, "combo_mundo"):
            return
        perfiles = ["general"]
        dir_inst = self.app.obtener_dir_instancia()
        if os.path.isdir(dir_inst):
            for arch in sorted(os.listdir(dir_inst)):
                if arch.startswith("waypoints_") and arch.endswith(".json"):
                    mid = arch[len("waypoints_"):-len(".json")]
                    if mid and mid not in perfiles:
                        perfiles.append(mid)
        if self.mundo_activo not in perfiles:
            perfiles.append(self.mundo_activo)
        self.combo_mundo.config(values=perfiles)
        self.combo_mundo.set(self.mundo_activo)

    def _al_cambiar_combo_mundo(self, _=None):
        sel = self._limpiar_id(self.combo_mundo.get())
        if sel != self.mundo_activo:
            self.cambiar_mundo_activo(sel, ocultar_3d=False)

    def cambiar_mundo_activo(self, mundo_id: str, ocultar_3d: bool = True):
        nuevo = self._limpiar_id(mundo_id)
        if nuevo == self.mundo_activo:
            return
        self.mundo_activo = nuevo
        if ocultar_3d and udp_hub and hasattr(udp_hub, "ocultar_capa"):
            try:
                udp_hub.ocultar_capa("wp_marcador")
            except Exception:
                pass
        self.cargar_waypoints()

    def cargar_waypoints(self):
        self.app.waypoints_actuales = []
        ruta = self._ruta_waypoints()
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self.app.waypoints_actuales = data
            except Exception:
                pass
        self._refrescar_combo_mundos()
        self.refrescar_lista_waypoints()

    def guardar_waypoints(self):
        dir_inst = self.app.obtener_dir_instancia()
        os.makedirs(dir_inst, exist_ok=True)
        with open(self._ruta_waypoints(), "w", encoding="utf-8") as f:
            json.dump(self.app.waypoints_actuales, f, indent=2)
        self._refrescar_combo_mundos()

    def refrescar_lista_waypoints(self):
        if not hasattr(self, "lista_wp_box"):
            return
        self.lista_wp_box.delete(0, tk.END)
        for wp in self.app.waypoints_actuales:
            self.lista_wp_box.insert(tk.END, f"{wp['nombre']}  |  X:{wp['x']} Y:{wp['y']} Z:{wp['z']} ({wp['dim']})")
        self.actualizar_info_waypoint()

    def rellenar_waypoint_actual(self):
        if not self.app.ultima_pos:
            messagebox.showinfo("Sin posición", "Entra al mundo primero para capturar tu posición actual.")
            return
        px, py, pz, dim_raw, _ = self.app.ultima_pos
        self.wp_x.delete(0, tk.END); self.wp_x.insert(0, str(px))
        self.wp_y.delete(0, tk.END); self.wp_y.insert(0, str(py))
        self.wp_z.delete(0, tk.END); self.wp_z.insert(0, str(pz))
        self.wp_dim.set(self.app._normalizar_dimension(dim_raw))

    def agregar_waypoint(self):
        nombre = self.wp_nombre.get().strip() or "Punto"
        try:
            x = int(float(self.wp_x.get().strip()))
            y = int(float(self.wp_y.get().strip()))
            z = int(float(self.wp_z.get().strip()))
        except ValueError:
            messagebox.showwarning("Coordenadas inválidas", "X, Y y Z deben ser números enteros.")
            return
        dim = self.wp_dim.get()
        self.app.waypoints_actuales.append({"nombre": nombre, "x": x, "y": y, "z": z, "dim": dim})
        self.guardar_waypoints()
        self.wp_nombre.delete(0, tk.END)
        self.refrescar_lista_waypoints()

    def agregar_waypoint_desde_juego(self, wp: dict):
        mid = wp.get("mundo_id", "")
        if mid and self._limpiar_id(mid) != self.mundo_activo:
            self.cambiar_mundo_activo(mid, ocultar_3d=True)
        limpio = {"nombre": wp["nombre"], "x": wp["x"], "y": wp["y"], "z": wp["z"], "dim": wp["dim"]}
        self.app.waypoints_actuales.append(limpio)
        self.guardar_waypoints()
        self.refrescar_lista_waypoints()

    def eliminar_waypoint(self):
        sel = self.lista_wp_box.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.app.waypoints_actuales):
            self.app.waypoints_actuales.pop(idx)
            self.guardar_waypoints()
            self.refrescar_lista_waypoints()

    def proyectar_waypoint_3d(self):
        if not udp_hub or not hasattr(udp_hub, "enviar_capa"):
            return
        sel = self.lista_wp_box.curselection()
        if not sel or sel[0] >= len(self.app.waypoints_actuales):
            messagebox.showinfo("Selecciona uno", "Elige un waypoint de la lista para verlo en 3D.")
            return
        wp = self.app.waypoints_actuales[sel[0]]
        if self.app.ultima_pos:
            dim_jug = self.app._normalizar_dimension(self.app.ultima_pos[3])
            if dim_jug != wp["dim"]:
                messagebox.showwarning("Otra dimensión", f"Ese waypoint está en {wp['dim']} y tú estás en {dim_jug}.")
                return
        bloques = [{"x": 0, "y": i, "z": 0, "b": "mob_spot" if i % 2 == 0 else "glass", "d": ""} for i in range(6)]
        try:
            udp_hub.enviar_capa("wp_marcador", (wp["x"], wp["y"], wp["z"]), bloques)
            self.lbl_wp_info.config(text=f"✔ Baliza 3D proyectada en '{wp['nombre']}' (sin borrar tus granjas).")
        except Exception as e:
            messagebox.showerror("Error UDP", f"No se pudo enviar al juego:\n{e}")

    def ocultar_waypoint_3d(self):
        if not udp_hub or not hasattr(udp_hub, "ocultar_capa"):
            return
        try:
            udp_hub.ocultar_capa("wp_marcador")
            self.actualizar_info_waypoint()
        except Exception:
            pass

    def actualizar_info_waypoint(self):
        if not hasattr(self, "lbl_wp_info"):
            return
        sel = self.lista_wp_box.curselection()
        if not sel or sel[0] >= len(self.app.waypoints_actuales):
            self.lbl_wp_info.config(text=f"[{self.mundo_activo}] Selecciona un Waypoint para ver su portal Nether y distancia.")
            return

        wp = self.app.waypoints_actuales[sel[0]]
        lineas = []
        if wp["dim"] == "Overworld":
            lineas.append(f"Portal en el Nether: X: {wp['x'] // 8}  Z: {wp['z'] // 8}")
        elif wp["dim"] == "Nether":
            lineas.append(f"Salida en Overworld: X: {wp['x'] * 8}  Z: {wp['z'] * 8}")
        else:
            lineas.append(f"Coordenada en End: X: {wp['x']} Y: {wp['y']} Z: {wp['z']}")

        if getattr(self.app, "ES_PRIVADA", True) and self.app.ultima_pos:
            px, py, pz, dim_raw, _ = self.app.ultima_pos
            dim_jug = self.app._normalizar_dimension(dim_raw)
            if dim_jug == wp["dim"]:
                dist = round(math.dist((px, py, pz), (wp["x"], wp["y"], wp["z"])), 1)
                dir_txt = self.app._direccion_completa(px, py, pz, wp["x"], wp["y"], wp["z"])
                lineas.append(f"Distancia desde ti: {dist}m | {dir_txt}")
            else:
                lineas.append(f"Estás en {dim_jug} (el waypoint está en {wp['dim']}).")

        self.lbl_wp_info.config(text="\n".join(lineas))
