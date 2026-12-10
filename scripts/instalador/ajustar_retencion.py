"""Paso del instalador del brain (Clon2, 2026-12-09): conservar TODAS las conversaciones de Claude Code.
Claude Code borra al iniciar las conversaciones (~/.claude/projects/*/*.jsonl y sus carpetas) más viejas que `cleanupPeriodDays`
(por defecto 30 días; mínimo 1; 0 da error de validación desde la v2.1.89; no existe un valor oficial de «nunca»).
Este paso lo sube a 36500 días (100 años) en la configuración del usuario.
Reglas: respaldo con fecha antes de escribir; mezcla sin tocar otras claves; nunca baja un valor ya mayor; si el JSON está roto
se detiene sin escribir; avisa si la configuración administrada (managed settings, la pone TI) fija un valor menor, porque esa manda.
Uso: python3 ajustar_retencion.py [--revisar]   (--revisar solo informa, no escribe)"""
import datetime, json, os, platform, shutil, sys
from pathlib import Path
DIAS = 36500
def base():
    return Path(os.environ["CLAUDE_CONFIG_DIR"]) if os.environ.get("CLAUDE_CONFIG_DIR") else Path.home() / ".claude"
def administradas():
    if os.environ.get("BRAIN_PRUEBA_MANAGED"): return [Path(os.environ["BRAIN_PRUEBA_MANAGED"])]  # solo para pruebas
    s = platform.system()
    if s == "Darwin": return [Path("/Library/Application Support/ClaudeCode/managed-settings.json")]
    if s == "Windows": return [Path(r"C:\Program Files\ClaudeCode\managed-settings.json")]
    return [Path("/etc/claude-code/managed-settings.json")]
def main(revisar=False):
    ruta = base() / "settings.json"; datos = {}
    if ruta.exists():
        try: datos = json.loads(ruta.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError as e:
            print(f"🔴 {ruta} no es JSON válido ({e}); no lo toco. Corrígelo y vuelve a correr este paso."); return 2
        if not isinstance(datos, dict): print(f"🔴 {ruta} no es un objeto JSON; no lo toco."); return 2
    actual = datos.get("cleanupPeriodDays")
    for m in administradas():
        try:
            v = json.loads(m.read_text(encoding="utf-8")).get("cleanupPeriodDays")
            if isinstance(v, int) and v < DIAS: print(f"🟡 La configuración administrada {m} fija cleanupPeriodDays={v} y manda sobre la tuya: pide a TI que lo suba o activa el archivo de respaldo de conversaciones.")
        except (OSError, json.JSONDecodeError, AttributeError): pass
    if isinstance(actual, int) and actual >= DIAS:
        print(f"🟢 cleanupPeriodDays ya está en {actual}: no cambio nada."); return 0
    print(f"cleanupPeriodDays: {actual if actual is not None else 'sin definir (30 días por defecto)'} → {DIAS}")
    if revisar: return 0
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if ruta.exists():
        bak = ruta.with_name(f"settings.json.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}"); shutil.copy2(ruta, bak); print(f"respaldo: {bak}")
    datos["cleanupPeriodDays"] = DIAS; tmp = ruta.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(datos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"); os.replace(tmp, ruta)
    print(f"🟢 Listo: {ruta} conserva las conversaciones {DIAS} días (efecto desde el próximo inicio de Claude Code)."); return 0
if __name__ == "__main__": sys.exit(main("--revisar" in sys.argv))
