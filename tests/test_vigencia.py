"""Pruebas de la marca de vigencia «SUPERADO» (buscar.py) y del revisor (vigencia_revisar.py) con documentos ficticios; sin modelos, sin red, sin tocar tu índice.
Uso: python3 -I tests/test_vigencia.py"""
import importlib.util, subprocess, sys, tempfile
from pathlib import Path
AQUI = Path(__file__).resolve().parents[1] / "scripts/buscador"
sp = importlib.util.spec_from_file_location("buscar", AQUI / "buscar.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
F = 0
def ok(c, t):
    global F; F += not c; print("OK   " if c else "FALLA", t)
DOC = """# Guía de reportes
> **Resumen:** dónde vive cada reporte.

## A. Servidor
> ⚠️ **SUPERADO (2026-11-10):** el servidor vigente es `rep-nuevo`. Vigente en `docs/servidores.md`.
- **Servidor:** rep-viejo
- **Usuario:** lector (sigue vigente)

## B. Reporte semanal
> ⚠️ **SUPERADO TODA LA SECCIÓN (2026-12-01):** el reporte semanal se retiró. Vigente en `docs/reportes.md`.
- se manda los lunes
- lleva tres hojas

## C. Tabla
| reporte | dueño |
|---|---|
| ventas ⚠️ **SUPERADO (2026-11-10): ya no se usa** | equipo A |
| visitas | equipo B |

## D. Formato en código
Una marca se escribe así: `> ⚠️ **SUPERADO (fecha):** …` (en código no cuenta).
- renglón normal
"""
HIST = "# ABC-123 historia\n> **Resumen:** historia.\n\n> ⚠️ **SUPERADO EN PARTE (2026-12-02):** el reporte se movió. Vigente en `docs/reportes.md`.\n\n## Pasos\n- algo viejo\n"
def tags(nombre, texto):
    return [(enc.startswith(B.TAG_PARTE) and "parte") or (enc.startswith(B.TAG_SUP) and "sup") or "limpio" for _, _, enc, _ in B.trozos_md(nombre, texto)], B.trozos_md(nombre, texto)
t, tr = tags("docs/guia.md", DOC)
cuerpo = {i: b for i, (_, _, _, b) in enumerate(tr)}
i_srv = next(i for i, b in cuerpo.items() if "rep-viejo" in b); i_usr = next(i for i, b in cuerpo.items() if "lector" in b)
ok(t[i_srv] == "sup" and t[i_usr] == "limpio", "marca sola: tacha solo el renglón que sigue; el siguiente queda limpio")
ok(all(t[i] == "sup" for i, b in cuerpo.items() if "los lunes" in b or "tres hojas" in b), "TODA LA SECCIÓN: tacha la sección completa")
ok(t[next(i for i, b in cuerpo.items() if "ventas" in b)] == "sup" and t[next(i for i, b in cuerpo.items() if "visitas" in b)] == "limpio", "marca dentro de una fila: solo esa fila")
ok(t[next(i for i, b in cuerpo.items() if "renglón normal" in b)] == "limpio", "una marca dentro de código en línea no cuenta")
t2, _ = tags("docs/abc-123-historia.md", HIST); ok(t2 and all(x == "parte" for x in t2), "aviso «SUPERADO EN PARTE» arriba: etiqueta todo el documento")
ok(B.linea_marca(cuerpo[i_srv]).startswith("⚠️ **SUPERADO (2026-11-10):**"), "al mostrar, la línea de la marca sale completa (dice qué es lo vigente)")
with tempfile.TemporaryDirectory() as d:
    raiz = Path(d) / "proy"; (raiz / "docs").mkdir(parents=True); (raiz / "docs/guia.md").write_text(DOC, encoding="utf-8")
    def rev(*a): return subprocess.run([sys.executable, "-I", str(AQUI / "vigencia_revisar.py"), "--raiz", str(raiz), "--db", str(Path(d) / "i.db"), *a], capture_output=True, text=True)
    r = rev("--verificar"); ok(r.returncode == 0 and "0 problemas" in r.stdout, "--verificar: marcas bien puestas dan 0 problemas")
    (raiz / "docs/mal.md").write_text("# Mal\n\n## S\n- uno\n> ⚠️ **SUPERADO TODA LA SECCIÓN (2026-12-02):** a media sección. Vigente en `x.md`.\n- dos\n> ⚠️ **SUPERADO:** sin fecha. Vigente en `x.md`.\n- tres\n", encoding="utf-8")
    r = rev("--verificar"); ok(r.returncode == 1 and "debajo del encabezado" in r.stdout and "sin fecha" in r.stdout, "--verificar: detecta sección a medias y marca sin fecha (sale con 1)")
    (raiz / "docs/mal.md").unlink(); (raiz / "docs/notas.md").write_text("# Notas\n- el servidor es rep-viejo\n- antes era rep-viejo, ya no\n", encoding="utf-8")
    r = rev("--viejo", "rep-viejo"); ok("docs/notas.md:L2" in r.stdout and "docs/guia.md" not in r.stdout.split("Ya aclaran")[0], "--viejo: lista el renglón sin marca y no el ya marcado")
print("\n" + ("TODO OK" if not F else f"{F} FALLAS")); sys.exit(1 if F else 0)
