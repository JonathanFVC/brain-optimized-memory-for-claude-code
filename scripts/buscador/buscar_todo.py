"""Lanzador de BUSCAR TODO : corre buscar_todo_modelos.py con el Python del entorno aislado dentro de sandbox-exec (sin red a nivel de sistema); falla cerrado si no hay aislamiento.
Uso: python3.12 -I scripts/buscador/buscar_todo.py "<pregunta>" [-k 3] [--excluir UUID ...] [--urgente|--ligero] [--solo carpeta|conversaciones]
Con --auto: la entrada es la CONSULTA que Claude reescribió con la receta (00B); el enrutador (enrutar_busqueda.decidir_consulta) decide la fuente y el tamaño (carpeta 2 o 3, conversaciones 5)
y siempre busca si queda algo buscable (desde 2026-12-10: antes descartaba consultas de 1 o 2 palabras y las que nombraban Slack, ALTER o instalar). Con --mensaje decide sobre un mensaje crudo
(si buscar, en qué fuente, cuántos resultados y si es urgente; reglas de docs/criterio-busqueda.md). Con --explica solo muestra la decisión, sin buscar.
Con --prueba la búsqueda corre pero no se registra (comprobaciones y pruebas: no cuentan ni piden etiqueta). Cada búsqueda registrada guarda la conversación que la lanzó
(CLAUDE_CODE_SESSION_ID) para que el hook etiquetas_pendientes.py recuerde las que faltan por etiquetar, también después de compactar (2026-12-11).
--etiqueta v1|v2|ambas|ninguna|prueba <tarea> [--id ID] dice qué fuente aportó a la tarea."""
import datetime, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent; HOME = Path(os.environ.get("BUSCADOR_HOME") or Path.home() / ".memoria-local"); PROF = HOME / "profundo"
sys.path.insert(0, str(AQUI)); import buscar_sesiones as bs  # solo para reutilizar _aislante(); no corre nada


DATOS = HOME / "uso"; USO = DATOS / "uso_enrutador.jsonl"; ETIQUETAS = DATOS / "uso_enrutador_etiquetas.jsonl"; ULTIMA = DATOS / "uso_enrutador_ultima.json"; INFORME = DATOS / "informe_criterios.md"
PRUEBA = False  # --prueba: la búsqueda corre pero no se registra
ETIQUETAS_VALIDAS = ("v1", "v2", "ambas", "ninguna", "prueba")  # «prueba» descarta una búsqueda ya registrada (comprobación o prueba): no cuenta en el informe ni en la calibración
CON_VALOR = {"-k", "--k-conv", "--solo", "--id"}; SESION = re.compile(r"^[0-9a-f]{8}(-[0-9a-f-]*)?$")
# REGISTRO LOCAL en segundo plano: una fila por búsqueda con la decisión del enrutador y los IDENTIFICADORES de lo mostrado; nunca el texto del mensaje ni el de las conversaciones.


def _anexar(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True); nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8") as f: f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    if nuevo: os.chmod(ruta, 0o600)


def _filas(ruta): return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()] if ruta.exists() else []


def resultados(out):
    res, sec = [], None
    for l in out.splitlines():
        if l.startswith("== 💬"): sec = "v2"
        elif l.startswith("== 📁"): sec = "v1"
        m = re.match(r"\s*\d+\. (.+)", l)
        if not m: continue
        r2 = re.match(r"\[([0-9a-f]{8}:L\d+)\]", m.group(1))
        if r2 and sec in (None, "v2"): res.append({"f": "v2", "ref": r2.group(1)}); continue
        r1 = re.match(r"(\S+?:L\d+(?:-L\d+)?)", m.group(1))
        if r1: res.append({"f": "v1", "ref": r1.group(1)})
    return res


