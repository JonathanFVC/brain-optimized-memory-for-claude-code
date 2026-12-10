"""Mapa de LUGARES donde Claude tuvo presencia en este equipo: dónde están las conversaciones, el contexto y los archivos de trabajo.
No todos trabajan en una carpeta de proyecto: hay quien abre sesiones «Local» en la app de escritorio sin elegir carpeta
(cada una queda en su propio `scratch-workspaces`), quien trabaja desde su carpeta personal (~), quien guarda archivos en
Documentos o Descargas y quien tiene las conversaciones en otra ruta (`~/.config/claude` o `CLAUDE_CONFIG_DIR`).
Presencia = carpetas donde se abrieron sesiones + carpetas donde Claude escribió o leyó archivos (sale de las transcripciones).
Solo lectura de las conversaciones, sin red; nunca muestra su contenido: solo carpetas, conteos y fechas.
Uso:  python3 -I descubrir_contexto.py [--json]                 muestra el mapa (no escribe nada)
      python3 -I descubrir_contexto.py --guardar [--cada 6]     lo guarda en ~/.memoria-local/lugares.md (+ .json); con --cada, solo si pasaron 6 h
      python3 -I descubrir_contexto.py --agregar RUTA | --quitar RUTA   lugares que el usuario agrega o excluye (se conservan)
Map of the places where Claude had presence (conversations, context, working files). Read-only over transcripts, offline."""
import argparse, datetime, glob, json, os, tempfile
from pathlib import Path

CONTEXTO = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", ".claude", ".context")
TIPOS = {"proyecto": "carpeta de proyecto", "sin-carpeta": "sesiones «Local» de la app sin carpeta (scratch-workspaces)",
         "personal": "carpeta personal (~)", "worktree": "worktree de un proyecto", "temporal": "carpeta temporal", "desconocido": "sin carpeta registrada",
         "archivos": "archivos de trabajo", "agregado": "agregado por el usuario"}
ESCRIBE, LEE = {"Write", "Edit", "MultiEdit", "NotebookEdit"}, {"Read"}
ESTANDAR = {"documents", "documentos", "desktop", "escritorio", "downloads", "descargas", "movies", "películas", "peliculas", "videos", "vídeos",
            "pictures", "imágenes", "imagenes", "music", "música", "musica", "dropbox", "google drive", "icloud drive"}
DATOS_APPS = {"library", "appdata", "snap", ".local"}  # datos de programas: se omiten (salvo los scratch-workspaces de la app)
DIAS_ACTIVO, VERSION_CACHE = 90, 1
ML = Path(os.environ.get("BUSCADOR_HOME") or Path.home() / ".memoria-local")


def bases():
    """Carpetas de configuración de Claude Code: CLAUDE_CONFIG_DIR (una sola ruta, como la usa Claude Code) o ~/.claude
    (en Windows, %USERPROFILE%\\.claude) y, como ruta antigua y solo si tiene projects/, ${XDG_CONFIG_HOME:-~/.config}/claude."""
    env = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "claude"
    cands = [Path(env).expanduser()] if env else [Path.home() / ".claude", xdg]
    vistos, out = set(), []
    for c in cands:
        r = c.resolve() if c.exists() else c
        if r not in vistos and (c / "projects").is_dir(): vistos.add(r); out.append(c)
    return out


def _n(x):
    """Ruta comparable en cualquier sistema: barras normales, sin barra final y, en Windows, sin distinguir mayúsculas."""
    s = str(x).replace("\\", "/").rstrip("/")
    return s.lower() if os.name == "nt" else s


def _bajo(x, raiz): return (_n(x) + "/").startswith(_n(raiz) + "/")


def raices_temporales():
    rs = {"/tmp", "/private/tmp", "/var/folders", "/private/var/folders", tempfile.gettempdir()}
    rs |= {os.environ[v] for v in ("TMPDIR", "TEMP", "TMP") if os.environ.get(v)}
    return [r for r in rs if not _bajo(Path.home(), r)]  # si el HOME vive dentro de una temporal (pruebas), esa raíz no cuenta


