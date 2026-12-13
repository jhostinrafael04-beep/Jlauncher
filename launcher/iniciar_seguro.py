import base64
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

# Compatibilidad Nuitka --onefile (Nuitka usa __compiled__ en lugar de sys.frozen)
if "__compiled__" in globals() and not getattr(sys, "frozen", False):
    sys.frozen = True
    sys._MEIPASS = os.path.dirname(os.path.abspath(__file__))
    cand = os.environ.get("NUITKA_ONEFILE_BINARY") or sys.argv[0]
    if not os.path.isfile(cand):
        cand = shutil.which(cand) or os.path.abspath(cand)
    cand = os.path.abspath(cand)
    if not os.path.isfile(cand) and os.path.isfile(cand + ".exe"):
        cand += ".exe"
    if os.path.isfile(cand) and cand.lower().endswith(".exe"):
        sys.executable = cand

import seguridad
import updater
import launcher_java

try:
    import cloud_seed
except ImportError:
    cloud_seed = None


def _error_fatal(mensaje: str):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Acceso bloqueado", mensaje)
    root.destroy()
    sys.exit(1)


def _normalizar_granja(g: dict) -> dict:
    g.setdefault("categoria", "Personalizadas")
    g.setdefault("min_ver", "1.14")
    g.setdefault("max_ver", None)
    g.setdefault("eficiencia", "Variable")
    g.setdefault("dificultad", "Media")
    g.setdefault("ubicacion", "Overworld")
    g.setdefault("nota_version", "")
    g.setdefault("materiales", [])
    g.setdefault("pasos", [])
    g.setdefault("plano_3d", [])
    return g


def _carpeta_granjas() -> str:
    carpeta = os.path.join(updater._directorio_juego(), "granjas")
    os.makedirs(carpeta, exist_ok=True)
    return carpeta


def _ruta_token_escritura() -> str:
    return os.path.join(updater._directorio_juego(), "github_write.dat")


def _leer_token_escritura():
    ruta = _ruta_token_escritura()
    if os.path.exists(ruta):
        try:
            with open(ruta, "rb") as f:
                return seguridad._dpapi_desproteger(f.read()).decode("utf-8").strip()
        except Exception:
            pass
    return updater.obtener_token() if hasattr(updater, "obtener_token") else None


def _guardar_token_escritura(token: str):
    os.makedirs(updater._directorio_juego(), exist_ok=True)
    with open(_ruta_token_escritura(), "wb") as f:
        f.write(seguridad._dpapi_proteger(token.strip().encode("utf-8")))


def _borrar_token_escritura():
    ruta = _ruta_token_escritura()
    if os.path.exists(ruta):
        try:
            os.remove(ruta)
        except Exception:
            pass


def _agregar_o_reemplazar_granja_en_memoria(granjas_mod, g: dict):
    _normalizar_granja(g)
    for i, ex in enumerate(granjas_mod.GRANJAS_EFICIENTES):
        if ex.get("id") == g.get("id"):
            granjas_mod.GRANJAS_EFICIENTES[i] = g
            return
    granjas_mod.GRANJAS_EFICIENTES.append(g)