def registrar(msg, d, out=""):
    if PRUEBA: print("[registro] búsqueda de prueba: no se registra ni pide etiqueta", file=sys.stderr); return
    try:
        ahora = datetime.datetime.now(); cid = ahora.strftime("%Y%m%dT%H%M%S") + "-" + hashlib.sha1((msg + ahora.isoformat()).encode()).hexdigest()[:4]
        _anexar(USO, {"id": cid, "ts": ahora.isoformat(timespec="seconds"), "buscar": d["buscar"], "fuente": d["fuente"], "k": d["k"], "rutas": d["rutas"], "urgente": d["urgente"], "refs": d["refs"], "motivo": d["motivo"], "regla": d.get("regla"), "original": d.get("original"), "accion": d.get("accion"), "sondeo": d.get("sondeo", False),
                      "sesion": os.environ.get("CLAUDE_CODE_SESSION_ID"), "tokens": d["tokens_aprox"], "largo": len(msg), "lineas": msg.count("\n") + 1, "resultados": resultados(out)})
        ULTIMA.write_text(json.dumps({"id": cid, "fuente": d["fuente"]}), encoding="utf-8"); os.chmod(ULTIMA, 0o600)
        print(f"[registro] búsqueda {cid} (para etiquetarla: --etiqueta v1|v2|ambas|ninguna <tarea> --id {cid})", file=sys.stderr)
        if len(_filas(USO)) % 25 == 0: informe()  # informe automático cada 25 mensajes
    except OSError: pass  # el registro nunca debe romper la búsqueda


def _propias():
    """Búsquedas registradas por ESTA conversación (CLAUDE_CODE_SESSION_ID)."""
    ses = os.environ.get("CLAUDE_CODE_SESSION_ID")
    return [x for x in _filas(USO) if x.get("sesion") == ses] if ses else []


def etiquetar(etiqueta, tarea="", cid=None):
    if etiqueta not in ETIQUETAS_VALIDAS: return "Etiqueta inválida: usa v1, v2, ambas o ninguna (qué fuente aportó a la tarea), o prueba (búsqueda de prueba o comprobación: no cuenta)."
    if cid:  # una conversación puede traer varias tareas: la etiqueta se ata a la búsqueda indicada (id completo o su inicio); si no, a la última
        hit = [x for x in _filas(USO) if x["id"].startswith(cid)]
        if len(hit) != 1: return f"No encuentro una sola búsqueda con id «{cid}» ({len(hit)} coincidencias)."
        u = {"id": hit[0]["id"], "fuente": hit[0]["fuente"]}
    elif _propias(): p = _propias()[-1]; u = {"id": p["id"], "fuente": p["fuente"]}  # sin --id: la última de ESTA conversación, no la de otra abierta a la vez
    elif not ULTIMA.exists(): return "No hay una búsqueda reciente que etiquetar."
    else: u = json.loads(ULTIMA.read_text(encoding="utf-8"))
    _anexar(ETIQUETAS, {"id": u["id"], "etiqueta": etiqueta, "tarea": tarea[:80], "ts": datetime.datetime.now().isoformat(timespec="seconds")})
    return f"Etiquetada la búsqueda {u['id']}{' (' + tarea + ')' if tarea else ''}: aportó «{etiqueta}» (el enrutador eligió: {u['fuente'] or 'no buscar'})."


