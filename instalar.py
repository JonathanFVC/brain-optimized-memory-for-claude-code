"""Instalador de la memoria local para Claude Code. Lo corre TU Claude siguiendo 00-LEEME-PRIMERO_READ-ME-FIRST.md.
- Sin red y sin sudo. Por defecto SOLO muestra el plan; con --aplicar lo ejecuta.
- Nunca reemplaza un archivo tuyo: si ya existe, deja un respaldo «.bak-<fecha>» y mezcla.
- Se puede correr varias veces: lo que ya está, no se repite.
- Si ya estaba instalada una versión anterior, la actualiza y migra lo que cambió de nombre (registro, hook, bloque de CLAUDE.md), con respaldo.
- Conserva tus conversaciones: sube `cleanupPeriodDays` (Claude Code borra a los 30 días por defecto); se salta con --sin-retencion.
- Los modelos (niveles profundo y máximo, ≈ 2 GB) NO se descargan aquí: al final dice el comando, que se corre con tu confirmación.
- Primero DESCUBRE dónde están tus conversaciones y tu contexto (proyectos, sesiones «Local» de la app sin carpeta, carpeta personal,
  ~/.config/claude o CLAUDE_CONFIG_DIR) y recomienda dónde instalar; sin --proyecto ni --global solo muestra eso.
- Indexa TODAS tus conversaciones (fuentes en ~/.memoria-local/fuentes.txt); --fuentes proyecto deja solo las de la carpeta.
Uso: python3.12 instalar.py [--proyecto RUTA | --global] [--fuentes todas|proyecto] [--nivel ultraligero|profundo|maximo] [--aplicar] [--sin-retencion] [--memorias-ejemplo]
Installer for the local memory for Claude Code: plan by default, --aplicar to apply; no network, backups for existing files."""
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parent; PY = sys.executable; HOY = f"{datetime.datetime.now():%Y%m%d-%H%M%S}"
MARCA_INI, MARCA_FIN = "<!-- memoria-local: inicio -->", "<!-- memoria-local: fin -->"
SKILLS = ("buscar-conversaciones", "trazabilidad", "actualizar-directivas", "ajustar-enrutador")
VIEJO = re.compile(r"--marca\b|marcas_pendientes|uso_enrutador_marcas")  # nombres de antes de 2026-12-15, cuando «marca» pasó a llamarse «etiqueta»
ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__.splitlines()[0])
ap.add_argument("--proyecto"); ap.add_argument("--global", dest="glob", action="store_true", help="sin carpeta fija: buscador, skill, CLAUDE.md y hook a nivel de usuario");
ap.add_argument("--fuentes", default="todas", choices=["todas", "proyecto"]);
ap.add_argument("--lugar", action="append", default=[], help="lugar que el usuario agrega al mapa"); ap.add_argument("--sin-lugar", action="append", default=[], help="lugar que el usuario excluye del mapa"); ap.add_argument("--nivel", default="ultraligero", choices=["ultraligero", "profundo", "maximo"])
ap.add_argument("--aplicar", action="store_true"); ap.add_argument("--sin-retencion", action="store_true"); ap.add_argument("--memorias-ejemplo", action="store_true")
a = ap.parse_args(); plan, hechos, respaldos, avisos = [], [], [], []
sys.path[:0] = [str(REPO / "scripts/instalador"), str(REPO / "scripts/buscador")]; import ajustar_retencion as AR, descubrir_contexto as DC
D = DC.descubrir(DC._cargar("lugares-cache.json")); ML = Path(os.environ.get("BUSCADOR_HOME") or Path.home() / ".memoria-local"); CC = AR.base()
if a.proyecto and a.glob: print("🔴 Elige uno: --proyecto RUTA o --global."); sys.exit(2)
if not a.proyecto and not a.glob:
    DC.imprimir(D); rc = D["recomendacion"]
    print("\nPara ver el plan: " + ("--global" if rc["donde"] == "global" else f'--proyecto "{rc["proyecto"]}"') + " (o la otra opción, si el usuario lo prefiere). No se cambió nada."); sys.exit(0)
