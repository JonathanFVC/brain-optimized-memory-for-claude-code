"""Revisor de vigencia (2026-12-14): al cerrar una trazabilidad, ¿en qué otros lugares de la carpeta sigue escrita la versión vieja?

Uso:  python3 -I scripts/buscador/vigencia_revisar.py --viejo "ventas_bronze" [--viejo "otro término"] [--vigente "ventas_silver"] [--raiz DIR] [--db ARCHIVO.db]
      python3 -I scripts/buscador/vigencia_revisar.py --verificar [--resumen]   (revisa las marcas ya puestas: alcance real y problemas)

- Busca en el índice de la carpeta (el mismo de buscar.py; se sincroniza antes) los trozos que mencionan lo viejo y, dentro de cada
  archivo, el renglón exacto. No cambia nada: lista candidatos para que Claude decida y ponga la marca (ver buscar.py, «MARCA DE VIGENCIA»).
- Omite lo que ya es respaldo o historia por diseño: trozos ya marcados [SUPERADO], `respaldos/`, changelog, historial de directivas,
  y el historial de cambios. Un renglón que ya menciona lo vigente (--vigente) o que dice «ya no», «antes», «se dio de baja»,
  «superad…» se muestra aparte como «ya aclara»: casi siempre no hay que tocarlo.
- Orden: primero lo que la gente consulta como «cómo es hoy» (.context/, guías de docs/ sin ticket), luego docs de tickets y al final
  scripts y entregables.
"""
import argparse
import importlib.util
import os
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("buscar_v1", AQUI / "buscar.py")
B = importlib.util.module_from_spec(sp)
sp.loader.exec_module(B)

HISTORIA = re.compile(r"^(respaldos/|\.context/changelog\.md$|\.context/directivas-historial\.md$)")
ACLARA = re.compile(r"ya no|antes|se dio de baja|dado de baja|superad|retirad|reemplaz|sustitu|obsolet|vieja|viejo|ya no existe", re.I)
TICKET = re.compile(r"^docs/[a-z]+-\d+", re.I)  # docs de tickets (abc-123-…): historia


def peso(p):
    """0-1 dicen «cómo es hoy» (.context/, guías de docs/); 2 historia en markdown (tickets, docs con fecha, entregables .md);
    3 scripts, datos y binarios (no llevan marca: son la evidencia de lo que se corrió)."""
    if not p.endswith(".md"):
        return 3
    if p.startswith(".context/"):
        return 0
    if p.startswith("docs/") and not TICKET.match(p) and not re.search(r"\d{4}-\d{2}-\d{2}", p):
        return 1
    return 2


FECHA = re.compile(r"\((\d{4}-\d{2}-\d{2})")
SALTAR_DIR = {".git", "node_modules", "__pycache__", ".venv", "venv", "respaldos"}