def informe():
    from collections import Counter, defaultdict
    import enrutar_busqueda as E; ambas = E.costo("ambas", 3, E.K_CONV)  # costo de buscar siempre en las dos (3 archivos y 5 conversaciones)
    pr = {m["id"] for m in _filas(ETIQUETAS) if m["etiqueta"] == "prueba"}  # las búsquedas de prueba no cuentan
    f = [x for x in _filas(USO) if x["id"] not in pr]; mk = {m["id"]: m["etiqueta"] for m in _filas(ETIQUETAS) if m["etiqueta"] != "prueba"}
    if not f: return "Sin registro todavía (se llena con --auto)."
    L = [f"# Informe de criterios del enrutador _(generado {time.strftime('%Y-%m-%d %H:%M')}; solo señales, sin texto de mensajes)_", ""]
    por = Counter((x["fuente"] or "no busca") for x in f); tok = sum(x["tokens"] for x in f)
    L += [f"- **{len(f)} decisiones** ({f[0]['ts'][:16]} → {f[-1]['ts'][:16]}) · por fuente: {dict(por)} · urgentes: {sum(x['urgente'] for x in f)}",
          f"- Tokens estimados {tok} (≈ {tok // len(f)} por mensaje) frente a {ambas * len(f)} si siempre se buscara en las dos (3 archivos y 5 conversaciones)", f"- Con etiqueta de resultado: {sum(1 for x in f if x['id'] in mk)} de {len(f)}", ""]
    cruce = defaultdict(Counter)
    for x in f:
        if x["buscar"]: cruce[x["fuente"]][mk.get(x["id"], "sin etiqueta")] += 1
    L += ["## Decisión del enrutador × fuente que sí aportó (etiqueta)", "| decidió | v1 | v2 | ambas | ninguna | sin etiqueta |", "|---|---|---|---|---|---|"]
    for fu, c in cruce.items(): L.append(f"| {fu} | " + " | ".join(str(c.get(k, 0)) for k in ("v1", "v2", "ambas", "ninguna", "sin etiqueta")) + " |")
    fallos = [x for x in f if x["id"] in mk and ((x["fuente"] == "conversaciones" and mk[x["id"]] in ("v1", "ambas")) or (x["fuente"] == "carpeta" and mk[x["id"]] in ("v2", "ambas")))]
    sobra = [x for x in f if x["id"] in mk and x["fuente"] == "ambas" and mk[x["id"]] in ("v1", "v2")]
    L += ["", f"- **Faltó una fuente** (el enrutador eligió una sola y la otra aportaba): {len(fallos)}", f"- **Sobró una fuente** (se buscó en las dos y solo una aportó; ahorro posible): {len(sobra)}",
          f"- **Búsqueda sin aporte** (etiqueta «ninguna»): {sum(1 for x in f if mk.get(x['id']) == 'ninguna')}", ""]
    cam = 0
    for a, b in zip(f, f[1:]):
        if a["buscar"] and b["buscar"] and a["fuente"] in ("conversaciones", "carpeta") and b["fuente"] in ("ambas", "conversaciones", "carpeta") and b["fuente"] != a["fuente"] and datetime.datetime.fromisoformat(b["ts"]) - datetime.datetime.fromisoformat(a["ts"]) < datetime.timedelta(minutes=10): cam += 1
    L += [f"- **Cambio de fuente en menos de 10 min** (señal implícita de que la primera no bastó): {cam}", "", "## Motivos (≥ 3 usos) y cómo se etiquetaron", "| motivo | usos | etiquetas |", "|---|---|---|"]
    for mo, n in Counter(x["motivo"] for x in f).most_common():
        if n >= 3: L.append(f"| {mo} | {n} | {dict(Counter(mk[x['id']] for x in f if x['motivo'] == mo and x['id'] in mk)) or '—'} |")
    tar = [m for m in _filas(ETIQUETAS) if m.get("tarea")]; por_id = {x["id"]: x for x in f}
    if tar:
        L += ["", "## Últimas tareas cerradas (qué se usó en cada una)", "| tarea | el enrutador eligió | aportó | motivo |", "|---|---|---|---|"]
        for m in tar[-15:]: x = por_id.get(m["id"], {}); L.append(f"| {m['tarea']} | {x.get('fuente') or '—'} | {m['etiqueta']} | {x.get('motivo', '—')} |")
    L += ["", "## Cómo leerlo", "- Una regla se propone cuando un motivo tiene ≥ 8 usos con etiqueta y ≥ 80 % apunta a la misma fuente; se prueba contra los 288 mensajes de prueba antes de aplicarla y solo se aplica con orden del usuario.",
          "- «Sobró una fuente» repetido en un mismo motivo = candidato a mandar ese motivo a una sola fuente (ahorro); «Faltó una fuente» = candidato a mandarlo a las dos."]
    INFORME.write_text("\n".join(L) + "\n", encoding="utf-8"); os.chmod(INFORME, 0o600); return "\n".join(L)


def _consulta_primero(args):
    """Con --auto o --explica la consulta va primero; si vienen antes las banderas (--auto "…"), se reordena en vez de fallar con «usage» (pasó el 10 y 11-dic, con 2 a 4 reintentos)."""
    if not args or not args[0].startswith("-") or not ({"--auto", "--explica"} & set(args)) or args[0] in ("--etiqueta", "--informe", "--calibracion", "--borrar-uso-enrutador"): return args
    excluir = False
    for i, x in enumerate(args):
        if x.startswith("-"): excluir = x == "--excluir"; continue
        if args[i - 1] in CON_VALOR or (excluir and SESION.match(x)): continue
        return [x] + args[:i] + args[i + 1:]
    return args


def ejecutar(cmd, env=None, msg=None, d=None):
    r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, text=True); sys.stdout.write(r.stdout)
    if d is not None and r.returncode == 0: registrar(msg, d, r.stdout)
    return r.returncode