def tipo_de(cwd, slug):
    if "scratch-workspaces" in _n(cwd or slug): return "sin-carpeta"
    if not cwd: return "desconocido"
    if _n(cwd) == _n(Path.home()): return "personal"
    if any(_bajo(cwd, r) for r in raices_temporales()): return "temporal"
    if "/.claude/worktrees/" in _n(cwd) + "/" or "/.worktrees/" in _n(cwd) + "/": return "worktree"
    return "proyecto"


def contexto_en(cwd):
    if not cwd or not Path(ruta_larga(cwd)).is_dir(): return []
    casa = _n(cwd) == _n(Path.home())  # en la carpeta personal, .claude es la configuración global de Claude, no contexto de proyecto
    return [n for n in CONTEXTO if Path(ruta_larga(Path(cwd) / n)).exists() and not (casa and n == ".claude")]


def ruta_larga(p):
    """En Windows, las rutas de más de ~260 caracteres solo se abren con el prefijo \\\\?\\ (si LongPathsEnabled está apagado)."""
    s = str(p)
    if os.name != "nt" or len(s) < 240 or s.startswith("\\\\?\\"): return s
    s = os.path.abspath(s).replace("/", "\\")
    return "\\\\?\\UNC\\" + s[2:] if s.startswith("\\\\") else "\\\\?\\" + s


def escanear(f):
    """Una transcripción → (cwd, {carpeta: [escritos, leídos, última fecha]}). Solo mira las líneas con herramientas de archivos."""
    cwd, dirs = None, {}
    with open(ruta_larga(f), encoding="utf-8", errors="ignore") as fh:
        for l in fh:
            if cwd is None and '"cwd"' in l:
                try: cwd = json.loads(l).get("cwd") or None
                except ValueError: pass
            if '"tool_use"' not in l or ('"file_path"' not in l and '"notebook_path"' not in l): continue
            try: d = json.loads(l)
            except ValueError: continue
            m = d.get("message") if isinstance(d, dict) else None
            for b in (m.get("content") if isinstance(m, dict) and isinstance(m.get("content"), list) else []):
                if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("name") not in ESCRIBE | LEE: continue
                i = b.get("input") or {}; p = i.get("file_path") or i.get("notebook_path")
                if not isinstance(p, str) or "/" not in p.replace("\\", "/"): continue
                k = p.replace("\\", "/").rsplit("/", 1)[0]; x = dirs.setdefault(k, [0, 0, ""])
                x[0 if b["name"] in ESCRIBE else 1] += 1; x[2] = max(x[2], str(d.get("timestamp") or "")[:10])
    return cwd, dirs


def lugar_de(d, proyectos, internos, casa, temps):
    """Carpeta de un archivo → el lugar que lo representa (el proyecto que la contiene, ~/Documentos/X, ~/repo, D:/Datos…) o None."""
    if "/scratch-workspaces/" in d + "/": return d[:d.index("scratch-workspaces") + len("scratch-workspaces")]
    for p in proyectos:
        if _bajo(d, p): return p
    if any(_bajo(d, x) for x in internos) or any(_bajo(d, t) for t in temps): return None
    if _bajo(d, casa):
        rel = [x for x in d.replace("\\", "/")[len(str(casa).replace("\\", "/")):].split("/") if x]
        if not rel: return str(casa)
        r0 = rel[0].lower()
        if rel[0].startswith(".") or r0 in DATOS_APPS:
            if r0 == "library" and len(rel) > 3 and rel[1] == "Mobile Documents": return os.sep.join([str(casa), *rel[:4]])  # iCloud Drive
            return None
        return os.sep.join([str(casa), *rel[:2 if (r0 in ESTANDAR or r0.startswith("onedrive")) else 1]])  # con el separador del sistema, igual que las demás rutas (2026-12-10)
    partes = [x for x in d.replace("\\", "/").split("/") if x]
    return ("" if partes and partes[0].endswith(":") else os.sep) + os.sep.join(partes[:2]) if partes else None


