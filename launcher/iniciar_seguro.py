name: Compilar Launcher y Mod Multiversion

on:
  push:
    branches: [ main, master ]
    paths-ignore:
      - 'estado.json'
      - 'estado.sig'
  schedule:
    - cron: '0 8 * * *'
  workflow_dispatch:
    inputs:
      nueva_version_mc:
        description: 'Versión moderna específica (ej. 26.4). Vacío = 26.3 + última de Mojang.'
        required: false
        default: ''

permissions:
  contents: write
  issues: write

jobs:
  compilar-launcher:
    if: github.event_name != 'schedule'
    name: Compilar JLauncher (Privado con Nuitka)
    runs-on: windows-latest
    steps:
      - name: Descargar codigo
        uses: actions/checkout@v4

      - name: Configurar Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Instalar dependencias, Nuitka y Pillow
        run: |
          pip install -r launcher/requirements.txt
          pip install nuitka zstandard ordered-set pillow

      - name: Convertir logo.png a icono.ico automáticamente
        run: |
          python -c "from PIL import Image; img = Image.open('logo.png'); img.save('icono.ico', format='ICO', sizes=[(256,256), (128,128), (64,64), (32,32), (16,16)])"

      - name: Generar y firmar JLauncher.exe (Privado)
        env:
          MI_TOKEN: ${{ secrets.TOKEN_ACTUALIZADOR }}
          PRIV_B64: ${{ secrets.ED25519_PRIVATE_KEY }}
          CERT_PFX_B64: ${{ secrets.CERT_PFX_B64 }}
          CERT_PASSWORD: ${{ secrets.CERT_PASSWORD }}
        run: |
          if (-not $env:PRIV_B64) { throw "Falta el secret ED25519_PRIVATE_KEY" }

          Set-Content -Path launcher/secret_key.py -Value "TOKEN = '$env:MI_TOKEN'" -Encoding utf8
          @"
          EDICION = 'PRIVADA'
          GITHUB_REPO = 'jhostinrafael04-beep/Jlauncher'
          RELEASE_TAG = 'ultima-compilacion'
          EXE_NOMBRE = 'JLauncher.exe'
          TITULO = 'JLauncher Pro - Minecraft Java'
          "@ | Set-Content -Path launcher/edicion.py -Encoding utf8

          $tp = ""
          if ($env:CERT_PFX_B64 -and $env:CERT_PASSWORD) {
            [IO.File]::WriteAllBytes("cert.pfx", [Convert]::FromBase64String($env:CERT_PFX_B64))
            $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2("cert.pfx", $env:CERT_PASSWORD)
            $tp = $cert.Thumbprint
          }

          $pub = python -c "import base64, os; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat; p = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ['PRIV_B64'])); print(base64.b64encode(p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode())"

          @"
          BUILD_ID = '$env:GITHUB_RUN_NUMBER-$($env:GITHUB_SHA.Substring(0,7))'
          BUILD_NUM = $env:GITHUB_RUN_NUMBER
          CLAVE_PUBLICA_ED25519_B64 = '$pub'
          CERT_THUMBPRINT_ESPERADO = '$tp'
          MODO_ESTRICTO_ONLINE = False
          "@ | Set-Content -Path launcher/build_info.py -Encoding utf8

          python -m nuitka `
            --standalone --onefile --msvc=latest --remove-output `
            --windows-console-mode=disable `
            --enable-plugin=tk-inter `
            --windows-icon-from-ico=icono.ico `
            --include-data-files=icono.ico=icono.ico `
            --output-dir=dist `
            --output-filename=JLauncher.exe `
            launcher/iniciar_seguro.py

          if (Test-Path "cert.pfx") {
            $st = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin\*\x64\signtool.exe" | Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
            if (-not $st) { throw "No se encontró signtool.exe" }
            & $st sign /f cert.pfx /p "$env:CERT_PASSWORD" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 dist\JLauncher.exe
            if ($LASTEXITCODE -ne 0) {
              & $st sign /f cert.pfx /p "$env:CERT_PASSWORD" /fd SHA256 dist\JLauncher.exe
              if ($LASTEXITCODE -ne 0) { throw "Error al firmar JLauncher.exe" }
            }
            Remove-Item cert.pfx -Force
          }

      - name: Publicar JLauncher.exe en Release
        uses: softprops/action-gh-release@v2
        with:
          tag_name: ultima-compilacion
          name: Ultima Compilacion (Launcher + Mods)
          files: dist/JLauncher.exe

  compilar-launcher-amigos:
    if: github.event_name != 'schedule'
    name: Compilar JLauncher-Amigos (Máxima Seguridad)
    runs-on: windows-latest
    steps:
      - name: Descargar codigo
        uses: actions/checkout@v4

      - name: Configurar Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Instalar dependencias, Nuitka y Pillow
        run: |
          pip install -r launcher/requirements.txt
          pip install nuitka zstandard ordered-set pillow

      - name: Convertir logo.png a icono.ico automáticamente
        run: |
          python -c "from PIL import Image; img = Image.open('logo.png'); img.save('icono.ico', format='ICO', sizes=[(256,256), (128,128), (64,64), (32,32), (16,16)])"

      - name: Limpiar módulos privados y compilar JLauncher-Amigos.exe
        env:
          MI_TOKEN_AMIGOS: ${{ secrets.TOKEN_AMIGOS_LECTURA }}
          PRIV_B64: ${{ secrets.ED25519_PRIVATE_KEY }}
          CERT_PFX_B64: ${{ secrets.CERT_PFX_B64 }}
          CERT_PASSWORD: ${{ secrets.CERT_PASSWORD }}
        run: |
          if (-not $env:PRIV_B64) { throw "Falta el secret ED25519_PRIVATE_KEY" }

          # Excluir código privado del binario de Amigos sin alterar el repositorio
          Set-Content -Path launcher/granjas.py -Value "" -Encoding utf8
          Set-Content -Path launcher/pestana_calculadora.py -Value "" -Encoding utf8
          Set-Content -Path launcher/motor_semilla.py -Value "" -Encoding utf8
          @"
          class PanelRadar:
              @staticmethod
              def normalizar_dimension(d):
                  return "Overworld"
              @staticmethod
              def direccion_completa(*a):
                  return ""
          "@ | Set-Content -Path launcher/pestana_radar.py -Encoding utf8

          Set-Content -Path launcher/secret_key.py -Value "TOKEN = '$env:MI_TOKEN_AMIGOS'" -Encoding utf8
          @"
          EDICION = 'AMIGOS'
          GITHUB_REPO = 'jhostinrafael04-beep/JLauncher-Amigos'
          RELEASE_TAG = 'ultima-compilacion'
          EXE_NOMBRE = 'JLauncher-Amigos.exe'
          TITULO = 'JLauncher - Minecraft Java'
          "@ | Set-Content -Path launcher/edicion.py -Encoding utf8

          $tp = ""
          if ($env:CERT_PFX_B64 -and $env:CERT_PASSWORD) {
            [IO.File]::WriteAllBytes("cert.pfx", [Convert]::FromBase64String($env:CERT_PFX_B64))
            $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2("cert.pfx", $env:CERT_PASSWORD)
            $tp = $cert.Thumbprint
          }

          $pub = python -c "import base64, os; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat; p = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ['PRIV_B64'])); print(base64.b64encode(p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode())"

          @"
          BUILD_ID = 'amigos-$env:GITHUB_RUN_NUMBER-$($env:GITHUB_SHA.Substring(0,7))'
          BUILD_NUM = $env:GITHUB_RUN_NUMBER
          CLAVE_PUBLICA_ED25519_B64 = '$pub'
          CERT_THUMBPRINT_ESPERADO = '$tp'
          MODO_ESTRICTO_ONLINE = False
          "@ | Set-Content -Path launcher/build_info.py -Encoding utf8

          python -m nuitka `
            --standalone --onefile --msvc=latest --remove-output `
            --windows-console-mode=disable `
            --enable-plugin=tk-inter `
            --windows-icon-from-ico=icono.ico `
            --include-data-files=icono.ico=icono.ico `
            --output-dir=dist `
            --output-filename=JLauncher-Amigos.exe `
            launcher/iniciar_seguro.py

          if (Test-Path "cert.pfx") {
            $st = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin\*\x64\signtool.exe" | Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
            if (-not $st) { throw "No se encontró signtool.exe" }
            & $st sign /f cert.pfx /p "$env:CERT_PASSWORD" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 dist\JLauncher-Amigos.exe
            if ($LASTEXITCODE -ne 0) {
              & $st sign /f cert.pfx /p "$env:CERT_PASSWORD" /fd SHA256 dist\JLauncher-Amigos.exe
              if ($LASTEXITCODE -ne 0) { throw "Error al firmar JLauncher-Amigos.exe" }
            }
            Remove-Item cert.pfx -Force
          }

          python -c "import base64, hashlib, json, os; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; p = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ['PRIV_B64'])); h = hashlib.sha256(open('dist/JLauncher-Amigos.exe','rb').read()).hexdigest(); m = json.dumps({'archivos': {'JLauncher-Amigos.exe': {'sha256': h}}}, indent=2).encode(); open('manifest.json','wb').write(m); open('manifest.sig','w').write(base64.b64encode(p.sign(m)).decode()); est = open('estado.json','rb').read() if os.path.exists('estado.json') else json.dumps({'activo': True, 'min_build': 1, 'builds_bloqueados': [], 'mensaje': 'OK'}, indent=2).encode(); open('estado.json','wb').write(est); open('estado.sig','w').write(base64.b64encode(p.sign(est)).decode())"

      - name: Publicar JLauncher-Amigos y firmas en su Repo Privado
        uses: softprops/action-gh-release@v2
        with:
          token: ${{ secrets.TOKEN_AMIGOS_SUBIDA }}
          repository: jhostinrafael04-beep/JLauncher-Amigos
          tag_name: ultima-compilacion
          name: JLauncher Amigos
          files: |
            dist/JLauncher-Amigos.exe
            manifest.json
            manifest.sig
            estado.json
            estado.sig

  compilar-mod:
    if: github.event_name != 'schedule'
    name: Compilar Mod Fabric (${{ matrix.mc }})
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        include:
          - mc: "1.18.2"
            yarn: "1.18.2+build.4"
            loader: "0.16.9"
            java: "17"
          - mc: "1.19.4"
            yarn: "1.19.4+build.2"
            loader: "0.16.9"
            java: "17"
          - mc: "1.20.1"
            yarn: "1.20.1+build.10"
            loader: "0.16.9"
            java: "17"
          - mc: "1.20.4"
            yarn: "1.20.4+build.3"
            loader: "0.16.9"
            java: "17"
          - mc: "1.21.1"
            yarn: "1.21.1+build.3"
            loader: "0.16.9"
            java: "21"

    steps:
      - name: Descargar codigo
        uses: actions/checkout@v4

      - name: Configurar Java ${{ matrix.java }}
        uses: actions/setup-java@v4
        with:
          java-version: ${{ matrix.java }}
          distribution: 'temurin'

      - name: Configurar Gradle sin wrapper local
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.11.1'

      - name: Compilar Mod para Minecraft ${{ matrix.mc }}
        working-directory: ./mod-fabric
        run: |
          gradle build \
            -Pminecraft_version=${{ matrix.mc }} \
            -Pyarn_mappings=${{ matrix.yarn }} \
            -Ploader_version=${{ matrix.loader }} \
            -Pjava_release=${{ matrix.java }}

      - name: Publicar Mod .jar en Release
        uses: softprops/action-gh-release@v2
        with:
          tag_name: ultima-compilacion
          name: Ultima Compilacion (Launcher + Mods)
          files: |
            mod-fabric/build/libs/*.jar
            !mod-fabric/build/libs/*-sources.jar

  verificar-version-moderna:
    name: Verificar versiones modernas de Minecraft
    runs-on: ubuntu-latest
    outputs:
      mc_list: ${{ steps.check.outputs.mc_list }}
      loader_version: ${{ steps.check.outputs.loader_version }}
    steps:
      - name: Consultar Mojang, Fabric y Releases
        id: check
        env:
          GH_TOKEN: ${{ github.token }}
          INPUT_MC: ${{ github.event.inputs.nueva_version_mc }}
          EVENTO: ${{ github.event_name }}
          REPO: ${{ github.repository }}
        run: |
          python3 - << 'EOF'
          import json, os, urllib.request

          def get_json(url, headers=None):
              req = urllib.request.Request(url, headers=headers or {"User-Agent": "GitHub-Actions"})
              with urllib.request.urlopen(req, timeout=15) as r:
                  return json.loads(r.read().decode("utf-8"))

          latest_mc = ""
          try:
              manifest = get_json("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")
              cand = manifest.get("latest", {}).get("release", "")
              if cand and cand.split(".")[0].isdigit() and int(cand.split(".")[0]) >= 26:
                  latest_mc = cand
          except Exception:
              pass

          loader_ver = "0.20.1"
          try:
              loaders = get_json("https://meta.fabricmc.net/v2/versions/loader")
              for item in loaders:
                  if item.get("stable"):
                      loader_ver = item["version"]
                      break
          except Exception:
              pass

          input_mc = os.environ.get("INPUT_MC", "").strip()
          evento = os.environ.get("EVENTO", "")

          if input_mc:
              mc_list = [input_mc]
          elif evento == "schedule":
              mc_list = []
              if latest_mc:
                  try:
                      rel = get_json(
                          f"https://api.github.com/repos/{os.environ['REPO']}/releases/tags/ultima-compilacion",
                          headers={
                              "User-Agent": "GitHub-Actions",
                              "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                              "Accept": "application/vnd.github+json"
                          }
                      )
                      assets = [a.get("name", "") for a in rel.get("assets", [])]
                      if not any(f"-mc{latest_mc}.jar" in name for name in assets):
                          mc_list = [latest_mc]
                  except Exception:
                      mc_list = [latest_mc]
          else:
              mc_list = ["26.3"]
              if latest_mc and latest_mc not in mc_list:
                  mc_list.append(latest_mc)

          with open(os.environ["GITHUB_OUTPUT"], "a") as out:
              out.write(f"mc_list={json.dumps(mc_list)}\n")
              out.write(f"loader_version={loader_ver}\n")
          print(f"Lista MC: {mc_list} | Loader: {loader_ver}")
          EOF

  compilar-mod-moderno:
    needs: verificar-version-moderna
    if: needs.verificar-version-moderna.outputs.mc_list != '[]'
    name: Compilar Mod Moderno (${{ matrix.mc }})
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        mc: ${{ fromJson(needs.verificar-version-moderna.outputs.mc_list) }}

    steps:
      - name: Descargar codigo
        uses: actions/checkout@v4

      - name: Configurar Java 25
        uses: actions/setup-java@v4
        with:
          java-version: '25'
          distribution: 'temurin'

      - name: Configurar Gradle 9.8.0
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '9.8.0'

      - name: Compilar Mod para Minecraft ${{ matrix.mc }}
        working-directory: ./mod-fabric-moderno
        run: |
          set -o pipefail
          gradle build --no-daemon \
            -Pminecraft_version=${{ matrix.mc }} \
            -Ploader_version=${{ needs.verificar-version-moderna.outputs.loader_version }} \
            2>&1 | tee ../build_moderno.log

      - name: Publicar Mod Moderno en Release
        uses: softprops/action-gh-release@v2
        with:
          tag_name: ultima-compilacion
          name: Ultima Compilacion (Launcher + Mods)
          files: |
            mod-fabric-moderno/build/libs/*.jar
            !mod-fabric-moderno/build/libs/*-sources.jar

  compilar-mod-forge:
    if: github.event_name != 'schedule'
    name: Compilar Mod Forge (1.20.1)
    runs-on: ubuntu-latest
    steps:
      - name: Descargar codigo
        uses: actions/checkout@v4

      - name: Configurar Java 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'

      - name: Configurar Gradle 8.8
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.8'

      - name: Compilar Mod Forge 1.20.1
        working-directory: ./mod-forge
        run: gradle build --no-daemon

      - name: Publicar Mod Forge en Release
        uses: softprops/action-gh-release@v2
        with:
          tag_name: ultima-compilacion
          name: Ultima Compilacion (Launcher + Mods)
          files: |
            mod-forge/build/libs/*.jar
            !mod-forge/build/libs/*-sources.jar

  compilar-vanilla-agent:
    if: github.event_name != 'schedule'
    name: Compilar Agente Radar Vanilla
    runs-on: ubuntu-latest
    steps:
      - name: Descargar codigo
        uses: actions/checkout@v4

      - name: Configurar Java 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'

      - name: Configurar Gradle 8.8
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.8'

      - name: Compilar Agente Vanilla
        working-directory: ./vanilla-agent
        run: gradle build --no-daemon

      - name: Publicar Agente Vanilla en Release
        uses: softprops/action-gh-release@v2
        with:
          tag_name: ultima-compilacion
          name: Ultima Compilacion (Launcher + Mods)
          files: vanilla-agent/build/libs/vanilla-radar-agent.jar

  firmar-manifiesto:
    needs: [compilar-launcher, compilar-mod, compilar-mod-moderno, compilar-mod-forge, compilar-vanilla-agent]
    if: ${{ !cancelled() && (needs.compilar-launcher.result == 'success' || needs.compilar-mod.result == 'success' || needs.compilar-mod-moderno.result == 'success' || needs.compilar-mod-forge.result == 'success' || needs.compilar-vanilla-agent.result == 'success') }}
    name: Firmar manifest.json y estado.json
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install cryptography

      - name: Calcular SHA-256 del Release y firmar
        env:
          GH_TOKEN: ${{ github.token }}
          PRIV_B64: ${{ secrets.ED25519_PRIVATE_KEY }}
        run: |
          mkdir -p rel_assets
          gh release download ultima-compilacion -D rel_assets --clobber
          python3 - << 'EOF'
          import base64, hashlib, json, os
          from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

          priv = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ["PRIV_B64"]))
          archivos = {}
          for nombre in sorted(os.listdir("rel_assets")):
              if nombre in ("manifest.json", "manifest.sig", "estado.json", "estado.sig"):
                  continue
              ruta = os.path.join("rel_assets", nombre)
              if os.path.isfile(ruta):
                  h = hashlib.sha256()
                  with open(ruta, "rb") as f:
                      for b in iter(lambda: f.read(65536), b""):
                          h.update(b)
                  archivos[nombre] = {"sha256": h.hexdigest()}

          man_bytes = json.dumps({"archivos": archivos}, indent=2).encode("utf-8")
          open("manifest.json", "wb").write(man_bytes)
          open("manifest.sig", "w").write(base64.b64encode(priv.sign(man_bytes)).decode())

          if os.path.exists("estado.json"):
              est_bytes = open("estado.json", "rb").read()
          else:
              est_bytes = json.dumps({"activo": True, "min_build": 1, "builds_bloqueados": [], "mensaje": "OK"}, indent=2).encode("utf-8")
              open("estado.json", "wb").write(est_bytes)
          open("estado.sig", "w").write(base64.b64encode(priv.sign(est_bytes)).decode())
          EOF
          gh release upload ultima-compilacion manifest.json manifest.sig estado.json estado.sig --clobber
