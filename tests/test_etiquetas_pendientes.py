"""Pruebas del recordatorio de etiquetas pendientes (etiquetas_pendientes.py) con un registro ficticio en una carpeta temporal; sin red, sin tocar tu registro.
Uso: python3 -I tests/test_etiquetas_pendientes.py"""
import datetime, json, os, subprocess, sys, tempfile
from pathlib import Path
HOOK = Path(__file__).resolve().parents[1] / "scripts/buscador/etiquetas_pendientes.py"
F = 0
def ok(c, t):
    global F; F += not c; print("OK   " if c else "FALLA", t)
with tempfile.TemporaryDirectory() as d:
    uso = Path(d) / "uso"; uso.mkdir(); ahora = datetime.datetime.now().isoformat(timespec="seconds")
    (uso / "uso_enrutador.jsonl").write_text("\n".join(json.dumps(x) for x in [
        {"id": "20990101T000000-aaaa", "ts": ahora, "buscar": True, "sesion": "S1"},
        {"id": "20990101T000001-bbbb", "ts": ahora, "buscar": True, "sesion": "S2"},
        {"id": "20990101T000002-cccc", "ts": ahora, "buscar": False, "sesion": "S1"}]) + "\n", encoding="utf-8")
    env = {**os.environ, "BUSCADOR_HOME": d}
    def hook(ent): return subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(ent), capture_output=True, text=True, env=env)
    r = hook({"session_id": "S1"}); ok(r.returncode == 0 and "aaaa" in r.stdout and "bbbb" not in r.stdout and "cccc" not in r.stdout, "recuerda solo las búsquedas sin etiqueta de ESTA conversación")
    r = hook({"session_id": "S1", "source": "compact"}); ok(r.stdout.startswith("🔖 Tras compactar"), "tras compactar lo dice")
    (uso / "uso_enrutador_etiquetas.jsonl").write_text(json.dumps({"id": "20990101T000000-aaaa", "etiqueta": "v1"}) + "\n", encoding="utf-8")
    r = hook({"session_id": "S1"}); ok(r.returncode == 0 and r.stdout == "", "ya etiquetada: no imprime nada")
    r = hook({}); ok(r.returncode == 0 and r.stdout == "", "sin conversación: no imprime nada")
    r = subprocess.run([sys.executable, "-I", str(HOOK)], input="no es json", capture_output=True, text=True, env=env); ok(r.returncode == 0, "entrada rota: sale con 0 (nunca rompe el mensaje)")
print("\n" + ("TODO OK" if not F else f"{F} FALLAS")); sys.exit(1 if F else 0)