def _cargar(nombre):
    try: return json.loads((ML / nombre).read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def descubrir(cache=None):
    """Recorre las transcripciones (con caché por tamaño y fecha: solo relee las que cambiaron) y arma el mapa."""
    cache = cache if cache is not None else {}
    if cache.get("version") != VERSION_CACHE: cache.clear(); cache["version"] = VERSION_CACHE
    ca = cache.setdefault("archivos", {})
    grupos, bs, vistos, dirs, cwds = {}, bases(), set(), {}, {}
    for b in bs:
        for d in sorted((b / "projects").iterdir()):
            dl = Path(ruta_larga(d))  # Windows: la carpeta de una conversación abierta en una ruta larga también pasa de 260 (2026-12-10)
            if not dl.is_dir(): continue
            js = [dl / x for x in os.listdir(dl) if x.endswith(".jsonl") and not x.startswith(".") and (dl / x).is_file()]
            mem = len([x for x in os.listdir(dl / "memory") if x.endswith(".md")]) if (dl / "memory").is_dir() else 0
            if not js and not mem: continue
            cwd = None
            for f in sorted(js, key=lambda p: p.stat().st_mtime, reverse=True):
                st = f.stat(); k = str(f); vistos.add(k); e = ca.get(k)
                if not e or e[0] != st.st_size or e[1] != st.st_mtime_ns:
                    try: c, ds = escanear(f)
                    except OSError: continue
                    e = ca[k] = [st.st_size, st.st_mtime_ns, c, ds]
                cwd = cwd or e[2]
                if e[2]:  # cada conversación cuenta en la carpeta donde se abrió (aunque después se haya movido o renombrado)
                    c = cwds.setdefault(e[2], [0, ""]); c[0] += 1; c[1] = max(c[1], datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d"))
                for k2, v in e[3].items():
                    x = dirs.setdefault(k2, [0, 0, ""]); x[0] += v[0]; x[1] += v[1]; x[2] = max(x[2], v[2])
            t = tipo_de(cwd, d.name)
            clave = (str(b), t) if t in ("sin-carpeta", "temporal") else (str(b), "carpeta", cwd or d.name)  # las sesiones sin carpeta y las temporales se agrupan
            g = grupos.setdefault(clave, {"base": str(b), "tipo": t, "carpeta": cwd if t not in ("sin-carpeta", "temporal") else None, "existe": None,
                                          "conversaciones": 0, "ultima": None, "memorias": 0, "contexto": [], "subcarpetas": []})
            g["conversaciones"] += len(js); g["memorias"] += mem; g["subcarpetas"].append(str(d))
            if t == "sin-carpeta" and cwd and "scratch-workspaces" in cwd: g["raiz"] = cwd[:cwd.index("scratch-workspaces") + len("scratch-workspaces")]
            if js:
                u = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p in js)).strftime("%Y-%m-%d")
                g["ultima"] = max(g["ultima"] or u, u)
            if g["carpeta"]: g["existe"] = Path(ruta_larga(g["carpeta"])).is_dir(); g["contexto"] = contexto_en(g["carpeta"])
    for k in set(ca) - vistos: del ca[k]  # transcripciones que ya no existen
    gl = [{"base": str(b), "CLAUDE.md": (b / "CLAUDE.md").is_file(), "skills": len([p for p in (b / "skills").glob("*/SKILL.md")]) if (b / "skills").is_dir() else 0} for b in bs]
    lista = sorted(grupos.values(), key=lambda g: (-g["conversaciones"], g["carpeta"] or ""))
    prev = _cargar("lugares.json"); agregados, excluidos = prev.get("agregados", []), prev.get("excluidos", [])
    return {"actualizado": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "bases": [str(b) for b in bs], "grupos": lista,
            "lugares": lugares(lista, cwds, dirs, bs, agregados, excluidos), "global": gl, "app": app_escritorio(),
            "recomendacion": recomendar(lista, bs), "agregados": agregados, "excluidos": excluidos}


