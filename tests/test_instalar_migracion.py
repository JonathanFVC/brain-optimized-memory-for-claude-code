"""Prueba de la actualización desde una versión anterior: instala encima de una instalación vieja (con «marca») en una carpeta personal ficticia
y comprueba que el instalador migra el registro, quita el hook viejo, retira marcas_pendientes.py, actualiza el bloque de CLAUDE.md y la guía vieja,
y no toca lo tuyo. Sin red; no toca tu carpeta personal ni tu registro (corre la instalación completa en Ultra ligero: unos segundos).
Uso: python3 -I tests/test_instalar_migracion.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]; F = 0
def ok(c, t):
    global F; F += not c; print("OK   " if c else "FALLA", t)
with tempfile.TemporaryDirectory() as d:
    casa, P = Path(d) / "casa", Path(d) / "proyecto"; ML = casa / ".memoria-local"; casa.mkdir()
    (P / "scripts/buscador").mkdir(parents=True); (P / "scripts/buscador/marcas_pendientes.py").write_text("# versión anterior\n", encoding="utf-8")
    (P / ".claude").mkdir(); hv = f"{P}/scripts/buscador/marcas_pendientes.py"
    (P / ".claude/settings.json").write_text(json.dumps({"hooks": {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": f'python3 -I "{hv}" 2>/dev/null || true'}, {"type": "command", "command": "echo hook-mio"}]}],
        "SessionStart": [{"matcher": "compact", "hooks": [{"type": "command", "command": "python3", "args": ["-I", f"{P}/scripts/buscador/hook_seguro.py", hv]}]}]}}), encoding="utf-8")
    (P / "CLAUDE.md").write_text("Lo mío de arriba.\n\n<!-- memoria-local: inicio -->\nCuando se cumpla la tarea, usa --marca v1.\n<!-- memoria-local: fin -->\n\nLo mío de abajo.\n", encoding="utf-8")
    (P / "docs").mkdir(); (P / "docs/criterio-busqueda.md").write_text("Versión vieja: --marca v1\n", encoding="utf-8"); (P / "docs/mis-notas.md").write_text("Mis notas: --marca\n", encoding="utf-8")
    (ML / "uso").mkdir(parents=True)
    (ML / "uso/uso_enrutador_marcas.jsonl").write_text(json.dumps({"id": "A", "marca": "v1", "tarea": "x", "ts": "2026-01-01T00:00:00"}) + "\n\n", encoding="utf-8")
    (ML / "uso/uso_enrutador_etiquetas.jsonl").write_text(json.dumps({"id": "B", "etiqueta": "v2", "tarea": "y", "ts": "2026-02-01T00:00:00"}) + "\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CLAUDE_PROJECT_DIR")}
    env.update(HOME=str(casa), USERPROFILE=str(casa), BUSCADOR_HOME=str(ML), BUSCADOR_TEMAS=os.devnull)
    def instalar(*extra): return subprocess.run([sys.executable, "-I", str(REPO / "instalar.py"), "--proyecto", str(P), "--sin-retencion", *extra], cwd=REPO, capture_output=True, text=True, env=env, timeout=900)
    r = instalar("--aplicar"); salida = r.stdout + r.stderr
    ok(r.returncode == 0 and "Instalación completa y verificada" in r.stdout, "instala encima de la versión anterior y termina verificada" + ("" if r.returncode == 0 else "\n" + salida[-2000:]))
    ok("quitar 2 hooks de una versión anterior" in r.stdout and "retirar scripts/buscador/marcas_pendientes.py" in r.stdout and "migrar tu registro de uso" in r.stdout, "el plan dice lo que migra")
    ok(not (P / "scripts/buscador/marcas_pendientes.py").exists() and (P / "scripts/buscador/etiquetas_pendientes.py").exists(), "retira marcas_pendientes.py y deja etiquetas_pendientes.py")
    ok(any(P.glob("scripts/buscador.bak-*/marcas_pendientes.py")), "el script viejo queda en el respaldo, fuera de la carpeta del buscador")
    s = (P / ".claude/settings.json").read_text(encoding="utf-8")
    ok("marcas_pendientes" not in s and "etiquetas_pendientes.py" in s and "echo hook-mio" in s and any((P / ".claude").glob("settings.json.bak-*")), "hooks: quita los viejos (las dos formas), pone el nuevo, conserva el tuyo y respalda")
    t = (P / "CLAUDE.md").read_text(encoding="utf-8")
    ok(t.startswith("Lo mío de arriba.") and t.rstrip().endswith("Lo mío de abajo.") and "--marca" not in t and "--etiqueta" in t and any(P.glob("CLAUDE.md.bak-*")), "CLAUDE.md: cambia solo el bloque y respalda")
    ok((P / "docs/criterio-busqueda.md").read_text(encoding="utf-8") == (REPO / "docs/criterio-busqueda.md").read_text(encoding="utf-8") and any(P.glob("docs/criterio-busqueda.md.bak-*")), "actualiza la guía vieja copiada a docs/ y la respalda")
    ok((P / "docs/mis-notas.md").read_text(encoding="utf-8") == "Mis notas: --marca\n", "no toca tus notas")
    reg = ML / "uso/uso_enrutador_etiquetas.jsonl"; filas = [json.loads(l) for l in reg.read_text(encoding="utf-8").splitlines() if l.strip()]
    ok([x["id"] for x in filas] == ["A", "B"] and all(x.get("etiqueta") and "marca" not in x for x in filas), "registro: une las etiquetas viejas y las nuevas, con el campo «etiqueta»")
    ok(not (ML / "uso/uso_enrutador_marcas.jsonl").exists() and any(ML.glob("uso/uso_enrutador_marcas.jsonl.bak-*")), "el registro viejo queda solo como respaldo")
    ok(os.name == "nt" or (reg.stat().st_mode & 0o777) == 0o600, "el registro queda privado (600)")
    r = instalar(); migra = [l for l in r.stdout.splitlines() if any(x in l for x in ("migrar", "retirar", "quitar", "actualizar el bloque", "actualizar docs/"))]
    ok(r.returncode == 0 and not migra, "otra vez: ya no hay nada que migrar" + ("" if not migra else "\n" + "\n".join(migra)))
print("\n" + ("TODO OK" if not F else f"{F} FALLAS")); sys.exit(1 if F else 0)
