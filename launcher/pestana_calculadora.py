import tkinter as tk
from tkinter import ttk

FG_TEXT = "#f3f4f6"
FG_MUTED = "#9ca3af"
FG_OK = "#34d399"
FG_ERR = "#f87171"

MINERALES_DATA = {
    "Diamante": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 16,
        "optimo": "Y -59",
        "optimo_rango": (-60, -53),
        "consejo": "Mina en túneles cerrados; pierde probabilidad si toca aire de cuevas."
    },
    "Escombros Ancestrales (Netherite)": {
        "dimension": "Nether",
        "min_y": 8,
        "max_y": 119,
        "optimo": "Y 15 a Y 16",
        "optimo_rango": (13, 17),
        "consejo": "Nunca aparece expuesto al aire; ideal usar camas o TNT en Y 15."
    },
    "Hierro": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 320,
        "optimo": "Y 15 - 16 (subterráneo) / Y 232 (montañas)",
        "optimo_rango": (12, 20),
        "consejo": "También forma mega-vetas de hierro entre Y -60 y Y -8."
    },
    "Oro": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 32,
        "optimo": "Y -16 (hasta Y 256 en bioma Badlands/Mesa)",
        "optimo_rango": (-20, -12),
        "consejo": "En biomas Badlands (Mesa) abunda cerca de la superficie."
    },
    "Cobre": {
        "dimension": "Overworld",
        "min_y": -16,
        "max_y": 112,
        "optimo": "Y 48",
        "optimo_rango": (40, 56),
        "consejo": "Mucho más abundante en Cuevas de Estalactitas (Dripstone Caves)."
    },
    "Redstone": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 16,
        "optimo": "Y -59",
        "optimo_rango": (-63, -50),
        "consejo": "Se genera junto al diamante en las capas más profundas."
    },
    "Lapislázuli": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 64,
        "optimo": "Y 0",
        "optimo_rango": (-8, 8),
        "consejo": "Las vetas grandes en Y 0 no se generan expuestas al aire."
    },
    "Carbón": {
        "dimension": "Overworld",
        "min_y": 0,
        "max_y": 320,
        "optimo": "Y 96",
        "optimo_rango": (85, 110),
        "consejo": "No aparece por debajo de Y 0; muy común en montañas."
    },
    "Esmeralda": {
        "dimension": "Overworld",
        "min_y": -16,
        "max_y": 320,
        "optimo": "Y 236",
        "optimo_rango": (210, 260),
        "consejo": "Exclusivo de biomas montañosos (picos nevados y colinas altas)."
    },
    "Cuarzo del Nether": {
        "dimension": "Nether",
        "min_y": 10,
        "max_y": 117,
        "optimo": "Y 15 - 16 (poca lava)",
        "optimo_rango": (14, 18),
        "consejo": "Se genera en todo el Nether; Y 16 evita lagos de lava."
    }
}


