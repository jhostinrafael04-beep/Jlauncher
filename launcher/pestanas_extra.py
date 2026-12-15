import json
import math
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import cloud_seed
except ImportError:
    cloud_seed = None

try:
    import udp_hub
except ImportError:
    udp_hub = None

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


ENCANTAMIENTOS_POR_PIEZA = {
    "Pico": "eficiencia 5, irrompible 3, fortuna 3 (o toque de seda 1), reparacion 1",
    "Espada": "filo 5, saqueo 3, aspecto igneo 2, empuje 2, filo arrojadizo 3, irrompible 3, reparacion 1",
    "Hacha": "eficiencia 5, filo 5 (o fortuna 3 / toque de seda 1), irrompible 3, reparacion 1",
    "Pala": "eficiencia 5, irrompible 3, fortuna 3 (o toque de seda 1), reparacion 1",
    "Arco": "poder 5, infinidad 1 (o reparacion 1), llama 1, retroceso 2, irrompible 3",
    "Casco": "proteccion 4, respiracion 3, afinidad acuatica 1, irrompible 3, reparacion 1",
    "Pechera": "proteccion 4, irrompible 3, reparacion 1",
    "Pantalones": "proteccion 4, sigilo veloz 3, irrompible 3, reparacion 1",
    "Botas": "proteccion 4, caida de pluma 4, agilidad acuatica 3, irrompible 3, reparacion 1",
}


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
    # PESTAÑA 1: Conversor Schematic -> JSON (+ proyección en capa aparte)
    # ----------------------------------------------------------
    if herramientas_avanzadas and hasattr(herramientas_avanzadas, "convertir_schematic_a_json"):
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

        def _proyectar_conv():
            if not udp_hub or not ultimo_json["data"]:
                messagebox.showwarning("Vacío", "Convierte un .schematic primero.", parent=tab_conv)
                return
            origen = (0, 64, 0)
            if app and hasattr(app, "panel_granjas") and app.panel_granjas.ancla_mundo:
                origen = app.panel_granjas.ancla_mundo
            elif app and getattr(app, "ultima_pos", None):
                origen = app.ultima_pos[:3]

            bloques_udp = [
                {"x": int(x), "y": int(y), "z": int(z), "b": str(t), "d": str(d)}
                for x, y, z, t, d in ultimo_json["data"].get("plano_3d", [])
            ]
            if len(json.dumps(bloques_udp, separators=(",", ":"))) > 60000:
                messagebox.showwarning("Muy grande", "Supera el límite UDP (64 KB). Guárdalo como .json e impórtalo por partes.", parent=tab_conv)
                return
            try:
                udp_hub.enviar_capa("conversor", origen, bloques_udp)
                lbl_conv.config(text=f"✔ Proyectado en capa 'conversor' ({len(bloques_udp)} bloques) en {origen}")
            except Exception as e:
                messagebox.showerror("Error UDP", str(e), parent=tab_conv)

        fb = ttk.Frame(tab_conv)
        fb.pack(fill=tk.X)
        ttk.Button(fb, text="Seleccionar .schematic y Convertir", command=_convertir).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(fb, text="Guardar .json", command=_guardar_en_granjas).pack(side=tk.LEFT, padx=(0, 6))
        if udp_hub:
            ttk.Button(fb, text="Proyectar en 3D", command=_proyectar_conv).pack(side=tk.LEFT, padx=(0, 6))
            ttk.Button(fb, text="Ocultar", command=lambda: udp_hub.ocultar_capa("conversor")).pack(side=tk.RIGHT)

    # ----------------------------------------------------------
    # PESTAÑA 2: Semillas, Estructuras y Diagnóstico UDP
    # ----------------------------------------------------------
    if utilidades_extra or cloud_seed or udp_hub:
        tab_seed = ttk.Frame(nb, padding=10)
        nb.add(tab_seed, text="Semilla / UDP")

        if cloud_seed and hasattr(cloud_seed, "abrir_ventana_cloud_seed"):
            f_auto = ttk.Frame(tab_seed)
            f_auto.pack(fill=tk.X, pady=(0, 8))
            ttk.Button(
                f_auto,
                text="Abrir Buscador Automático de Seed (Servidores)",
                command=lambda: cloud_seed.abrir_ventana_cloud_seed(tab_seed)
            ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
            if hasattr(cloud_seed, "reiniciar_auto"):
                ttk.Button(f_auto, text="Reiniciar Pistas", command=cloud_seed.reiniciar_auto).pack(side=tk.RIGHT)

            lbl_auto = ttk.Label(
                tab_seed,
                text="Auto-Seed: esperando pistas mientras exploras el servidor...",
                foreground="#34d399",
                wraplength=680,
                font=("Segoe UI", 9, "bold")
            )
            lbl_auto.pack(anchor=tk.W, pady=(0, 6))

            if hasattr(cloud_seed, "suscribir_estado"):
                def _refrescar_auto():
                    if not lbl_auto.winfo_exists():
                        return
                    est = cloud_seed.obtener_estado_auto()
                    lbl_auto.config(text=f"Auto-Seed: {est['estado']}")
                cloud_seed.suscribir_estado(lambda: tab_seed.after(0, _refrescar_auto) if tab_seed.winfo_exists() else None)
                _refrescar_auto()

        if utilidades_extra:
            lbl_local = ttk.Label(tab_seed, text="Semilla mundo local: sin detectar")
            lbl_local.pack(anchor=tk.W, pady=(0, 4))

            def _detectar_local():
                seed, msg = utilidades_extra.detectar_semilla_mundo_activo()
                lbl_local.config(text=f"{msg} -> Seed: {seed}" if seed else msg)

            ttk.Button(tab_seed, text="Detectar Seed de Mundo Local (Singleplayer)", command=_detectar_local).pack(fill=tk.X, pady=(0, 10))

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
                if hasattr(utilidades_extra, "estimar_ubicacion_biomas"):
                    for b in utilidades_extra.estimar_ubicacion_biomas(px, pz):
                        lst_est.insert(tk.END, f"[{b['bioma']}] {b['consejo']}")

            ttk.Button(fxyz, text="Calcular", command=_calc_est).pack(side=tk.LEFT)

        # Monitor UDP en vivo (Puerto 25600 <-> 25599)
        fudp = ttk.LabelFrame(tab_seed, text="Monitor UDP Multi-Capa (25600 <-> 25599)", padding=6)
        fudp.pack(fill=tk.X)
        lbl_udp = ttk.Label(fudp, text="Estado: sin probar")
        lbl_udp.pack(anchor=tk.W, pady=(0, 4))
        fub = ttk.Frame(fudp)
        fub.pack(fill=tk.X)

        def _probar_udp():
            if udp_hub:
                lbl_udp.config(text="Probando conexión real con Minecraft...")
                def _ping():
                    res = udp_hub.comprobar_conexion_holograma()
                    txt = f"✔ Conectado: {res['capas']} capas, {res['bloques']} bloques activos" if res["conectado"] else "✖ Sin respuesta (abre Minecraft con el mod)"
                    tab_seed.after(0, lambda: lbl_udp.config(text=txt) if lbl_udp.winfo_exists() else None)
                import threading
                threading.Thread(target=_ping, daemon=True).start()
            elif utilidades_extra:
                lbl_udp.config(text=utilidades_extra.verificar_estado_udp())

        def _ocultar_todo():
            if udp_hub:
                udp_hub.ocultar_capa(None)
                lbl_udp.config(text="Todas las capas ocultadas.")
            elif utilidades_extra:
                utilidades_extra.forzar_ocultar_holograma()

        ttk.Button(fub, text="Probar UDP", command=_probar_udp).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(fub, text="Ocultar Todo", command=_ocultar_todo).pack(side=tk.LEFT, padx=(0, 6))

        if udp_hub:
            var_sobr = tk.BooleanVar(value=True)
            ttk.Checkbutton(
                fub,
                text="Sobrantes en rojo (aire)",
                variable=var_sobr,
                command=lambda: udp_hub.configurar_sobrantes(var_sobr.get())
            ).pack(side=tk.RIGHT)

    # ----------------------------------------------------------
    # PESTAÑA 3: YUNQUE (Libros necesarios + Niveles de XP)
    # ----------------------------------------------------------
    if calculadora_yunque:
        tab_yunque = ttk.Frame(nb, padding=10)
        nb.add(tab_yunque, text="Yunque")

        costes_base = getattr(calculadora_yunque, "COSTE_BASE_ENCANTAMIENTOS", {
            "reparacion": 4, "irrompible_3": 4, "fortuna_3": 4, "eficiencia_5": 4,
            "proteccion_4": 4, "filo_5": 5, "saqueo_3": 4, "poder_5": 4,
            "infinidad": 8, "toque_de_seda": 8,
        })
        libros_sel = []

        f_lib = ttk.LabelFrame(tab_yunque, text="1. Libros para tu Ítem (Orden óptimo y XP total)", padding=6)
        f_lib.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        r_lib = ttk.Frame(f_lib)
        r_lib.pack(fill=tk.X, pady=(0, 4))
        cmb_lib = ttk.Combobox(r_lib, values=sorted(costes_base.keys()), width=20)
        cmb_lib.set("proteccion_4")
        cmb_lib.pack(side=tk.LEFT, padx=(0, 6))

        lbl_libros = ttk.Label(f_lib, text="Libros agregados (0): (ninguno)", wraplength=520)
        lbl_libros.pack(anchor=tk.W, pady=(0, 4))

        txt_yunque = tk.Text(f_lib, height=10, bg="#161b22", fg="#e6edf3", font=("Consolas", 9))
        txt_yunque.pack(fill=tk.BOTH, expand=True, pady=(4, 6))

        def _add_libro():
            nom = cmb_lib.get().strip().lower()
            if not nom or nom in libros_sel:
                return
            libros_sel.append(nom)
            lbl_libros.config(text=f"Libros agregados ({len(libros_sel)}): " + ", ".join(libros_sel))

        def _clear_libros():
            libros_sel.clear()
            lbl_libros.config(text="Libros agregados (0): (ninguno)")
            txt_yunque.delete("1.0", tk.END)

        def _calc_yunque_libros():
            if not libros_sel:
                messagebox.showwarning("Sin libros", "Agrega al menos 1 libro primero.", parent=tab_yunque)
                return
            pasos = calculadora_yunque.generar_arbol_combinacion(libros_sel)
            coste_libros = sum(costes_base.get(x, 4) for x in libros_sel)
            niveles_aprox = coste_libros + max(0, (len(libros_sel) - 1) * 2)
            resumen = [
                f"Total de libros necesarios: {len(libros_sel)}",
                f"Experiencia aproximada en yunque (orden en pares): ~{niveles_aprox} niveles en total",
                ""
            ] + pasos
            txt_yunque.delete("1.0", tk.END)
            txt_yunque.insert("1.0", "\n".join(resumen))

        ttk.Button(r_lib, text="+ Agregar Libro", command=_add_libro).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(r_lib, text="Limpiar", command=_clear_libros).pack(side=tk.LEFT)
        ttk.Button(f_lib, text="Calcular Libros y Experiencia Necesaria", command=_calc_yunque_libros).pack(fill=tk.X)

        f_sim = ttk.LabelFrame(tab_yunque, text="2. Simulador de Combinación Puntual (¿Saldrá 'Demasiado caro'?)", padding=6)
        f_sim.pack(fill=tk.X)

        rs = ttk.Frame(f_sim)
        rs.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(rs, text="Usos Ítem:").pack(side=tk.LEFT)
        e_u1 = ttk.Entry(rs, width=4); e_u1.insert(0, "1"); e_u1.pack(side=tk.LEFT, padx=(2, 8))
        ttk.Label(rs, text="Usos Libro:").pack(side=tk.LEFT)
        e_u2 = ttk.Entry(rs, width=4); e_u2.insert(0, "1"); e_u2.pack(side=tk.LEFT, padx=(2, 8))
        ttk.Label(rs, text="Coste base libro:").pack(side=tk.LEFT)
        e_cb = ttk.Entry(rs, width=4); e_cb.insert(0, "4"); e_cb.pack(side=tk.LEFT, padx=(2, 8))

        lbl_sim = ttk.Label(f_sim, text="Resultado: -", font=("Segoe UI", 9, "bold"))
        lbl_sim.pack(anchor=tk.W)

        def _simular():
            try:
                u1, u2, cb = int(e_u1.get()), int(e_u2.get()), int(e_cb.get())
            except ValueError:
                return
            r = calculadora_yunque.simular_coste_combinacion(u1, u2, cb)
            alerta = "¡DEMASIADO CARO! (40+)" if r["demasiado_caro"] else "Aceptable"
            lbl_sim.config(
                text=f"Necesitas {r['costo_niveles']} niveles | Nuevos usos previos: {r['nuevos_trabajos_previos']} | {alerta}"
            )

        ttk.Button(rs, text="Calcular Coste", command=_simular).pack(side=tk.LEFT)

    # ----------------------------------------------------------
    # PESTAÑA 4: MESA DE ENCANTAMIENTOS Y LIBRERÍAS
    # ----------------------------------------------------------
    tab_mesa = ttk.Frame(nb, padding=10)
    nb.add(tab_mesa, text="Mesa Encant.")

    f_est = ttk.LabelFrame(tab_mesa, text="1. Calculadora de Librerías (Estanterías) para la Mesa", padding=6)
    f_est.pack(fill=tk.X, pady=(0, 8))

    rm = ttk.Frame(f_est)
    rm.pack(fill=tk.X, pady=(0, 4))
    ttk.Label(rm, text="Nivel máximo deseado en mesa (8 - 30):").pack(side=tk.LEFT)
    e_niv_mesa = ttk.Entry(rm, width=5)
    e_niv_mesa.insert(0, "30")
    e_niv_mesa.pack(side=tk.LEFT, padx=(4, 8))

    lbl_res_mesa = ttk.Label(
        f_est,
        text="Nivel 30 -> Necesitas 15 librerías (45 libros, 90 tablones) + 3 de Lapislázuli por encantamiento.",
        wraplength=520,
        font=("Segoe UI", 9, "bold")
    )
    lbl_res_mesa.pack(anchor=tk.W)

    def _calc_librerias():
        try:
            niv = max(8, min(30, int(e_niv_mesa.get().strip())))
        except ValueError:
            messagebox.showerror("Dato inválido", "Ingresa un número entre 8 y 30.", parent=tab_mesa)
            return
        libs = min(15, max(0, math.ceil((niv - 8) / 1.5)))
        libros = libs * 3
        papel = libros * 3
        cuero = libros
        tablones = libs * 6
        lbl_res_mesa.config(
            text=(
                f"Para nivel {niv}: {libs} librerías | Materiales librerías: "
                f"{libros} libros ({papel} papel + {cuero} cuero) y {tablones} tablones. "
                f"Mesa: 4 obsidianas + 2 diamantes + 1 libro."
            )
        )

    ttk.Button(rm, text="Calcular Librerías", command=_calc_librerias).pack(side=tk.LEFT)

    f_guia = ttk.LabelFrame(tab_mesa, text="2. Guía de Encantamientos por Pieza y Distribución 5x5", padding=6)
    f_guia.pack(fill=tk.BOTH, expand=True)

    rg = ttk.Frame(f_guia)
    rg.pack(fill=tk.X, pady=(0, 6))
    ttk.Label(rg, text="Pieza:").pack(side=tk.LEFT)
    cmb_pieza = ttk.Combobox(rg, values=list(ENCANTAMIENTOS_POR_PIEZA.keys()), state="readonly", width=14)
    cmb_pieza.set("Pico")
    cmb_pieza.pack(side=tk.LEFT, padx=(4, 10))

    if generador_librerias:
        ttk.Label(rg, text="Validar nivel:").pack(side=tk.LEFT)
        e_val_nom = ttk.Entry(rg, width=13); e_val_nom.insert(0, "proteccion"); e_val_nom.pack(side=tk.LEFT, padx=(2, 4))
        e_val_n = ttk.Entry(rg, width=3); e_val_n.insert(0, "4"); e_val_n.pack(side=tk.LEFT, padx=(0, 4))

        def _validar_enc():
            try:
                nv = int(e_val_n.get().strip())
            except ValueError:
                return
            ok, msg = generador_librerias.validar_nivel_encantamiento(e_val_nom.get().strip(), nv)
            messagebox.showinfo("Validación", msg, parent=tab_mesa) if ok else messagebox.showwarning("Aviso", msg, parent=tab_mesa)

        ttk.Button(rg, text="Comprobar", command=_validar_enc).pack(side=tk.LEFT)

    txt_mesa = tk.Text(f_guia, height=11, bg="#161b22", fg="#e6edf3", font=("Consolas", 9))
    txt_mesa.pack(fill=tk.BOTH, expand=True)

    def _actualizar_pieza(*_):
        p = cmb_pieza.get()
        ideal = ENCANTAMIENTOS_POR_PIEZA.get(p, "")
        texto = (
            f"Encantamientos recomendados para [{p}]:\n"
            f"  {ideal}\n\n"
            f"Distribución 5x5 para Nivel 30 (15 Librerías):\n"
            f"  L  L  L  L  L\n"
            f"  L  .  .  .  L     L = Librería (1 o 2 de alto)\n"
            f"  L  .  M  .  L     M = Mesa de Encantamientos\n"
            f"  L  .  .  .  L     . = AIRE OBLIGATORIO (sin antorchas ni alfombras)\n"
            f"  L  .  .  .  L\n\n"
            f"Nota: En la mesa solo gastas 1, 2 o 3 niveles de XP + 1-3 de Lapislázuli."
        )
        txt_mesa.delete("1.0", tk.END)
        txt_mesa.insert("1.0", texto)

    cmb_pieza.bind("<<ComboboxSelected>>", _actualizar_pieza)
    _actualizar_pieza()

    # ----------------------------------------------------------
    # PESTAÑA 5: Calculadora de Curva de XP
    # ----------------------------------------------------------
    if calculadora_xp and hasattr(calculadora_xp, "calcular_xp_entre_niveles"):
        tab_xp = ttk.Frame(nb, padding=10)
        nb.add(tab_xp, text="Curva XP")

        fxp = ttk.LabelFrame(tab_xp, text="Calculadora de Curva de XP y Tiempo AFK", padding=8)
        fxp.pack(fill=tk.X, pady=(0, 8))

        row1 = ttk.Frame(fxp)
        row1.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(row1, text="Nivel actual:").pack(side=tk.LEFT)
        e_n1 = ttk.Entry(row1, width=6); e_n1.insert(0, "0"); e_n1.pack(side=tk.LEFT, padx=(4, 10))
        ttk.Label(row1, text="Nivel objetivo:").pack(side=tk.LEFT)
        e_n2 = ttk.Entry(row1, width=6); e_n2.insert(0, "30"); e_n2.pack(side=tk.LEFT, padx=(4, 10))
        ttk.Label(row1, text="XP/min granja:").pack(side=tk.LEFT)
        e_tasa = ttk.Entry(row1, width=7); e_tasa.insert(0, "500"); e_tasa.pack(side=tk.LEFT, padx=(4, 10))

        lbl_xp = ttk.Label(fxp, text="XP necesaria: -", font=("Segoe UI", 10, "bold"))
        lbl_xp.pack(anchor=tk.W, pady=(4, 0))

        def _calc_xp():
            try:
                n1, n2, tasa = int(e_n1.get()), int(e_n2.get()), int(e_tasa.get())
            except ValueError:
                return
            xp = calculadora_xp.calcular_xp_entre_niveles(n1, n2)
            tiempo = calculadora_xp.estimar_tiempo_afk(xp, tasa)
            lbl_xp.config(text=f"Faltan {xp} puntos de XP | Tiempo AFK: {tiempo}")

        ttk.Button(row1, text="Calcular XP", command=_calc_xp).pack(side=tk.LEFT)
        ttk.Label(
            tab_xp,
            text="Referencia rápida: Nivel 0 -> 30 = 1,395 XP | Torre de Mobs: ~400-800 XP/min | Endermans: ~1,500-2,500 XP/min",
            wraplength=520
        ).pack(anchor=tk.W, pady=6)

    # ----------------------------------------------------------
    # PESTAÑA 6: Tareas y Optimizador PC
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
                if not lst_tar.winfo_exists():
                    return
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

            if udp_hub:
                udp_hub.suscribir(
                    "TODO",
                    lambda _: tab_extra.after(0, _refrescar_tareas) if tab_extra.winfo_exists() else None
                )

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