def lugares(grupos, cwds, dirs, bs, agregados, excluidos):
    """Una lista: cada lugar donde Claude tuvo presencia, con conversaciones, archivos escritos y leídos, última presencia y contexto."""
    casa, temps = str(Path.home()), raices_temporales(); L = {}
    def tomar(ruta, tipo):
        x = L.setdefault(_n(ruta), {"ruta": ruta, "tipo": tipo, "conversaciones": 0, "escritos": 0, "leidos": 0, "ultima": "", "contexto": [], "memorias": 0})
        if x["tipo"] == "archivos" and tipo != "archivos": x["tipo"] = tipo
        return x
    for c, (n, u) in cwds.items():
        t = tipo_de(c, "")
        if t == "temporal": continue
        x = tomar(c[:c.index("scratch-workspaces") + len("scratch-workspaces")] if t == "sin-carpeta" else c, t); x["conversaciones"] += n; x["ultima"] = max(x["ultima"], u)
    for g in grupos:
        if g["carpeta"] and g["memorias"] and g["tipo"] != "temporal": tomar(g["carpeta"], g["tipo"])["memorias"] += g["memorias"]
    proyectos = sorted({c for c in cwds if tipo_de(c, "") in ("proyecto", "worktree")}, key=len, reverse=True)
    internos = [str(b) for b in bs] + [str(ML)]
    for d, (e, l, u) in dirs.items():
        r = lugar_de(d, proyectos, internos, casa, temps)
        if not r: continue
        x = tomar(r, "archivos"); x["escritos"] += e; x["leidos"] += l; x["ultima"] = max(x["ultima"], u)
    for a in agregados: tomar(a, "agregado")
    hoy = datetime.date.today(); out = []
    for x in L.values():
        if any(_bajo(x["ruta"], q) for q in excluidos): continue
        x["existe"] = Path(ruta_larga(x["ruta"])).exists(); x["contexto"] = x["contexto"] or contexto_en(x["ruta"])
        try: dias = (hoy - datetime.date.fromisoformat(x["ultima"])).days
        except ValueError: dias = None
        x["estado"] = "no-existe" if not x["existe"] else ("activo" if x["tipo"] == "agregado" or (dias is not None and dias <= DIAS_ACTIVO) else "antiguo")
        out.append(x)
    return sorted(out, key=lambda x: (x["ultima"], x["conversaciones"] + x["escritos"] + x["leidos"]), reverse=True)


def app_escritorio():
    """Sesiones de la app de escritorio. Sus transcripciones de Claude Code quedan en <base>/projects; aquí solo se cuentan."""
    la = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
    cands = [Path.home() / "Library/Application Support/Claude", Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming") / "Claude",
             *map(Path, glob.glob(str(la / "Packages" / "Claude_*" / "LocalCache" / "Roaming" / "Claude"))), la / "Claude-3p", Path.home() / ".config/Claude", Path.home() / ".config/Claude-3p"]
    for raiz in cands:  # macOS, Windows (normal y MSIX de la Store), Linux (beta)
        if (raiz / "claude-code-sessions").is_dir() or (raiz / "local-agent-mode-sessions").is_dir(): break
    else: return None
    ses = glob.glob(str(raiz / "claude-code-sessions" / "*" / "*" / "local_*.json"))
    cw = [p for p in glob.glob(str(raiz / "local-agent-mode-sessions" / "**" / "*.jsonl"), recursive=True) if "skills-plugin" not in p and "/rpm/" not in p.replace("\\", "/")]
    return {"carpeta": str(raiz), "sesiones_claude_code": len(ses), "cowork_presente": (raiz / "local-agent-mode-sessions").is_dir(), "cowork_transcripciones_legibles": len(cw)}


def recomendar(grupos, bs):
    tot = sum(g["conversaciones"] for g in grupos)
    proy = [g for g in grupos if g["tipo"] == "proyecto" and g["existe"]]
    fuera = sum(g["conversaciones"] for g in grupos if g["tipo"] in ("sin-carpeta", "personal", "desconocido"))
    fuentes = [str(Path(b) / "projects" / "*") for b in bs]  # todas, incluidas las carpetas que aparezcan después
    if not grupos:
        return {"donde": "global", "proyecto": None, "fuentes": fuentes, "por_que": "no hay conversaciones todavía: la instalación global sirve en cualquier carpeta y en las sesiones sin carpeta"}
    if not proy or fuera > sum(g["conversaciones"] for g in proy):
        return {"donde": "global", "proyecto": None, "fuentes": fuentes,
                "por_que": f"{fuera} de {tot} conversaciones no están en una carpeta de proyecto (sesiones «Local» sin carpeta o carpeta personal): solo la instalación global las alcanza"}
    p = max(proy, key=lambda g: (bool(g["contexto"]), g["conversaciones"]))
    return {"donde": "proyecto", "proyecto": p["carpeta"], "fuentes": fuentes,
            "por_que": f"es la carpeta con más conversaciones ({p['conversaciones']})" + (f" y ya tiene contexto ({', '.join(p['contexto'])})" if p["contexto"] else "")
                       + (f"; se indexan también las otras {tot - p['conversaciones']} conversaciones de las demás carpetas" if tot > p["conversaciones"] else "")}