class PanelCalculadora:
    def __init__(self, parent, launcher_app):
        self.parent = parent
        self.app = launcher_app
        self._construir_ui()

    def _construir_ui(self):
        ttk.Label(self.parent, text="1. Consultar altura por mineral:", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W)
        self.combo_mineral = ttk.Combobox(self.parent, values=list(MINERALES_DATA.keys()), state="readonly")
        self.combo_mineral.set("Diamante")
        self.combo_mineral.pack(fill=tk.X, pady=(3, 6))
        self.combo_mineral.bind("<<ComboboxSelected>>", self.mostrar_info_mineral)

        self.lbl_info_mineral = ttk.Label(self.parent, text="", wraplength=490, justify=tk.LEFT, foreground=FG_OK)
        self.lbl_info_mineral.pack(fill=tk.X, pady=(0, 10))
        self.mostrar_info_mineral()

        ttk.Separator(self.parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)
        ttk.Label(self.parent, text="2. Probabilidad en tu altura Y actual:", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(4, 3))

        fila_y = ttk.Frame(self.parent)
        fila_y.pack(fill=tk.X, pady=(2, 6))
        ttk.Label(fila_y, text="Capa Y:").pack(side=tk.LEFT)
        self.entrada_y = ttk.Entry(fila_y, width=8)
        self.entrada_y.insert(0, "-59")
        self.entrada_y.pack(side=tk.LEFT, padx=(5, 10))
        self.entrada_y.bind("<Return>", lambda e: self.calcular_por_altura())

        self.combo_dim = ttk.Combobox(fila_y, values=["Overworld", "Nether"], state="readonly", width=11)
        self.combo_dim.set("Overworld")
        self.combo_dim.pack(side=tk.LEFT, padx=(0, 10))
        self.combo_dim.bind("<<ComboboxSelected>>", lambda e: self.calcular_por_altura())

        ttk.Button(fila_y, text="Calcular", command=self.calcular_por_altura).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.lbl_resultado_y = ttk.Label(self.parent, text="", wraplength=490, justify=tk.LEFT)
        self.lbl_resultado_y.pack(fill=tk.X, pady=(4, 8))
        self.calcular_por_altura()

        ttk.Separator(self.parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        fila_sync = ttk.Frame(self.parent)
        fila_sync.pack(fill=tk.X, pady=(4, 0))
        ttk.Label(fila_sync, text="Puerto UDP:").pack(side=tk.LEFT)
        self.entrada_puerto = ttk.Entry(fila_sync, width=7)
        puerto_cfg = getattr(self.app, "config", {}).get("puerto", "25599")
        self.entrada_puerto.insert(0, str(puerto_cfg))
        self.entrada_puerto.pack(side=tk.LEFT, padx=(4, 8))
        self.entrada_puerto.bind("<Return>", lambda e: self._notificar_cambio_udp())

        self.var_sync = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            fila_sync,
            text="Sincronizar datos en tiempo real",
            variable=self.var_sync,
            command=self._notificar_cambio_udp
        ).pack(side=tk.LEFT)

    def _notificar_cambio_udp(self):
        if hasattr(self.app, "reiniciar_receptor_udp"):
            self.app.reiniciar_receptor_udp()
        elif hasattr(self.app, "panel_radar"):
            self.app.panel_radar.reiniciar_receptor_udp()

    def obtener_puerto(self):
        txt = self.entrada_puerto.get().strip()
        return int(txt) if txt.isdigit() else 25599

    def sync_activo(self):
        return bool(self.var_sync.get())

    def mostrar_info_mineral(self, event=None):
        nombre = self.combo_mineral.get()
        datos = MINERALES_DATA.get(nombre)
        if datos:
            texto = (
                f"• Dimensión: {datos['dimension']}  |  Rango: Y {datos['min_y']} a Y {datos['max_y']}\n"
                f"• Mejor altura: {datos['optimo']}\n"
                f"• Consejo: {datos['consejo']}"
            )
            self.lbl_info_mineral.config(text=texto)

    def calcular_por_altura(self):
        try:
            y = int(self.entrada_y.get().strip())
        except ValueError:
            self.lbl_resultado_y.config(text="Ingresa un número entero válido para la capa Y.", foreground=FG_ERR)
            return

        dim = self.combo_dim.get()
        optimos = []
        posibles = []

        for nombre, datos in MINERALES_DATA.items():
            if datos["dimension"] != dim:
                continue
            if datos["min_y"] <= y <= datos["max_y"]:
                r_min, r_max = datos["optimo_rango"]
                if r_min <= y <= r_max:
                    optimos.append(nombre)
                else:
                    posibles.append(nombre)

        if not optimos and not posibles:
            self.lbl_resultado_y.config(
                text=f"En Y {y} ({dim}) no se generan minerales estándar.",
                foreground=FG_MUTED
            )
            return

        lineas = []
        if optimos:
            lineas.append(f"★ Probabilidad MÁXIMA: {', '.join(optimos)}")
        if posibles:
            lineas.append(f"• También aparecen: {', '.join(posibles)}")

        self.lbl_resultado_y.config(text="\n".join(lineas), foreground=FG_TEXT)

    def actualizar_desde_juego(self, y_str, dim):
        self.entrada_y.delete(0, tk.END)
        self.entrada_y.insert(0, y_str)
        self.combo_dim.set(dim)
        self.calcular_por_altura()
