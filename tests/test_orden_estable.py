"""El resultado no depende del azar de Python: la tabla de --calibracion y la ampliación por alias del buscador de carpeta salen igual en cada corrida.
Python cambia el orden de los conjuntos (set) en cada proceso; aquí se corre lo mismo con 8 semillas de hash distintas y se exige una sola salida.
Sin modelos, sin red, sin tocar tu registro (todo en una carpeta temporal). Uso: python3 -I tests/test_orden_estable.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
BUS = Path(__file__).resolve().parents[1] / "scripts/buscador"; F = 0
def ok(c, t, det=""):
    global F; F += not c; print("OK   " if c else "FALLA", t, "" if c else f"\n      {det}"[:900])
def corre(codigo, semilla):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}; env["PYTHONHASHSEED"] = str(semilla)
    r = subprocess.run([sys.executable, "-s", "-B", "-c", f"import sys; sys.path.insert(0, {str(BUS)!r})\n" + codigo], capture_output=True, text=True, env=env, timeout=120)
    return r.stdout if r.returncode == 0 else "ERROR " + r.stderr[-400:]

# 1) Tabla de la calibración con reglas empatadas: mismas etiquetas válidas, distinto uso
reglas = [("regla omega", 3, 3), ("regla alfa", 3, 3), ("regla zeta", 1, 4), ("regla beta", 1, 2), ("regla delta", 1, 2), ("regla gama", 0, 3), ("regla epsilon", 0, 1)]  # (nombre, etiquetas, búsquedas)
filas, etiquetas = [], []
for nombre, n_et, n_uso in reglas:
    for i in range(n_uso):
        filas.append({"id": f"{nombre}-{i}", "regla": nombre, "accion": "ambas", "buscar": True, "fuente": "ambas", "motivo": nombre})
        if i < n_et: etiquetas.append({"id": f"{nombre}-{i}", "etiqueta": "v1"})
cod = f"import calibrar_enrutador as C, json\nprint(C.estado(json.loads({json.dumps(json.dumps(filas))}), json.loads({json.dumps(json.dumps(etiquetas))}), prior='reglas'))"
salidas = {corre(cod, s) for s in range(8)}
ok(len(salidas) == 1 and not next(iter(salidas)).startswith("ERROR"), f"--calibracion: la misma tabla con 8 semillas de hash ({len(salidas)} versión(es))", sorted(salidas)[:2])
orden = [l[:62].strip() for l in next(iter(salidas)).splitlines()[2:]]
ok(orden == ["regla alfa", "regla omega", "regla zeta", "regla beta", "regla delta", "regla gama", "regla epsilon"],
   "orden de la tabla: más etiquetas válidas, luego más búsquedas, luego por nombre", orden)

# 2) Ampliación por alias del buscador de carpeta: en el orden de la pregunta
raiz = Path(tempfile.mkdtemp()); (raiz / ".context").mkdir()
(raiz / ".context/buscador-alias.tsv").write_text("ana\tana lopez ventas\ntito\ttomas vidal\ncami\tcamila soto finanzas\n", encoding="utf-8")
cod = f"import buscar as b\nfrom pathlib import Path\nprint(b.terminos_nuevos('cami tito ana reporte mensual', Path({str(raiz)!r}))[3])"
salidas = {corre(cod, s) for s in range(8)}
ok(salidas == {"['camila', 'soto', 'finanzas', 'tomas', 'vidal', 'lopez', 'ventas']\n"}, "alias: la consulta ampliada sale igual con 8 semillas y en el orden de la pregunta", sorted(salidas)[:3])
print("\n" + ("TODO OK" if not F else f"{F} FALLAS")); sys.exit(1 if F else 0)