def _pl(n, uno, varios): return f"{n} {uno if n == 1 else varios}"


def _fila(x):
    a = f"{x['escritos']}/{x['leidos']}" if x["escritos"] or x["leidos"] else "—"
    return f"| {x['ruta']} | {TIPOS[x['tipo']]} | {x['conversaciones'] or '—'} | {a} | {x['ultima'] or '—'} | {', '.join(x['contexto']) or '—'} |"


def markdown(r, script):
    L = r["lugares"]; tot = sum(g["conversaciones"] for g in r["grupos"]); C = "| Lugar | Tipo | Conversaciones | Archivos escritos/leídos | Última presencia | Contexto |\n|---|---|---|---|---|---|"
    s = [f"# Mapa de lugares donde Claude tuvo presencia _(actualizado {r['actualizado']})_", "",
         "Úsalo para saber **dónde buscar** antes de decir que algo no existe: las conversaciones ya están indexadas todas (búscalas con la skill `buscar-conversaciones`); "
         "los archivos, con tus herramientas de archivos (Grep, Glob, Read) dentro de estos lugares. Se actualiza solo al abrir Claude Code (como máximo cada 6 h) y crece cuando trabajas en un lugar nuevo.", ""]
    for est, tit, tope in (("activo", f"## Activos (presencia en los últimos {DIAS_ACTIVO} días)", 30), ("antiguo", f"## Antiguos (sin presencia en {DIAS_ACTIVO} días)", 15), ("no-existe", "## Ya no existen (carpeta borrada o movida: su historia sigue en las conversaciones)", 10)):
        xs = [x for x in L if x["estado"] == est]
        if xs: s += [tit, "", C, *[_fila(x) for x in xs[:tope]]] + ([f"| … y {len(xs) - tope} más (ver lugares.json) | | | | | |"] if len(xs) > tope else []) + [""]
    if not L: s += ["_Todavía no hay lugares: aparecerán cuando trabajes con Claude Code._", ""]
    s += ["## Conversaciones (lo que indexa la memoria local)", "", *[f"- `{f}`" for f in r["recomendacion"]["fuentes"]], f"- {tot} conversaciones en {len(r['grupos'])} lugares hoy.", ""]
    g = [f"- `{x['base']}`: " + ", ".join(filter(None, ["CLAUDE.md" if x["CLAUDE.md"] else "", f"{x['skills']} skills" if x["skills"] else ""])) for x in r["global"] if x["CLAUDE.md"] or x["skills"]]
    if g: s += ["## Contexto global", "", *g, ""]
    s += ["## Ajustes del usuario", "", f"- Agregados: {', '.join(r['agregados']) or '—'} · Excluidos: {', '.join(r['excluidos']) or '—'}",
          f"- Para cambiar: `python3 -I \"{script}\" --agregar RUTA` o `--quitar RUTA`.", ""]
    return "\n".join(s)


def guardar(r, cache):
    ML.mkdir(mode=0o700, parents=True, exist_ok=True); os.chmod(ML, 0o700)  # en Windows, mkdir con 0o700 pone una ACL solo para el usuario (Python 3.12.4+)
    for nombre, texto in (("lugares.json", json.dumps({k: v for k, v in r.items()}, ensure_ascii=False, indent=1)), ("lugares.md", markdown(r, Path(__file__).resolve())), ("lugares-cache.json", json.dumps(cache, ensure_ascii=False))):
        tmp = ML / (nombre + ".tmp"); tmp.write_text(texto + "\n", encoding="utf-8"); os.chmod(tmp, 0o600); os.replace(tmp, ML / nombre)