def verificar(raiz, resumen=False):
    """Revisa cada marca de vigencia puesta en los .md de la carpeta: qué alcance tiene de verdad (renglón, sección o doc) y si
    tiene un problema que la deja sin efecto o la vuelve ambigua. No cambia nada."""
    import os
    tipos = {"renglón": 0, "sección": 0, "aviso de doc": 0}; graves, leves, archivos = [], [], 0
    for d, dirs, fs in os.walk(raiz):
        dirs[:] = [x for x in dirs if x not in SALTAR_DIR and not x.startswith(".") or x == ".context"]
        for f in fs:
            if not f.endswith(".md"):
                continue
            rel = os.path.relpath(os.path.join(d, f), raiz)
            if HISTORIA.match(rel) or any(x.search(rel) for x in B.EXCLUIR_RUTAS):
                continue
            try:
                L = Path(raiz, rel).read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            fence, hay = False, False
            for i, l in enumerate(L):
                if l.strip().startswith("```"):
                    fence = not fence
                if fence or not B.es_marca(B.MARCA, l):
                    continue
                hay = True; donde = f"{rel}:{i + 1}"
                sig = next((x for x in L[i + 1:] if x.strip()), "")
                if B.es_marca(B.MARCA_PARTE, l):
                    tipos["aviso de doc"] += 1
                    if i >= 12:
                        graves.append(f"{donde}  aviso «SUPERADO EN PARTE» fuera de las primeras 12 líneas: no etiqueta el doc")
                elif B.es_marca(B.MARCA_SECCION, l):
                    tipos["sección"] += 1
                    prev = next((x for x in reversed(L[:i]) if x.strip()), "")
                    if not prev.lstrip().startswith("#"):
                        graves.append(f"{donde}  «TODA LA SECCIÓN» no está debajo del encabezado: la sección queda a medias")
                else:
                    tipos["renglón"] += 1
                    if B.es_marca(B.MARCA_SOLA, l) and (i + 1 >= len(L) or not L[i + 1].strip() or L[i + 1].lstrip().startswith("#") or B.es_marca(B.MARCA, L[i + 1])):
                        graves.append(f"{donde}  marca sola sin renglón pegado debajo: no tacha nada (ponla justo antes del renglón viejo)")
                if not FECHA.search(l):
                    graves.append(f"{donde}  marca sin fecha (AAAA-MM-DD)")
                if (B.es_marca(B.MARCA_SOLA, l) or B.es_marca(B.MARCA_PARTE, l)) and not re.search(r"vigente en|ver `|`[^`]+\.(md|py|sql|tsv)`", l, re.I):
                    leves.append(f"{donde}  sin puntero a lo vigente («Vigente en `<ruta>`»)")
            archivos += hay
    n = sum(tipos.values())
    print(f"Vigencia (verificar): {n} marcas en {archivos} archivos ({tipos['renglón']} de renglón, {tipos['sección']} de sección, "
          f"{tipos['aviso de doc']} avisos de doc); {len(graves)} problemas; {len(leves)} sin puntero")
    for g in graves:
        print("  ✖ " + g)
    if not resumen:
        for g in leves[:60]:
            print("  · " + g)
        if len(leves) > 60:
            print(f"  · … {len(leves) - 60} más")
    return 1 if graves else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--viejo", action="append", help="término o frase de la versión vieja (se puede repetir)")
    ap.add_argument("--verificar", action="store_true", help="revisa las marcas ya puestas (alcance y problemas) en vez de buscar lo viejo")
    ap.add_argument("--resumen", action="store_true", help="con --verificar: solo el resumen y los problemas")
    ap.add_argument("--vigente", action="append", default=[], help="término de la versión vigente: un renglón que ya lo dice no se toca")
    ap.add_argument("--raiz", default=str(AQUI.parents[1]))
    ap.add_argument("--db", default=os.environ.get("BUSCADOR_DB", str(Path(os.environ.get("BUSCADOR_HOME") or Path.home() / ".memoria-local") / "index.db")))
    ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args()
    raiz = Path(a.raiz).resolve()
    if a.verificar:
        return verificar(raiz, a.resumen)
    if not a.viejo:
        ap.error("falta --viejo (o usa --verificar)")
    con = B.abrir(a.db)
    B.sincronizar(con, raiz)
    viejos = [re.compile(r"(?<!\w)" + re.escape(v) + r"(?!\w)" if re.match(r"\w", v) and re.search(r"\w$", v) else re.escape(v), re.I) for v in a.viejo]   # palabra completa: `ventas_bronze` no coincide dentro de `copia_ventas_bronze`
    vigentes = [re.compile(re.escape(v), re.I) for v in a.vigente]
    rutas = {}
    for v in a.viejo:
        toks = [t for t in re.findall(r"\w+", B.quitar_acentos(v.lower())) if len(t) > 1]
        if not toks:
            continue
        q = " ".join(f'"{t}"' for t in toks)
        for p, enc in con.execute("SELECT path, heading FROM chunks WHERE chunks MATCH ?", (q,)):
            if HISTORIA.match(p):
                continue
            rutas.setdefault(p, set()).add(enc.startswith(B.TAG_SUP))
    pendientes, aclaran = [], []
    for p in sorted(rutas, key=lambda x: (peso(x), x)):
        try:
            L = (raiz / p).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        prev = ""
        for n, l in enumerate(L, 1):
            if any(r.search(l) for r in viejos) and not B.MARCA.search(l) and not (B.MARCA.search(prev) and not B.MARCA_PARTE.search(prev)):
                fila = (p, n, l.strip()[:220])
                (aclaran if (ACLARA.search(l) or any(r.search(l) for r in vigentes)) else pendientes).append(fila)
            prev = l
    por = {}
    for p, n, t in pendientes:
        por.setdefault(p, []).append((n, t))
    # cubierto = el doc ya trae en sus primeras 12 líneas un aviso «SUPERADO EN PARTE» que habla de ESTE cambio (menciona lo viejo o lo vigente);
    # un aviso de otro cambio no lo cubre
    con_aviso = {p for p in por if any(B.es_marca(B.MARCA_PARTE, l) and any(r.search(l) for r in viejos + vigentes)
                                       for l in (raiz / p).read_text(encoding="utf-8", errors="replace").splitlines()[:12])}
    print(f"Lo viejo ({' | '.join(a.viejo)}) sigue escrito sin marca en {len(por) - len(con_aviso)} archivos "
          f"({sum(len(por[p]) for p in por if p not in con_aviso)} renglones); otros {len(con_aviso)} ya tienen aviso de doc de este cambio.")
    hoy = [p for p in por if peso(p) <= 1 and p not in con_aviso]
    hist = [p for p in por if peso(p) == 2 and p not in con_aviso]
    otros = [p for p in por if peso(p) == 3 and p not in con_aviso]
    print(f"\nA) Dicen «cómo es hoy» ({len(hoy)}): corregir el renglón con lo vigente o ponerle la marca «SUPERADO» al renglón:")
    for p in hoy:
        for n, t in por[p][:4]:
            print(f"  {p}:L{n}  {t}")
        if len(por[p]) > 4:
            print(f"  {p}: … {len(por[p]) - 4} renglones más")
    print(f"\nB) Historia en markdown: tickets, docs con fecha, entregables ({len(hist)}): NO reescribir; un aviso «SUPERADO EN PARTE» arriba del doc:")
    for p in hist[: a.max]:
        n, t = por[p][0]
        print(f"  {p} ({len(por[p])} renglones; p. ej. L{n}: {t[:120]})")
    if otros:
        print(f"\nC) Scripts, datos y binarios ({len(otros)}, {sum(len(por[p]) for p in otros)} renglones): no se tocan (son la evidencia de lo que se corrió).")
    if con_aviso:
        print(f"\nYa tienen aviso «SUPERADO EN PARTE» de este cambio ({len(con_aviso)}; no se tocan): {', '.join(sorted(con_aviso)[:8])}")
    if aclaran:
        print(f"Ya aclaran que cambió ({len(aclaran)}; casi siempre no se tocan):")
        for p, n, t in aclaran[:10]:
            print(f"  {p}:L{n}  {t[:160]}")


if __name__ == "__main__":
    sys.exit(main())
