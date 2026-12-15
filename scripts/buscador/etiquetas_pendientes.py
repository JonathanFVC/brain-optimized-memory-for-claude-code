"""ETIQUETAS PENDIENTES (2026-12-11): hook de Claude Code para que la etiqueta de una búsqueda no se olvide.
Corre en UserPromptSubmit (cada mensaje) y en SessionStart con matcher «compact» (justo después de compactar). Lee del registro local
(~/.memoria-local/uso, o BUSCADOR_HOME/uso) qué búsquedas de ESTA conversación no tienen etiqueta y lo recuerda en una línea, que Claude Code agrega al contexto.
Cómo sabe de qué conversación es cada búsqueda: desde el 2026-12-11 buscar_todo.py guarda CLAUDE_CODE_SESSION_ID («sesion»); las anteriores
se reconocen por su línea «[registro] búsqueda <id>» en la salida de un buscar_todo.py --auto dentro del transcript de esta conversación.
Solo lectura, biblioteca estándar, sin red; nunca bloquea ni falla (sale 0 aunque algo salga mal). Sin búsquedas pendientes no imprime nada."""
import datetime, json, os, re, sys
from pathlib import Path

DATOS = Path(os.environ.get("BUSCADOR_HOME") or Path.home() / ".memoria-local") / "uso"; USO = DATOS / "uso_enrutador.jsonl"; ETIQUETAS = DATOS / "uso_enrutador_etiquetas.jsonl"
DIAS = 14; MAX = 3  # solo búsquedas de los últimos 14 días; se listan hasta 3
REG = re.compile(r"\[registro\] búsqueda (\d{8}T\d{6}-[0-9a-f]{4})"); CMD = "python3 -I scripts/buscador/buscar_todo.py"
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def filas(ruta):
    try: return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError): return []


def legado(transcript, ids):
    """Ids sin «sesion» que esta conversación lanzó: los que aparecen en la salida de un buscar_todo.py --auto suyo (no en cualquier texto)."""
    usos, hall = set(), set()
    try:
        with open(transcript, encoding="utf-8", errors="ignore") as fh:
            for l in fh:
                if "buscar_todo" not in l and "[registro]" not in l: continue
                try: c = (json.loads(l).get("message") or {}).get("content")
                except ValueError: continue
                for b in c if isinstance(c, list) else []:
                    if not isinstance(b, dict): continue
                    if b.get("type") == "tool_use":
                        cmd = str((b.get("input") or {}).get("command", ""))
                        if re.search(r"buscar_todo\.py\b", cmd) and "--auto" in cmd and "--etiqueta" not in cmd: usos.add(b.get("id"))
                    elif b.get("type") == "tool_result" and b.get("tool_use_id") in usos:
                        t = b.get("content"); t = t if isinstance(t, str) else json.dumps(t, ensure_ascii=False)
                        hall.update(i for i in REG.findall(t) if i in ids)
    except OSError: pass
    return hall


def fecha(ts):
    try: t = datetime.datetime.fromisoformat(ts); return f"{t.day}-{MESES[t.month - 1]} {t:%H:%M}"
    except ValueError: return ts


def pendientes(ses, transcript=None):
    etiquetadas = {m.get("id") for m in filas(ETIQUETAS)}
    desde = (datetime.datetime.now() - datetime.timedelta(days=DIAS)).isoformat(timespec="seconds")
    cand = [u for u in filas(USO) if u.get("buscar") and u.get("ts", "") >= desde and u.get("id") not in etiquetadas]
    sin_ses = {u["id"] for u in cand if not u.get("sesion")}
    leg = legado(transcript, sin_ses) if sin_ses and transcript else set()
    return [u for u in cand if u.get("sesion") == ses or u["id"] in leg]


def texto(pend, compactada=False):
    lista = ", ".join(f"{u['id']} ({fecha(u['ts'])})" for u in pend[-MAX:]) + (f" y {len(pend) - MAX} más" if len(pend) > MAX else "")
    que = "la búsqueda" if len(pend) == 1 else f"{len(pend)} búsquedas"
    return (f"🔖 {'Tras compactar, sigue' if compactada else 'Sigue'} pendiente etiquetar {que} de esta conversación: {lista}. "
            f"Etiquétala en cuanto se cumplan los criterios de su tarea (o si la tarea se cierra): `{CMD} --etiqueta v1|v2|ambas|ninguna \"<tarea>\" --id <id>` "
            "(v1 = carpeta, v2 = conversaciones; «ninguna» también se etiqueta; si fue comprobación o prueba: `--etiqueta prueba`).")


def main():
    try:
        try: ent = json.loads(sys.stdin.read() or "{}")
        except ValueError: ent = {}
        ses = ent.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID")
        if not ses or not USO.exists(): return 0
        pend = sorted(pendientes(ses, ent.get("transcript_path")), key=lambda u: u.get("ts", ""))
        if pend: print(texto(pend, ent.get("source") == "compact"))
    except Exception: pass  # un recordatorio nunca debe romper el mensaje del usuario
    return 0


if __name__ == "__main__":
    sys.exit(main())