def imprimir(r):
    gs = r["grupos"]; tot = sum(g["conversaciones"] for g in gs); L = r["lugares"]
    print("DÓNDE TUVO PRESENCIA CLAUDE EN ESTE EQUIPO (solo lectura; no se cambió nada)\n")
    if not r["bases"]: print("  No encontré carpetas de conversaciones de Claude Code (~/.claude/projects, ~/.config/claude/projects ni CLAUDE_CONFIG_DIR).")
    else: print(f"  Conversaciones: {tot} en {len(gs)} lugares · carpetas de Claude Code: {', '.join(r['bases'])}\n")
    for est, tit in (("activo", f"Activos (últimos {DIAS_ACTIVO} días)"), ("antiguo", "Antiguos"), ("no-existe", "Ya no existen")):
        xs = [x for x in L if x["estado"] == est]
        if not xs: continue
        print(f"  {tit}:")
        for x in xs[:20]:
            a = f" · archivos {x['escritos']} escritos / {x['leidos']} leídos" if x["escritos"] or x["leidos"] else ""
            print(f"   - {x['ruta']} ({TIPOS[x['tipo']]}) · {_pl(x['conversaciones'], 'conversación', 'conversaciones')}{a} · última {x['ultima'] or '—'}" + (f" · contexto: {', '.join(x['contexto'])}" if x["contexto"] else ""))
        if len(xs) > 20: print(f"   … y {len(xs) - 20} más")
    for x in r["global"]:
        if x["CLAUDE.md"] or x["skills"]: print(f"\n  Contexto global en {x['base']}: " + ", ".join(filter(None, ["CLAUDE.md" if x["CLAUDE.md"] else "", f"{x['skills']} skills" if x["skills"] else ""])))
    a = r["app"]
    if a:
        print(f"\n  App de escritorio: {a['sesiones_claude_code']} sesiones de Claude Code (sus transcripciones ya están contadas arriba).")
        if a["cowork_presente"]: print(f"  Cowork: {a['cowork_transcripciones_legibles']} transcripciones legibles desde aquí" + ("" if a["cowork_transcripciones_legibles"] else " (no se pueden indexar)."))
    rc = r["recomendacion"]
    print(f"\nRECOMENDACIÓN: instalar en {'modo GLOBAL (--global)' if rc['donde'] == 'global' else 'la carpeta ' + rc['proyecto'] + ' (--proyecto)'}")
    print(f"  Por qué: {rc['por_que']}.\n  Se indexan: {', '.join(rc['fuentes']) or '(nada todavía)'} (todas tus conversaciones, también las de carpetas nuevas).")
    print("  ¿Falta o sobra algún lugar? Pregúntale al usuario: se agrega con --lugar RUTA y se excluye con --sin-lugar RUTA.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true"); ap.add_argument("--guardar", action="store_true")
    ap.add_argument("--cada", type=float, default=0, help="con --guardar: solo si el mapa tiene más de estas horas")
    ap.add_argument("--agregar", action="append", default=[]); ap.add_argument("--quitar", action="append", default=[])
    a = ap.parse_args()
    if a.agregar or a.quitar:
        prev = _cargar("lugares.json"); ag = [x for x in prev.get("agregados", []) if not any(_n(x) == _n(q) for q in a.quitar)]
        ex = [x for x in prev.get("excluidos", []) if not any(_n(x) == _n(q) for q in a.agregar)]
        ag += [str(Path(x).expanduser()) for x in a.agregar if all(_n(x) != _n(y) for y in ag)]; ex += [str(Path(x).expanduser()) for x in a.quitar if all(_n(x) != _n(y) for y in ex)]
        prev.update(agregados=ag, excluidos=ex); ML.mkdir(mode=0o700, parents=True, exist_ok=True); os.chmod(ML, 0o700)
        (ML / "lugares.json").write_text(json.dumps(prev, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"); os.chmod(ML / "lugares.json", 0o600); a.guardar, a.cada = True, 0
    if a.guardar and a.cada:
        try: viejo = datetime.datetime.strptime(_cargar("lugares.json").get("actualizado", ""), "%Y-%m-%d %H:%M")
        except ValueError: viejo = None
        if viejo and (datetime.datetime.now() - viejo).total_seconds() < a.cada * 3600: print(f"mapa al día ({viejo:%Y-%m-%d %H:%M}); no se recorre"); return 0
    cache = _cargar("lugares-cache.json"); r = descubrir(cache)
    if a.guardar:
        guardar(r, cache); print(f"mapa guardado: {ML / 'lugares.md'} · {len(r['lugares'])} lugares"); return 0
    print(json.dumps(r, ensure_ascii=False, indent=1)) if a.json else imprimir(r); return 0


if __name__ == "__main__":
    raise SystemExit(main())
