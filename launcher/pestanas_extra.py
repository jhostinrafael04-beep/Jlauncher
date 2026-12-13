import json
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import cloud_seed
except ImportError:
    cloud_seed = None

try:
    import herramientas_avanzadas
except ImportError:
    herramientas_avanzadas = None

try:
    import utilidades_extra
except ImportError:
    utilidades_extra = None

try:
    import calculadora_yunque
except ImportError:
    calculadora_yunque = None

try:
    import generador_librerias
except ImportError:
    generador_librerias = None

try:
    import calculadora_xp
except ImportError:
    calculadora_xp = None

try:
    import gestor_tareas
except ImportError:
    gestor_tareas = None

try:
    import optimizador_rendimiento
except ImportError:
    optimizador_rendimiento = None


def _buscar_notebook(widget):
    for hijo in widget.winfo_children():
        if isinstance(hijo, ttk.Notebook):
            return hijo
        encontrado = _buscar_notebook(hijo)
        if encontrado is not None:
            return encontrado
    return None


def agregar_pestanas(root, app=None):
    nb = _buscar_notebook(root)
    if nb is None:
        return

    # ----------------------------------------------------------
    # PESTAÑA 1: Conversor Schematic -> JSON
    # ----------------------------------------------------------
    if herramientas_avanzadas:
        tab_conv = ttk.Frame(nb, padding=10)
        nb.add(tab_conv, text="Conversor")

        ttk.Label(
            tab_conv,
            text="Convertir .schematic a JSON de JLauncher",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor=tk.W, pady=(0, 8))

        lbl_conv = ttk.Label(tab_conv, text="Ningún archivo convertido todavía.")
        lbl_conv.pack(anchor=tk.W, pady=(0, 6))

        txt_prev = tk.Text(tab_conv, height=14, bg="#161b22", fg="#e6edf3", font=("Consolas", 9))
        txt_prev.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        ultimo_json = {"data": None}

        def _convertir():
            ruta = filedialog.askopenfilename(
                title="Seleccionar archivo .schematic",
                filetypes=[("Schematic", "*.schematic"), ("Todos", "*.*")],
                parent=tab_conv,
            )
            if not ruta:
                return
            res = herramientas_avanzadas.convertir_schematic_a_json(ruta)
            if not res:
                messagebox.showerror("Error", "No se pudo convertir. Verifica que 'nbtlib' esté instalado.", parent=tab_conv)
                return
            ultimo_json["data"] = res
            bloques = len(res.get("plano_3d", []))
            lbl_conv.config(text=f"Convertido: {res['nombre']} ({bloques} bloques)")
            txt_prev.delete("1.0", tk.END)
            txt_prev.insert("1.0", json.dumps(res, indent=2, ensure_ascii=False)[:8000])

        def _guardar_en_granjas():
            if not ultimo_json["data"]:
                messagebox.showwarning("Vacío", "Convierte un .schematic primero.", parent=tab_conv)
                return
            ruta = filedialog.asksaveasfilename(
                title="Guardar JSON convertido",
                defaultextension=".json",
                filetypes=[("JSON", "*.json")],
                parent=tab_conv,
            )
            if not ruta:
                return
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(ultimo_json["data"], f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Guardado", "Listo. Ya puedes importarlo en la pestaña Granjas.", parent=tab_conv)

        fb = ttk.Frame(tab_conv)
        fb.pack(fill=tk.X)
        ttk.Button(fb, text="Seleccionar .schematic y Convertir", command=_convertir).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(fb, text="Guardar .json", command=_guardar_en_granjas).pack(side=tk.LEFT)

    # ----------------------------------------------------------
    # PESTAÑA 2: Semillas, Estructuras y Diagnóstico UDP
    # ----------------------------------------------------------
    if utilidades_extra or cloud_seed:
        tab_seed = ttk.Frame(nb, padding=10)
        nb.add(tab_seed, text="Semilla / UDP")

        if cloud_seed:
            ttk.Button(
                tab_seed,
                text="Abrir Buscador Real de Seed en Colab (Servidores)",
                command=lambda: cloud_seed.abrir_ventana_cloud_seed(tab_seed)
            ).pack(fill=tk.X, pady=(0, 8))

        if utilidades_extra:
            lbl_local = ttk.Label(tab_seed, text="Semilla mundo local: sin detectar")
            lbl_local.pack(anchor=tk.W, pady=(0, 4))

            def _detectar_local():
                seed, msg = utilidades_extra.detectar_semilla_mundo_activo()
                lbl_local.config(text=f"{msg} -> Seed: {seed}" if seed else msg)

            ttk.Button(tab_seed, text="Detectar Seed de Mundo Local (Singleplayer)", command=_detectar_local).pack(fill=tk.X, pady=(0, 10))

            # Distancias y biomas
            frm_est = ttk.LabelFrame(tab_seed, text="Distancias y Biomas desde Coordenadas", padding=6)
            frm_est.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

            fxyz = ttk.Frame(frm_est)
            fxyz.pack(fill=tk.X, pady=(0, 6))
            ttk.Label(fxyz, text="X:").pack(side=tk.LEFT)
            ex = ttk.Entry(fxyz, width=8); ex.insert(0, "0"); ex.pack(side=tk.LEFT, padx=(2, 8))
            ttk.Label(fxyz, text="Z:").pack(side=tk.LEFT)
            ez = ttk.Entry(fxyz, width=8); ez.insert(0, "0"); ez.pack(side=tk.LEFT, padx=(2, 8))

            lst_est = tk.Listbox(frm_est, height=8, bg="#161b22", fg="#e6edf3")
            lst_est.pack(fill=tk.BOTH, expand=True)

            def _calc_est():
                try:
                    px, pz = int(ex.get().strip()), int(ez.get().strip())
                except ValueError:
                    return
                lst_est.delete(0, tk.END)
                for item in utilidades_extra.buscar_estructuras_cercanas(px, pz):
                    lst_est.insert(tk.END, f"{item['nombre']}: ({item['x']}, {item['z']}) -> {item['distancia']} bloques")
                for b in utilidades_extra.estimar_ubicacion_biomas(px, pz):
                    lst_est.insert(tk.END, f"[{b['bioma']}] {b['consejo']}")

            ttk.Button(fxyz, text="Calcular", command=_calc_est).pack(side=tk.LEFT)

            # Monitor UDP
            fudp = ttk.LabelFrame(tab_seed, text="Monitor UDP Holograma (Puerto 25600)", padding=6)
            fudp.pack(fill=tk.X)
            lbl_udp = ttk.Label(fudp, text="Estado: sin probar")
            lbl_udp.pack(anchor=tk.W, pady=(0, 4))
            fub = ttk.Frame(fudp)
            fub.pack(fill=tk.X)
            ttk.Button(fub, text="Probar UDP", command=lambda: lbl_udp.config(text=utilidades_extra.verificar_estado_udp())).pack(side=tk.LEFT, padx=(0, 6))
            ttk.Button(fub, text="Forzar Ocultar Holograma", command=utilidades_extra.forzar_ocultar_holograma).pack(side=tk.LEFT)

    # ----------------------------------------------------------
    # PESTAÑA 3: Yunque Óptimo y Curva de XP
    # ----------------------------------------------------------
    if calculadora_yunque or calculadora_xp or generador_librerias:
        tab_calc = ttk.Frame(nb, padding=10)
        nb.add(tab_calc, text="Yunque / XP")

        if calculadora_xp:
            fxp = ttk.LabelFrame(tab_calc, text="Calculadora de Curva de XP y AFK", padding=6)
            fxp.pack(fill=tk.X, pady=(0, 8))

            row1 = ttk.Frame(fxp)
            row1.pack(fill=tk.X, pady=(0, 4))
            ttk.Label(row1, text="Nivel actual:").pack(side=tk.LEFT)
            e_n1 = ttk.Entry(row1, width=5); e_n1.insert(0, "0"); e_n1.pack(side=tk.LEFT, padx=(2, 8))
            ttk.Label(row1, text="Objetivo:").pack(side=tk.LEFT)
            e_n2 = ttk.Entry(row1, width=5); e_n2.insert(0, "30"); e_n2.pack(side=tk.LEFT, padx=(2, 8))
            ttk.Label(row1, text="XP/min:").pack(side=tk.LEFT)
            e_tasa = ttk.Entry(row1, width=6); e_tasa.insert(0, "500"); e_tasa.pack(side=tk.LEFT, padx=(2, 8))

            lbl_xp = ttk.Label(fxp, text="XP necesaria: -")
            lbl_xp.pack(anchor=tk.W)

            def _calc_xp():
                try:
                    n1, n2, tasa = int(e_n1.get()), int(e_n2.get()), int(e_tasa.get())
                except ValueError:
                    return
                xp = calculadora_xp.calcular_xp_entre_niveles(n1, n2)
                tiempo = calculadora_xp.estimar_tiempo_afk(xp, tasa)
                lbl_xp.config(text=f"Faltan {xp} puntos de XP | Tiempo AFK: {tiempo}")

            ttk.Button(row1, text="Calcular XP", command=_calc_xp).pack(side=tk.LEFT)

        if generador_librerias or calculadora_yunque:
            fyu = ttk.LabelFrame(tab_calc, text="Árbol de Encantamientos (Yunque Óptimo)", padding=6)
            fyu.pack(fill=tk.BOTH, expand=True)

            ttk.Label(fyu, text="Encantamientos separados por coma (ej: proteccion_4, irrompible_3, reparacion):").pack(anchor=tk.W)
            e_enc = ttk.Entry(fyu)
            e_enc.insert(0, "proteccion_4, irrompible_3, reparacion, caida_de_pluma_4")
            e_enc.pack(fill=tk.X, pady=4)

            txt_yu = tk.Text(fyu, height=10, bg="#161b22", fg="#e6edf3", font=("Consolas", 9))
            txt_yu.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

            def _calc_yunque():
                lista = [x.strip() for x in e_enc.get().split(",") if x.strip()]
                if generador_librerias:
                    pasos = generador_librerias.generar_secuencia_combinacion_libros(lista)
                else:
                    pasos = calculadora_yunque.generar_arbol_combinacion(lista)
                txt_yu.delete("1.0", tk.END)
                txt_yu.insert("1.0", "\n".join(pasos))

            ttk.Button(fyu, text="Generar Orden Óptimo", command=_calc_yunque).pack(fill=tk.X)

    # ----------------------------------------------------------
    # PESTAÑA 4: Tareas y Optimizador PC
    # ----------------------------------------------------------
    if gestor_tareas or optimizador_rendimiento:
        tab_extra = ttk.Frame(nb, padding=10)
        nb.add(tab_extra, text="Tareas / PC")

        if gestor_tareas:
            ft = ttk.LabelFrame(tab_extra, text="Lista de Tareas (Survival / /jtodo)", padding=6)
            ft.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

            ft_top = ttk.Frame(ft)
            ft_top.pack(fill=tk.X, pady=(0, 4))
            e_tar = ttk.Entry(ft_top)
            e_tar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

            lst_tar = tk.Listbox(ft, height=8, bg="#161b22", fg="#e6edf3")
            lst_tar.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

            def _refrescar_tareas():
                lst_tar.delete(0, tk.END)
                for t in gestor_tareas.cargar_tareas():
                    marca = "[✔]" if t.get("completada") else "[ ]"
                    lst_tar.insert(tk.END, f"{marca} {t.get('texto', '')}")

            def _add_tar():
                txt = e_tar.get().strip()
                if txt:
                    gestor_tareas.agregar_tarea_desde_minecraft(txt)
                    e_tar.delete(0, tk.END)
                    _refrescar_tareas()

            def _toggle_tar():
                sel = lst_tar.curselection()
                if sel:
                    gestor_tareas.alternar_estado_tarea(sel[0])
                    _refrescar_tareas()

            def _del_tar():
                sel = lst_tar.curselection()
                if sel:
                    gestor_tareas.eliminar_tarea(sel[0])
                    _refrescar_tareas()

            ttk.Button(ft_top, text="+ Añadir", command=_add_tar).pack(side=tk.LEFT)
            ft_bot = ttk.Frame(ft)
            ft_bot.pack(fill=tk.X)
            ttk.Button(ft_bot, text="Marcar ✔", command=_toggle_tar).pack(side=tk.LEFT, padx=(0, 4))
            ttk.Button(ft_bot, text="Eliminar", command=_del_tar).pack(side=tk.LEFT, padx=(0, 4))
            ttk.Button(ft_bot, text="Refrescar", command=_refrescar_tareas).pack(side=tk.RIGHT)
            _refrescar_tareas()

        if optimizador_rendimiento:
            fpc = ttk.LabelFrame(tab_extra, text="Rendimiento y Limpieza .minecraft", padding=6)
            fpc.pack(fill=tk.X)
            lbl_ram = ttk.Label(fpc, text="RAM: -")
            lbl_ram.pack(anchor=tk.W, pady=(0, 4))

            def _ver_ram():
                info = optimizador_rendimiento.obtener_uso_memoria_pc()
                if "error" in info:
                    lbl_ram.config(text=info["error"])
                else:
                    lbl_ram.config(text=f"RAM usada: {info['usado_gb']} GB / {info['total_gb']} GB ({info['porcentaje']}%)")

            def _limpiar_mc():
                msg = optimizador_rendimiento.limpiar_archivos_temporales_minecraft()
                messagebox.showinfo("Limpieza", msg, parent=tab_extra)

            fpb = ttk.Frame(fpc)
            fpb.pack(fill=tk.X)
            ttk.Button(fpb, text="Ver RAM", command=_ver_ram).pack(side=tk.LEFT, padx=(0, 6))
            ttk.Button(fpb, text="Limpiar logs/crashes", command=_limpiar_mc).pack(side=tk.LEFT)