def _cargar_granjas_externas():
    import granjas
    if not hasattr(granjas, "GRANJAS_EFICIENTES"):
        return
    carpeta = _carpeta_granjas()
    for archivo in sorted(os.listdir(carpeta)):
        if not archivo.lower().endswith(".json"):
            continue
        try:
            with open(os.path.join(carpeta, archivo), "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data if isinstance(data, list) else [data]
            for g in items:
                if isinstance(g, dict) and g.get("id") and g.get("nombre"):
                    _agregar_o_reemplazar_granja_en_memoria(granjas, g)
        except Exception:
            continue


def _subir_granja_a_github(granja_dict: dict, token: str):
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(granja_dict["id"]))
    url = f"https://api.github.com/repos/{seguridad.GITHUB_REPO}/contents/granjas/{safe_id}.json"
    headers = {
        "User-Agent": "JLauncher/4.1",
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }

    sha_existente = None
    try:
        req_get = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req_get, timeout=15) as resp:
            info = json.loads(resp.read().decode("utf-8"))
            sha_existente = info.get("sha")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise

    contenido = json.dumps(granja_dict, indent=2, ensure_ascii=False).encode("utf-8")
    cuerpo = {
        "message": f"Agregar/actualizar granja {safe_id}.json desde JLauncher",
        "content": base64.b64encode(contenido).decode("ascii"),
    }
    if sha_existente:
        cuerpo["sha"] = sha_existente

    headers_put = dict(headers)
    headers_put["Content-Type"] = "application/json"
    req_put = urllib.request.Request(
        url, data=json.dumps(cuerpo).encode("utf-8"), headers=headers_put, method="PUT"
    )
    with urllib.request.urlopen(req_put, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _sincronizar_granjas_remotas(app, ventana, token):
    import granjas
    if not hasattr(granjas, "GRANJAS_EFICIENTES"):
        return

    def _worker():
        url_dir = f"https://api.github.com/repos/{seguridad.GITHUB_REPO}/contents/granjas"
        headers = {"User-Agent": "JLauncher/4.1", "Accept": "application/vnd.github+json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            req = urllib.request.Request(url_dir, headers=headers)
            with urllib.request.urlopen(req, timeout=12) as resp:
                lista = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return

        if not isinstance(lista, list):
            return

        carpeta = _carpeta_granjas()
        nuevas = []
        for item in lista:
            nombre = item.get("name", "")
            if not nombre.lower().endswith(".json") or not item.get("url"):
                continue
            try:
                h_raw = {"User-Agent": "JLauncher/4.1", "Accept": "application/vnd.github.raw+json"}
                if token:
                    h_raw["Authorization"] = f"Bearer {token}"
                req_f = urllib.request.Request(item["url"], headers=h_raw)
                with urllib.request.urlopen(req_f, timeout=15) as rf:
                    raw_bytes = rf.read()
                data = json.loads(raw_bytes.decode("utf-8"))
                with open(os.path.join(carpeta, nombre), "wb") as out:
                    out.write(raw_bytes)
                for g in (data if isinstance(data, list) else [data]):
                    if isinstance(g, dict) and g.get("id") and g.get("nombre"):
                        nuevas.append(g)
            except Exception:
                continue

        if nuevas:
            def _refrescar_ui():
                for g in nuevas:
                    _agregar_o_reemplazar_granja_en_memoria(granjas, g)
                if hasattr(app, "panel_granjas"):
                    pg = app.panel_granjas
                    cats = ["Todas"] + sorted({x["categoria"] for x in granjas.GRANJAS_EFICIENTES})
                    pg.combo_cat.config(values=cats)
                    pg.aplicar_filtros()
            ventana.after(0, _refrescar_ui)

    threading.Thread(target=_worker, daemon=True).start()


def _activar_importador_en_pestana():
    import granjas
    if not hasattr(granjas, "PanelGranjas"):
        return

    construir_orig = granjas.PanelGranjas._construir_ui

    def construir_con_importador(self):
        construir_orig(self)

        barra = ttk.Frame(self.parent)
        barra.pack(fill=tk.X, pady=(0, 6), before=self.sub_nb)

        def _guardar_y_refrescar(data):
            items = data if isinstance(data, list) else [data]
            carpeta = _carpeta_granjas()
            ultimo_id = None

            for g in items:
                if not isinstance(g, dict) or not g.get("id") or not g.get("nombre"):
                    raise ValueError("El JSON debe tener al menos 'id' y 'nombre'.")
                _normalizar_granja(g)
                safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(g["id"]))
                with open(os.path.join(carpeta, f"{safe_id}.json"), "w", encoding="utf-8") as f:
                    json.dump(g, f, indent=2, ensure_ascii=False)
                _agregar_o_reemplazar_granja_en_memoria(granjas, g)
                ultimo_id = g["id"]

            cats = ["Todas"] + sorted({x["categoria"] for x in granjas.GRANJAS_EFICIENTES})
            self.combo_cat.config(values=cats)
            self.combo_cat.set("Todas")
            self.aplicar_filtros()

            if ultimo_id:
                for idx, (g_item, _) in enumerate(self.granjas_filtradas):
                    if g_item.get("id") == ultimo_id:
                        self.combo_granja.current(idx)
                        self.al_seleccionar_granja()
                        break

        def _importar_archivo():
            ruta = filedialog.askopenfilename(
                title="Importar granja (.json)",
                filetypes=[("Archivo de Granja JSON", "*.json")]
            )
            if not ruta:
                return
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    data = json.load(f)
                _guardar_y_refrescar(data)
                messagebox.showinfo("Granja importada", "Granja guardada y cargada en la lista.", parent=self.parent)
            except Exception as e:
                messagebox.showerror("JSON inválido", f"No se pudo importar:\n{e}", parent=self.parent)

        def _pegar_json():
            win = tk.Toplevel(self.parent)
            win.title("Pegar JSON de Granja")
            win.configure(bg=granjas.BG_CARD)
            win.geometry("480x380")
            win.minsize(420, 300)
            win.transient(self.parent)
            win.grab_set()

            frame = ttk.Frame(win, padding=10)
            frame.pack(fill=tk.BOTH, expand=True)
            ttk.Label(frame, text="Pega aquí el JSON de la granja:").pack(anchor=tk.W, pady=(0, 4))

            def _confirmar():
                raw = txt.get("1.0", tk.END).strip()
                if not raw:
                    return
                try:
                    data = json.loads(raw)
                    _guardar_y_refrescar(data)
                    win.destroy()
                    messagebox.showinfo("Granja guardada", "La granja se agregó correctamente.", parent=self.parent)
                except Exception as e:
                    messagebox.showerror("Error en JSON", f"Revisa el formato JSON:\n{e}", parent=win)

            ttk.Button(frame, text="Guardar e Importar", style="Accent.TButton", command=_confirmar).pack(
                side=tk.BOTTOM, fill=tk.X, pady=(8, 0)
            )

            cont_txt = ttk.Frame(frame)
            cont_txt.pack(fill=tk.BOTH, expand=True)
            scroll = ttk.Scrollbar(cont_txt, orient=tk.VERTICAL)
            txt = tk.Text(
                cont_txt, height=14, wrap=tk.WORD, bg=granjas.BG_INPUT, fg=granjas.FG_TEXT,
                insertbackground=granjas.FG_TEXT, font=("Consolas", 9),
                relief=tk.FLAT, highlightthickness=1, highlightbackground=granjas.BORDER,
                yscrollcommand=scroll.set
            )
            scroll.config(command=txt.yview)
            txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def _subir_actual_github():
            if not self.granja_actual:
                return
            granja_copia = dict(self.granja_actual)
            token_esc = _leer_token_escritura()

            def _pedir_token_y_reintentar():
                nuevo = simpledialog.askstring(
                    "Token de escritura GitHub",
                    f"Ingresa un token de GitHub con permiso 'Contents: Read and write'\npara {seguridad.GITHUB_REPO} (se guardará cifrado solo en este PC):",
                    show="*",
                    parent=self.parent
                )
                if nuevo and nuevo.strip():
                    threading.Thread(target=_worker_subida, args=(nuevo.strip(), False, True), daemon=True).start()

            def _worker_subida(tok, permitir_prompt=True, guardar_si_ok=False):
                if not tok:
                    if permitir_prompt:
                        self.parent.after(0, _pedir_token_y_reintentar)
                    return
                try:
                    _subir_granja_a_github(granja_copia, tok)
                    if guardar_si_ok:
                        _guardar_token_escritura(tok)
                    self.parent.after(0, lambda: messagebox.showinfo(
                        "Subida a GitHub",
                        f"La granja '{granja_copia['nombre']}' se guardó en GitHub (granjas/).",
                        parent=self.parent
                    ))
                except urllib.error.HTTPError as e:
                    if e.code in (401, 403, 404):
                        _borrar_token_escritura()
                        if permitir_prompt:
                            self.parent.after(0, _pedir_token_y_reintentar)
                            return
                    self.parent.after(0, lambda err=e: messagebox.showerror("Error GitHub", f"HTTP {err.code}: {err.reason}", parent=self.parent))
                except Exception as e:
                    self.parent.after(0, lambda err=e: messagebox.showerror("Error al subir", str(err), parent=self.parent))

            threading.Thread(target=_worker_subida, args=(token_esc, True, False), daemon=True).start()

        def _quitar_custom():
            if not self.granja_actual:
                return
            gid = self.granja_actual.get("id", "")
            safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
            ruta_arch = os.path.join(_carpeta_granjas(), f"{safe_id}.json")
            if not os.path.exists(ruta_arch):
                messagebox.showinfo("Granja integrada", "Solo puedes eliminar granjas que hayas importado.", parent=self.parent)
                return
            if not messagebox.askyesno("Eliminar granja", f"¿Quitar '{self.granja_actual['nombre']}' de este equipo?", parent=self.parent):
                return
            os.remove(ruta_arch)
            granjas.GRANJAS_EFICIENTES[:] = [g for g in granjas.GRANJAS_EFICIENTES if g.get("id") != gid]
            cats = ["Todas"] + sorted({x["categoria"] for x in granjas.GRANJAS_EFICIENTES})
            self.combo_cat.config(values=cats)
            self.combo_cat.set("Todas")
            self.aplicar_filtros()

        ttk.Button(barra, text="+ .json", command=_importar_archivo).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(barra, text="Pegar JSON", command=_pegar_json).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(barra, text="Subir GitHub", command=_subir_actual_github).pack(side=tk.LEFT, padx=(0, 4))
        if cloud_seed:
            ttk.Button(
                barra,
                text="Seed Colab",
                command=lambda: cloud_seed.abrir_ventana_cloud_seed(self.parent)
            ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(barra, text="Quitar", command=_quitar_custom).pack(side=tk.RIGHT)

    granjas.PanelGranjas._construir_ui = construir_con_importador


def _maximizar_privado(ventana, app):
    if not getattr(launcher_java, "ES_PRIVADA", False):
        return
    ventana.resizable(True, True)
    ventana.minsize(880, 600)
    ventana.update_idletasks()
    try:
        ventana.state("zoomed")
    except Exception:
        ventana.geometry(f"{ventana.winfo_screenwidth()}x{ventana.winfo_screenheight()}+0+0")

    # Respaldo por si Windows ignora state("zoomed") antes del primer pintado
    ventana.after(60, lambda: ventana.state("zoomed") if ventana.state() != "zoomed" and not app.modo_mini else None)

    estado_fs = {"full": False}
    def _toggle_fs(event=None):
        estado_fs["full"] = not estado_fs["full"]
        ventana.attributes("-fullscreen", estado_fs["full"])
        if not estado_fs["full"]:
            try:
                ventana.state("zoomed")
            except Exception:
                pass
    ventana.bind("<F11>", _toggle_fs)

    if hasattr(app, "panel_granjas"):
        ultimo_tam = [0, 0]
        def _al_redimensionar(event):
            if (event.width, event.height) != (ultimo_tam[0], ultimo_tam[1]):
                ultimo_tam[0], ultimo_tam[1] = event.width, event.height
                ventana.after_idle(app.panel_granjas.dibujar_plano)
        app.panel_granjas.canvas_plano.bind("<Configure>", _al_redimensionar, add="+")
        ventana.after(150, app.panel_granjas.dibujar_plano)


def main():
    # 1. Integridad local del .exe (siempre, con o sin internet)
    try:
        seguridad.verificar_integridad_exe()
    except seguridad.SecurityError as e:
        _error_fatal(f"Integridad del ejecutable comprometida:\n{e}")

    token = updater.obtener_token() if hasattr(updater, "obtener_token") else None

    # 2. Primera vez exige internet; siguientes veces permite offline si el sello DPAPI es válido
    try:
        verificado_online = seguridad.verificar_clave_o_offline(updater, token=token)
    except seguridad.SecurityError as e:
        _error_fatal(str(e))

    estado_sesion = {"online": verificado_online}

    # 3. Actualizador seguro sin tocar updater.py
    updater.iniciar_actualizacion = lambda app: seguridad.ejecutar_actualizacion_segura(app, updater)

    # 4. Revalidar antes de pulsar JUGAR
    jugar_orig = launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego

    def iniciar_proceso_seguro(self):
        try:
            seguridad.verificar_integridad_exe()
            estado_sesion["online"] = seguridad.verificar_clave_o_offline(updater, token=token)
        except seguridad.SecurityError as e:
            self.boton_jugar.config(state=tk.DISABLED)
            messagebox.showerror("Launcher bloqueado", str(e), parent=self.root)
            return
        return jugar_orig(self)

    launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego = iniciar_proceso_seguro

    # 5. Validar mixray-*.jar descargado contra manifest.sig
    mixray_orig = launcher_java.MiMinecraftLauncherJava.sincronizar_mixray_desde_release

    def mixray_seguro(self, dir_instancia, version_base, cargador="Fabric"):
        mixray_orig(self, dir_instancia, version_base, cargador)
        carpeta = os.path.join(dir_instancia, "mods", version_base)
        if os.path.isdir(carpeta):
            for f in os.listdir(carpeta):
                if f.startswith("mixray-") and f.endswith(".jar"):
                    seguridad.verificar_manifest_y_sha256(os.path.join(carpeta, f), f, token=token)

    launcher_java.MiMinecraftLauncherJava.sincronizar_mixray_desde_release = mixray_seguro

    # 6. Compatibilidad de Mini-Radar con pantalla maximizada en edición privada
    if getattr(launcher_java, "ES_PRIVADA", False):
        mini_orig = launcher_java.MiMinecraftLauncherJava.alternar_mini_radar

        def _mini_compatible(self):
            if not self.modo_mini:
                try:
                    self._era_zoomed = (self.root.state() == "zoomed")
                except Exception:
                    self._era_zoomed = False
                self.root.attributes("-fullscreen", False)
                self.root.minsize(280, 140)
                try:
                    self.root.state("normal")
                except Exception:
                    pass
                mini_orig(self)
            else:
                mini_orig(self)
                self.root.minsize(880, 600)
                if getattr(self, "_era_zoomed", True):
                    try:
                        self.root.state("zoomed")
                    except Exception:
                        pass
                if hasattr(self, "panel_granjas"):
                    self.root.after(120, self.panel_granjas.dibujar_plano)

        launcher_java.MiMinecraftLauncherJava.alternar_mini_radar = _mini_compatible

    # 7. Cargar granjas locales y añadir botones en pestaña Granjas
    _cargar_granjas_externas()
    _activar_importador_en_pestana()

    ventana = tk.Tk()
    app = launcher_java.MiMinecraftLauncherJava(ventana)
    _maximizar_privado(ventana, app)

    # 8. Descargar en segundo plano las granjas guardadas en GitHub (carpeta granjas/)
    _sincronizar_granjas_remotas(app, ventana, token)

    # 9. Si abrió offline, vigilar en segundo plano por si vuelve el internet y verificar con GitHub
    if not estado_sesion["online"]:
        app.actualizar_estado("Modo sin conexión (Solo un jugador)")

        def _vigilar_reconexion():
            while not estado_sesion["online"]:
                time.sleep(20)
                try:
                    if seguridad.verificar_clave_o_offline(updater, token=token):
                        estado_sesion["online"] = True
                        ventana.after(0, lambda: app.actualizar_estado("Licencia verificada en línea"))
                        break
                except seguridad.SecurityError as err:
                    def _bloquear(msg=str(err)):
                        app.boton_jugar.config(state=tk.DISABLED)
                        messagebox.showerror("Launcher bloqueado", msg, parent=ventana)
                        ventana.destroy()
                    ventana.after(0, _bloquear)
                    break

        threading.Thread(target=_vigilar_reconexion, daemon=True).start()

    ventana.mainloop()


if __name__ == "__main__":
    main()