G = a.glob; P = (ML / "brain") if G else Path(a.proyecto).expanduser().resolve()
def accion(texto, fn=None):
    plan.append(texto)
    if a.aplicar and fn: fn(); hechos.append(texto)
def respaldar(p):
    b = p.with_name(f"{p.name}.bak-{HOY}")
    (shutil.copytree if p.is_dir() else shutil.copy2)(p, b); respaldos.append(str(b))
def copiar_dir(src, dst):
    def fn():
        if dst.exists() and _difiere(src, dst): respaldar(dst)
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return fn
def _difiere(src, dst):  # en Python puro: Windows y algunas imágenes de Linux no traen el comando diff
    import filecmp
    def dif(c):
        if [x for x in c.left_only + c.right_only if x != "__pycache__"] or c.funny_files: return True
        _, mal, raros = filecmp.cmpfiles(c.left, c.right, c.common_files, shallow=False)
        return bool(mal or raros) or any(dif(s) for n, s in c.subdirs.items() if n != "__pycache__")
    return not Path(dst).exists() or dif(filecmp.dircmp(src, dst, ignore=["__pycache__"]))
WIN = os.name == "nt" or os.environ.get("MEMORIA_LOCAL_SIMULAR") == "windows"  # la simulación solo cambia el formato de los hooks (para probarlo desde Mac o Linux)
def correr(*args, cwd=None, env_extra=None):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(P), **(env_extra or {})); args = [str(x) for x in args]
    if os.name == "nt" and args[:2] == [PY, "-I"]: args[2:2] = ["-X", "utf8"]  # con -I no cuenta PYTHONUTF8: sin esto Windows lee con la página ANSI
    return subprocess.run(args, cwd=cwd or P, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
# 0. entorno
def como_instalar_python():
    """Receta para conseguir Python 3.12+ según el sistema (Debian 12 trae 3.11, RHEL 9 trae 3.9, Ubuntu 22.04 trae 3.10)."""
    if sys.platform == "darwin": return "macOS: brew install python@3.12 (o el instalador de python.org)"
    if os.name == "nt": return "Windows: el instalador de python.org (o «py install 3.12»); evita el de la Microsoft Store"
    try: osr = dict(l.split("=", 1) for l in Path("/etc/os-release").read_text().splitlines() if "=" in l); d = osr.get("ID", "").strip('"'); like = osr.get("ID_LIKE", "")
    except OSError: d, like = "", ""
    if d == "ubuntu": return "Ubuntu: actualiza a 24.04 (trae 3.12) o sudo add-apt-repository ppa:deadsnakes/ppa && sudo apt install python3.12"
    if d == "debian" or "debian" in like: return "Debian 12: no trae 3.12 en sus paquetes; actualiza a Debian 13 (trae 3.13) o instala uv (docs.astral.sh/uv) y corre: uv python install 3.12"
    if d in ("rhel", "rocky", "almalinux", "centos") or "rhel" in like: return "RHEL/Rocky/Alma 9: sudo dnf install python3.12"
    if d == "fedora": return "Fedora: sudo dnf install python3"
    return "Linux: instala python3.12 o superior con el gestor de paquetes de tu distribución (o con uv: uv python install 3.12)"
if sys.version_info < (3, 12): print(f"🔴 Hace falta Python 3.12 o superior (este es {sys.version.split()[0]}). Cómo conseguirlo → {como_instalar_python()}. Después corre este archivo con ese Python."); sys.exit(2)
if not G and not P.is_dir(): print(f"🔴 No existe la carpeta del proyecto: {P}"); sys.exit(2)
try: import sqlite3; sqlite3.connect(":memory:").execute("CREATE VIRTUAL TABLE t USING fts5(x)")
except Exception as e: print(f"🔴 Este Python no trae SQLite con FTS5 ({e}); el buscador lo necesita. Usa el Python oficial (python.org, el de tu distribución o Homebrew)."); sys.exit(2)
import platform
def distros_wsl():
    """Windows: ¿hay alguna distribución de WSL instalada? wsl.exe viene de fábrica en Windows 11 aunque no haya ninguna,
    así que se cuentan las distribuciones registradas (subclaves {GUID} de HKCU\\...\\Lxss) (2026-12-10)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Lxss") as k:
            return any(winreg.EnumKey(k, i).startswith("{") for i in range(winreg.QueryInfoKey(k)[0]))
    except (ImportError, OSError):
        return False
if "microsoft" in platform.release().lower(): avisos.append("🟡 Estás dentro de WSL: aquí se indexan las conversaciones de Claude Code de WSL. Las de Claude Code en Windows viven aparte (%USERPROFILE%\\.claude): si también lo usas allá, instala otra vez desde Windows.")
elif os.name == "nt" and distros_wsl(): avisos.append("🟡 Este equipo tiene WSL: si también usas Claude Code dentro de WSL, sus conversaciones viven en la distribución; instala otra vez desde ahí.")
if WIN:
    try: _v = tuple(int(x) for x in re.findall(r"\d+", subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=20).stdout)[:3])
    except Exception: _v = ()
    if _v and _v < (2, 1, 139): avisos.append(f"🔴 Tu Claude Code es {'.'.join(map(str, _v))}: los hooks de Windows usan la forma sin consola (args), que existe desde 2.1.139. Actualiza Claude Code antes de reiniciarlo.")
sj = (CC / "settings.json") if G else (P / ".claude/settings.json"); actual = {}
if sj.exists():  # se revisa ANTES de tocar nada
    try: actual = json.loads(sj.read_text(encoding="utf-8") or "{}")
    except json.JSONDecodeError as e: print(f"🔴 {sj} no es JSON válido ({e}). Corrígelo y vuelve a correr el instalador; no se cambió nada."); sys.exit(2)
if a.nivel != "ultraligero":
    try:
        import buscar_sesiones as _BS; _ais = _BS._aislante()
    except Exception: _ais = None
    if _ais is None:
        avisos.append("🟡 En este equipo no hay forma de cortar la red a nivel de sistema para los modelos (" + ("Windows no la tiene sin permisos de administrador" if os.name == "nt" else "este Linux no aceptó el filtro seccomp; arquitectura " + __import__("platform").machine())
                      + "). Los niveles con modelos solo correrían con BUSCADOR_PERMITIR_SIN_SANDBOX=1 (capas de archivos y de código, menos seguro); si no, queda en Ultra ligero, que funciona sin modelos.")
    libre = shutil.disk_usage(Path.home()).free / 2**30
    if libre < 3: avisos.append(f"🟡 Solo hay {libre:.1f} GB libres; el nivel {a.nivel} necesita ≈ 3 GB.")
print(f"{'APLICANDO' if a.aplicar else 'PLAN (no se cambia nada; para aplicar: --aplicar)'} · " + (f"GLOBAL (buscador en {P}, configuración en {CC})" if G else f"proyecto={P}") + f" · nivel={a.nivel} · python={PY}")
tot = sum(g["conversaciones"] for g in D["grupos"]); fuera = sum(g["conversaciones"] for g in D["grupos"] if g["tipo"] in ("sin-carpeta", "personal", "desconocido"))
print(f"Conversaciones encontradas: {tot} en {len(D['grupos'])} lugares" + (f" ({fuera} fuera de una carpeta de proyecto)" if fuera else "") + " · detalle: sin --proyecto ni --global\n")
if not G and D["recomendacion"]["donde"] == "global": avisos.append(f"🟡 {D['recomendacion']['por_que']}. Con --proyecto, las instrucciones y los hooks solo se cargan en {P}; considera --global.")
SK = ("buscar-conversaciones",) if G else SKILLS; SKD = (CC / "skills") if G else (P / ".claude/skills")
def ajustar_global(d):  # en modo global la skill apunta a rutas absolutas del buscador y no ofrece la búsqueda de carpeta (no hay carpeta fija)
    for f in d.rglob("*.md"):
        x = re.sub(r"python3 -I scripts/buscador/(\S+\.py)", lambda m: f'"{PY}" -I "{P}/scripts/buscador/{m.group(1)}"', f.read_text(encoding="utf-8"))
        x = re.sub(r"\n## Con la carpeta del proyecto[\s\S]*?(?=\n## )", "\n", x).replace("`docs/receta-consulta-buscador.md`", f"`{P}/docs/receta-consulta-buscador.md`")
        f.write_text(x, encoding="utf-8")
# 1. código y skills
for src, dst in (("scripts/buscador", "scripts/buscador"),) + (() if G else (("scripts/directivas-buscador", "scripts/directivas-buscador"),)):
    d = P / dst; estado = "nuevo" if not d.exists() else ("actualiza (con respaldo)" if _difiere(REPO / src, d) else "ya está igual")
    if estado != "ya está igual": accion(f"copiar {src}/ → {d}/ [{estado}]", copiar_dir(REPO / src, d))
for s in SK:
    d = SKD / s
    if G:
        with tempfile.TemporaryDirectory() as tt: shutil.copytree(REPO / "skills" / s, Path(tt) / s); ajustar_global(Path(tt) / s); dif = not d.exists() or _difiere(Path(tt) / s, d)
        estado = "nuevo" if not d.exists() else ("actualiza (con respaldo)" if dif else "ya está igual")
        def fn(s=s, d=d):
            with tempfile.TemporaryDirectory() as tt: shutil.copytree(REPO / "skills" / s, Path(tt) / s); ajustar_global(Path(tt) / s); copiar_dir(Path(tt) / s, d)()
        if estado != "ya está igual": accion(f"copiar skill {s} → {d}/ [{estado}] (con las rutas absolutas del buscador)", fn)
        continue
    estado = "nuevo" if not d.exists() else ("actualiza (con respaldo)" if _difiere(REPO / "skills" / s, d) else "ya está igual")
    if estado != "ya está igual": accion(f"copiar skill {s} → {d}/ [{estado}]", copiar_dir(REPO / "skills" / s, d))
for f in ("criterio-busqueda.md", "seguridad-y-privacidad.md", "receta-consulta-buscador.md"):
    if not (P / "docs" / f).exists(): accion(f"copiar docs/{f}" + (f" → {P}/docs/" if G else ""), lambda f=f: ((P / "docs").mkdir(parents=True, exist_ok=True), shutil.copy2(REPO / "docs" / f, P / "docs" / f)))
    elif VIEJO.search((P / "docs" / f).read_text(encoding="utf-8", errors="replace")): accion(f"actualizar docs/{f} (es la de una versión anterior, con «--marca»; con respaldo)", lambda f=f: (respaldar(P / "docs" / f), shutil.copy2(REPO / "docs" / f, P / "docs" / f)))
# 1 bis. si ya estaba instalada una versión anterior: lo que cambió de nombre (2026-12-15: «marca» pasó a «etiqueta»); todo con respaldo
for r_ in ("scripts/buscador/marcas_pendientes.py",):
    if (P / r_).exists():
        def retirar(r_=r_):
            b = P / f"{r_.rsplit('/', 1)[0]}.bak-{HOY}"; b.mkdir(parents=True, exist_ok=True)  # copiar_dir ya respaldó ahí la carpeta entera; dentro de ella no se deja nada (la verificación final la compara con el repo)
            if not (b / Path(r_).name).exists(): shutil.copy2(P / r_, b / Path(r_).name); respaldos.append(str(b / Path(r_).name))
            (P / r_).unlink()
        accion(f"retirar {r_} (ahora es etiquetas_pendientes.py; con respaldo)", retirar)
REG_VIEJO, REG_NUEVO = ML / "uso/uso_enrutador_marcas.jsonl", ML / "uso/uso_enrutador_etiquetas.jsonl"
if REG_VIEJO.exists():
    def migrar_registro():
        def leer(p):
            filas = []
            for l in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
                try: filas.append(json.loads(l))
                except json.JSONDecodeError: pass
            return filas
        nuevas = leer(REG_NUEVO); ya = {json.dumps(x, sort_keys=True) for x in nuevas}
        viejas = [{("etiqueta" if k == "marca" else k): v for k, v in x.items()} for x in leer(REG_VIEJO)]
        filas = [x for x in viejas if json.dumps(x, sort_keys=True) not in ya] + nuevas  # las de antes primero: quedan en orden de tiempo
        for p in (REG_VIEJO, REG_NUEVO):
            if p.exists(): respaldar(p)
        tmp = REG_NUEVO.with_name(REG_NUEVO.name + ".tmp"); tmp.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in filas), encoding="utf-8")
        os.chmod(tmp, 0o600); os.replace(tmp, REG_NUEVO); REG_VIEJO.unlink()
    accion(f"migrar tu registro de uso: {REG_VIEJO.name} → {REG_NUEVO.name} (el campo «marca» pasa a «etiqueta»; con respaldo)", migrar_registro)
if G: pass  # sin carpeta fija no hay directivas de proyecto: solo el buscador
elif (P / ".context/directivas.md").exists():
    avisos.append("🟢 Ya tienes .context/directivas.md: no se toca (las de ejemplo están en .context/ de este repo, por si quieres agregar alguna).")
    if VIEJO.search((P / ".context/directivas.md").read_text(encoding="utf-8", errors="replace")): avisos.append("🟡 Tu .context/directivas.md todavía dice «--marca»: ahora es «--etiqueta» (buscar_todo.py --etiqueta v1|v2|ambas|ninguna|prueba <tarea>). No se toca porque es tuyo: cámbialo tú o pídeselo a Claude.")
else: accion("copiar .context/ de ejemplo (directivas ficticias: edítalas a tu área)", lambda: shutil.copytree(REPO / ".context", P / ".context", dirs_exist_ok=True, ignore=shutil.ignore_patterns("directivas-mapa.md")))
# 2. CLAUDE.md
cm = (CC / "CLAUDE.md") if G else (P / "CLAUDE.md"); bloque = (REPO / "plantillas/CLAUDE-global.md").read_text(encoding="utf-8").replace("{BRAIN}", str(P)).replace("{PY}", PY) if G else (REPO / "plantillas/CLAUDE.md").read_text(encoding="utf-8")
if not cm.exists(): accion(f"crear {cm} desde la plantilla", lambda: cm.parent.mkdir(parents=True, exist_ok=True) or cm.write_text(f"{MARCA_INI}\n{bloque.rstrip()}\n{MARCA_FIN}\n", encoding="utf-8"))
elif MARCA_INI not in cm.read_text(encoding="utf-8"):
    accion("agregar al final de tu CLAUDE.md el bloque de la memoria local (con respaldo)", lambda: (respaldar(cm), cm.write_text(cm.read_text(encoding="utf-8").rstrip() + f"\n\n{MARCA_INI}\n{bloque.rstrip()}\n{MARCA_FIN}\n", encoding="utf-8")))
else:  # ya tiene el bloque: si no es el de esta versión, se cambia SOLO lo que está entre el inicio y el fin del bloque (lo tuyo de fuera no se toca)
    _t = cm.read_text(encoding="utf-8"); _i = _t.index(MARCA_INI) + len(MARCA_INI); _j = _t.find(MARCA_FIN, _i)
    if _j != -1 and _t[_i:_j].strip() != bloque.strip():
        accion(f"actualizar el bloque de la memoria local en {cm} (es el de una versión anterior; lo de fuera del bloque no se toca; con respaldo)", lambda: (respaldar(cm), cm.write_text(_t[:_i] + f"\n{bloque.rstrip()}\n" + _t[_j:], encoding="utf-8")))
# 3. hooks en .claude/settings.json (con el intérprete absoluto)
plantilla = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": f'"{PY}" -I "{P}/scripts/buscador/buscar_sesiones.py" "" --stats >/dev/null 2>&1 || true'},
                                                    {"type": "command", "command": f'"{PY}" -I "{P}/scripts/buscador/descubrir_contexto.py" --guardar --cada 6 >/dev/null 2>&1 || true'}]}]}} if G else \
    json.loads((REPO / "plantillas/settings.json").read_text(encoding="utf-8").replace("python3 -I", f'\\"{json.dumps(PY)[1:-1]}\\" -I' if " " in PY else f"{json.dumps(PY)[1:-1]} -I"))  # la ruta va escapada: en Windows trae \ (2026-12-10)
def a_windows(evento, h):
    """Windows: los hooks corren sin shell (forma exec, Claude Code ≥ 2.1.139) a través de hook_seguro.py: no dependen de Git Bash ni de PowerShell,
    siempre salen con 0 y, si en Mac/Linux iban a /dev/null, no imprimen nada (en SessionStart lo impreso entra al contexto de Claude)."""
    m = re.search(r'-I "(.+?)/(scripts/[\w-]+/[\w]+\.py)"(.*?)\s*(>/dev/null 2>&1|2>/dev/null)?\s*\|\| true$', h["command"])
    if not m: return h
    raiz = "${CLAUDE_PROJECT_DIR}" if "CLAUDE_PROJECT_DIR" in m.group(1) else m.group(1); import shlex
    hw = {"type": "command", "command": PY, "args": ["-I", "-X", "utf8", f"{raiz}/scripts/buscador/hook_seguro.py"] + (["--callado"] if m.group(4) == ">/dev/null 2>&1" else []) + [f"{raiz}/{m.group(2)}", *shlex.split(m.group(3))]}
    return {**hw, "async": True} if evento == "SessionStart" and m.group(4) == ">/dev/null 2>&1" else hw  # lo que imprime (recordatorio tras compactar) debe llegar a Claude: sin async
if WIN: plantilla = {"hooks": {e: [{**g, "hooks": [a_windows(e, h) for h in g["hooks"]]} for g in gs] for e, gs in plantilla["hooks"].items()}}
def firma(h):  # identifica nuestro hook por el script que corre y su primer argumento, en cualquiera de las dos formas
    m = re.search(r"scripts/[\w-]+/(?!hook_seguro)[\w]+\.py\"?(?:\s+\S*)?", " ".join([h.get("command", ""), *h.get("args", [])])); return m.group(0).replace('"', "") if m else None
nuevo = json.loads(json.dumps(actual)); faltan = 0
def de_antes(h): return any("marcas_pendientes.py" in str(x).replace("\\", "/") for x in [h.get("command", ""), *h.get("args", [])])  # hook de una versión anterior (ahora etiquetas_pendientes.py)
quitados = 0
for evento, gs in list(nuevo.get("hooks", {}).items()):
    limpio = []
    for g in gs:
        hs = g.get("hooks", []); quedan = [h for h in hs if not de_antes(h)]; quitados += len(hs) - len(quedan)
        if quedan or not hs: limpio.append(g if len(quedan) == len(hs) else {**g, "hooks": quedan})
    if limpio or not gs: nuevo["hooks"][evento] = limpio
    else: del nuevo["hooks"][evento]
for evento, grupos in plantilla["hooks"].items():
    existentes = {firma(h) for g in nuevo.get("hooks", {}).get(evento, []) for h in g.get("hooks", [])}
    for g in grupos:
        hs = [h for h in g["hooks"] if firma(h) and firma(h) not in existentes]
        if hs: nuevo.setdefault("hooks", {}).setdefault(evento, []).append({**g, "hooks": hs}); faltan += len(hs)
if faltan or quitados:
    def fn():
        sj.parent.mkdir(parents=True, exist_ok=True)
        if sj.exists(): respaldar(sj)
        tmp = sj.with_suffix(".json.tmp"); tmp.write_text(json.dumps(nuevo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"); json.loads(tmp.read_text(encoding="utf-8")); os.replace(tmp, sj)
    accion((f"agregar {faltan} hook" + ("" if faltan == 1 else "s") + (" (SessionStart: indexar y revisar el mapa de lugares al abrir)" if G else " (SessionStart y UserPromptSubmit)") + f" a {sj} sin borrar los tuyos" if faltan else f"actualizar {sj}")
           + (f"; quitar {quitados} hook" + ("" if quitados == 1 else "s") + " de una versión anterior (marcas_pendientes.py, ahora etiquetas_pendientes.py)" if quitados else "") + (" (con respaldo)" if sj.exists() else ""), fn)
# 4. conservar las conversaciones
if not a.sin_retencion:
    destino = AR.base() / "settings.json"; v = None
    try: v = json.loads(destino.read_text(encoding="utf-8")).get("cleanupPeriodDays") if destino.exists() else None
    except json.JSONDecodeError: avisos.append(f"🔴 {destino} no es JSON válido: no se ajusta la retención hasta que lo corrijas.")
    if not (isinstance(v, int) and v >= AR.DIAS):
        accion(f"conservar tus conversaciones: cleanupPeriodDays {v if v is not None else '(30 por defecto)'} → {AR.DIAS} en {destino} (con respaldo)", lambda: AR.main())
# 5. memorias de ejemplo (opcional)
if a.memorias_ejemplo and G: avisos.append("🟡 --memorias-ejemplo es para una carpeta de proyecto: en modo global no se copian.")
if a.memorias_ejemplo and not G:
    md = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(P)) / "memory"
    for f in (REPO / "plantillas/memory").glob("*.md"):
        if not (md / f.name).exists(): accion(f"copiar memoria de ejemplo {f.name} → {md}/", lambda f=f: (md.mkdir(parents=True, exist_ok=True), shutil.copy2(f, md / f.name)))
# 5 bis. qué conversaciones se indexan (todas por defecto: también las sesiones «Local» sin carpeta y las de otras carpetas)
FU = ML / "fuentes.txt"; fu_prev = [l.strip() for l in FU.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")] if FU.exists() else []
if a.fuentes == "todas" or G:
    fu = D["recomendacion"]["fuentes"] or [str(CC / "projects" / "*")]; faltan_fu = [x for x in fu if x not in fu_prev]
    def escribir_fuentes():
        ML.mkdir(mode=0o700, parents=True, exist_ok=True); os.chmod(ML, 0o700)
        if FU.exists(): respaldar(FU)
        FU.write_text("# Fuentes de conversaciones que indexa la memoria local: una carpeta o glob por línea (bórrala para volver a solo las del proyecto)\n" + "\n".join(fu_prev + faltan_fu) + "\n", encoding="utf-8"); os.chmod(FU, 0o600)
    if faltan_fu: accion(f"indexar todas tus conversaciones ({tot} hoy): {', '.join(faltan_fu)} → {FU}" + (" (se agregan a las tuyas, con respaldo)" if fu_prev else ""), escribir_fuentes)
elif fu_prev: avisos.append(f"🟡 Ya existe {FU} con {len(fu_prev)} fuentes y manda sobre --fuentes proyecto: bórralo si quieres solo las de esta carpeta.")
# 6. mapa, pruebas y primera indexación (solo al aplicar)
if not G: accion("generar el mapa de directivas (.context/directivas-mapa.md)")
accion("correr las 4 pruebas sin red y comprobar que lo copiado es idéntico")
accion(f"primera indexación de tus conversaciones en {ML} (privada, 700)")
accion(f"guardar el mapa de lugares donde Claude tuvo presencia ({len(D['lugares'])} hoy) en {ML / 'lugares.md'}; se revisa solo al abrir Claude Code (como máximo cada 6 h)"
       + (f" · agrega: {', '.join(a.lugar)}" if a.lugar else "") + (f" · excluye: {', '.join(a.sin_lugar)}" if a.sin_lugar else ""))
print("\n".join(f"  {i}. {t}" for i, t in enumerate(plan, 1)) or "  (nada: ya está instalado)")
for x in avisos: print(x)
if not a.aplicar: print("\nPara aplicar exactamente este plan: agrega --aplicar"); sys.exit(0)
fallas = []
if not G:
    r = correr(PY, "-I", "scripts/directivas-buscador/directivas_buscador.py", "mapa")
    if r.returncode or not (P / ".context/directivas-mapa.md").exists(): fallas.append(f"mapa: {r.stderr[-300:]}")
with tempfile.TemporaryDirectory() as t:
    for prueba in ("smoke_test", "test_enrutador", "test_calibrador", "test_modo"):
        r = correr(PY, "-I", REPO / "tests" / f"{prueba}.py", cwd=REPO, env_extra={"BUSCADOR_HOME": t, "BUSCADOR_TEMAS": "/dev/null"})
        if r.returncode or "TODO OK" not in r.stdout: fallas.append(f"{prueba}: {(r.stdout + r.stderr)[-300:]}")
for d in ("scripts/buscador",) + (() if G else ("scripts/directivas-buscador",)):
    if _difiere(REPO / d, P / d): fallas.append(f"{d} no quedó idéntico al repo")
r = correr(PY, "-I", P / "scripts/buscador/buscar_sesiones.py", "", "--stats", "--ultraligero", cwd=Path.home() if G else P)
if r.returncode: fallas.append(f"indexación: {(r.stdout + r.stderr)[-300:]}")
r = correr(PY, "-I", P / "scripts/buscador/descubrir_contexto.py", "--guardar", *[x for l in a.lugar for x in ("--agregar", l)], *[x for l in a.sin_lugar for x in ("--quitar", l)], cwd=Path.home() if G else P)
if r.returncode or not (ML / "lugares.md").exists(): fallas.append(f"mapa de lugares: {(r.stdout + r.stderr)[-300:]}")
print("\nRESUMEN")
print("  hecho:\n" + "\n".join(f"   - {x}" for x in hechos))
print("  respaldos:\n" + ("\n".join(f"   - {x}" for x in respaldos) or "   (ninguno)"))
if a.nivel != "ultraligero":
    print(f"  siguiente paso (descarga ≈ {'3.2' if a.nivel == 'maximo' else '2'} GB, SOLO con confirmación del usuario):\n   {PY} -I scripts/buscador/preparar_profundo.py"
          + (f"\n   {PY} -I scripts/buscador/preparar_maximo.py" if a.nivel == "maximo" else "") + f"\n   {PY} -I scripts/buscador/verificar_aislamiento.py   (debe decir «AISLADO: todo en orden»)")
print("  después: reinicia Claude Code para que cargue los hooks.")
print("  desinstalar: ver docs/instalacion.md § 6 (" + (f"quitar el hook de {sj}, el bloque marcado de {cm}, la skill de {SKD} y borrar {ML}" if G else "quitar los hooks, borrar scripts/ y .context/ copiados y ~/.memoria-local") + ").")
print("🟢 Instalación completa y verificada." if not fallas else "🔴 Fallas:\n" + "\n".join(f"   - {x}" for x in fallas)); sys.exit(1 if fallas else 0)
