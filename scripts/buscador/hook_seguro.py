"""Envoltorio de hooks que nunca estorba (pensado para Windows, donde los hooks corren sin shell o en PowerShell, sin `>/dev/null || true`).
- Siempre sale con 0: un hook que sale con 2 descarta el mensaje del usuario (UserPromptSubmit) o bloquea la acción.
- `--callado`: no imprime nada (en SessionStart y UserPromptSubmit lo que sale por stdout entra al contexto de Claude); el detalle va a ~/.memoria-local/hooks.log.
- Sin `--callado`: reenvía la entrada (stdin) al script y su salida estándar (el contexto intencional, p. ej. las directivas afines).
Uso:  python -I -X utf8 hook_seguro.py [--callado] <script.py> [argumentos…]
Hook wrapper that never gets in the way: always exits 0; with --callado prints nothing."""
import os, subprocess, sys
from pathlib import Path


def main():
    a = sys.argv[1:]; callado = bool(a) and a[0] == "--callado"; a = a[1:] if callado else a
    if not a: return
    entrada = b""
    if sys.stdin is not None and not sys.stdin.isatty():  # Claude Code manda el JSON del evento y cierra la entrada; por si no la cierra, se espera 5 s como máximo
        import threading
        caja = []; hilo = threading.Thread(target=lambda: caja.append(sys.stdin.buffer.read()), daemon=True); hilo.start(); hilo.join(5)
        entrada = caja[0] if caja else b""
    try:
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", *a], input=entrada, capture_output=True, timeout=600)
        sale, err, cod = r.stdout, r.stderr, r.returncode
    except Exception as e:  # noqa: BLE001 — un hook jamás debe romper la sesión
        sale, err, cod = b"", str(e).encode(), -1
    if not callado and sale:
        sys.stdout.buffer.write(sale); sys.stdout.flush()
    if cod or err:
        try:
            ml = Path(os.environ.get("BUSCADOR_HOME") or Path.home() / ".memoria-local"); ml.mkdir(mode=0o700, parents=True, exist_ok=True)
            with open(ml / "hooks.log", "ab") as f: f.write(f"[{Path(a[0]).name} → {cod}] ".encode() + err[-2000:] + b"\n")
        except OSError:
            pass


if __name__ == "__main__":
    try: main()
    except BaseException: pass  # noqa: BLE001
    os._exit(0)
