# JLauncher

Lanzador personalizado para **Minecraft Java Edition** con soporte multiversión, gestión de instancias aisladas, skins locales, waypoints, gestor de mods en Modrinth y módulos nativos para Fabric, Forge y Vanilla.

## Estructura del repositorio

| Carpeta | Descripción |
| :--- | :--- |
| `launcher/` | Aplicación principal en Python/Tkinter (`iniciar_seguro.py`, `launcher_java.py`, gestor de mods, skins, waypoints, backups y verificación criptográfica). |
| `mod-fabric/` | Mod complementario para Fabric (Minecraft 1.18.2 – 1.21.1). |
| `mod-fabric-moderno/` | Mod complementario para versiones modernas de Fabric (26.x+). |
| `mod-forge/` | Mod complementario para Forge (Minecraft 1.20.1). |
| `vanilla-agent/` | Agente Java (`-javaagent`) para soporte en clientes Vanilla. |
| `.github/workflows/` | Pipelines de compilación con Nuitka, Gradle, firma Authenticode y manifiestos Ed25519. |

## Requisitos para desarrollo local

* **Python 3.11+**
* **Java 17 / 21 / 25** (según la versión de Minecraft o módulo a compilar)
* **Gradle** (para compilar los mods y el agente)

Instalación de dependencias del launcher:

```bash
pip install -r launcher/requirements.txt
```

Ejecución en modo desarrollo:

```bash
python launcher/iniciar_seguro.py
```

## Compilación y control remoto

* Las compilaciones oficiales se generan automáticamente mediante **GitHub Actions** (`.github/workflows/compilar_todo.yml`) usando **Nuitka** y firma digital.
* El estado de acceso remoto se gestiona desde `estado.json`, firmado automáticamente con **Ed25519** por `.github/workflows/firmar_estado.yml`.