def main():
    global PRUEBA
    args = sys.argv[1:]; PRUEBA = "--prueba" in args; args = _consulta_primero([x for x in args if x != "--prueba"])
    msg = d = None
    if args[:1] == ["--informe"]: print(informe()); return 0
    if args[:1] == ["--calibracion"]:
        import calibrar_enrutador as CAL; print(CAL.estado(_filas(USO), _filas(ETIQUETAS))); return 0
    if args[:1] == ["--etiqueta"]:
        r = args[1:]; cid = r[r.index("--id") + 1] if "--id" in r and r.index("--id") + 1 < len(r) else None
        if "--id" in r: del r[r.index("--id"):r.index("--id") + 2]
        print(etiquetar(r[0] if r else "", " ".join(r[1:]), cid)); return 0
    if args[:1] == ["--borrar-uso-enrutador"]:
        for x in (USO, ETIQUETAS, ULTIMA, INFORME): x.unlink(missing_ok=True)
        print("Registro del enrutador borrado."); return 0
    if args and args[0].startswith("--") and args[0] not in ("--solo", "--k-conv", "--excluir", "--urgente", "--ligero") and not ({"--auto", "--explica"} & set(args)):
        print(f"Opción desconocida «{args[0]}». Para decir qué fuente aportó a la tarea: --etiqueta v1|v2|ambas|ninguna|prueba <tarea> [--id ID]; para buscar: \"<consulta>\" --auto.", file=sys.stderr); return 2
    if ("--auto" in args or "--explica" in args) and args and not args[0].startswith("-"):
        import enrutar_busqueda as E
        crudo = "--mensaje" in args  # sin --mensaje la entrada es la consulta reescrita por Claude con la receta (00B): no se descarta por corta ni se recorta
        msg, resto = args[0], [x for x in args[1:] if x not in ("--auto", "--explica", "--mensaje")]; d = E.decidir(msg) if crudo else E.decidir_consulta(msg)
        if os.environ.get("BUSCADOR_CALIBRACION", "1") != "0":  # el enrutador arranca buscando en las dos y se calibra regla por regla con las etiquetas (calibrar_enrutador.py)
            import calibrar_enrutador as CAL; d = CAL.aplicar(d, _filas(USO), _filas(ETIQUETAS))
        if {"--urgente", "--ligero"} & set(resto) and not d["urgente"]:  # una bandera explícita (--urgente o --ligero) manda aunque vaya --auto; antes se descartaba
            d = {**d, "urgente": True, "motivo": d["motivo"] + " · urgente por bandera"}
        if "--explica" in args: print(json.dumps(d, ensure_ascii=False, indent=1)); return 0
        if not d["buscar"]:
            registrar(msg, d); print(f"No hace falta buscar: {d['motivo']}.")
            if d.get("siguiente"): print("→ " + d["siguiente"])
            return 0
        tam = f"{d['k']} de carpeta + {d.get('k_conv') or d['k']} de conversaciones" if d['fuente'] == "ambas" else f"{d.get('k_conv') or d['k'] if d['fuente'] == 'conversaciones' else d['k']}"
        print(f"[enrutador] {d['fuente']} · {tam} resultados{' · rutas' if d['rutas'] else ''}{' · urgente' if d['urgente'] else ''} · ≈ {d['tokens_aprox']} tokens · {d['motivo']}", file=sys.stderr)
        if d["rutas"]: return ejecutar([sys.executable, "-I", str(AQUI / "buscar.py"), d.get("consulta", msg), "--rutas", "-k", "5"], msg=msg, d=d)
        args = [d.get("consulta", msg), "-k", str(d["k"])] + (["--k-conv", str(d["k_conv"])] if d.get("k_conv") else []) + ([] if d["fuente"] == "ambas" else ["--solo", d["fuente"]]) + (["--urgente"] if d["urgente"] else []) + [x for x in resto if x not in ("--urgente", "--ligero")]
    py = PROF.joinpath("venv", *("Scripts", "python.exe") if os.name == "nt" else ("bin", "python"))
    if not py.exists(): print("[ALTO] falta el entorno de modelos (~/.memoria-local/profundo/venv); prepáralo con preparar_profundo.py.", file=sys.stderr); return 2
    aislar = bs._aislante()
    if aislar is None and not os.environ.get("BUSCADOR_PERMITIR_SIN_SANDBOX"):
        print("[ALTO] no hay forma de aislar la red a nivel de sistema: por seguridad no se corren los modelos.", file=sys.stderr); return 4
    return ejecutar((aislar or []) + [str(py), "-I", str(AQUI / "buscar_todo_modelos.py")] + args, env=dict(os.environ, BUSCADOR_SESIONES_EN_PROFUNDO="1"), msg=msg, d=d)


if __name__ == "__main__":
    sys.exit(main())
