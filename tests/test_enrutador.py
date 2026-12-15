"""Prueba del enrutador de búsqueda (enrutar_busqueda.py) con mensajes ficticios; sin modelos, sin red, sin tocar tu índice.
Uso: python3 -I tests/test_enrutador.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/buscador"))
import enrutar_busqueda as E

CASOS = [  # (mensaje, buscar, fuente, k, urgente)
    ("Gracias, listo", False, None, 0, False),
    ("súbelo", False, None, 0, False),
    ("explica cómo funciona un hash SHA-256", False, None, 0, False),
    ("¿Qué decidimos ayer sobre el formato del reporte?", True, "conversaciones", 3, False),
    ("¿En qué archivo está la función que exporta el reporte?", True, "carpeta", 5, False),
    ("ABC-123", True, "ambas", 2, False),
    ("revisa el ticket ABC-123 del tracker y dime qué falta", True, "ambas", 2, False),
    ("ABC-123 Exportar reporte\nDescripción: es urgente. Ayer hablamos con el cliente y quedamos en entregarlo hoy.\nCriterios: formato CSV.", True, "ambas", 2, False),
    ("ABC-123 Exportar reporte\nDescripción: pedido del cliente.\nCriterios: formato CSV.\nhazlo YA", True, "ambas", 2, True),
    ("apúrate, ¿qué dijimos del formato del reporte?", True, "conversaciones", 3, True),
    ("vamos a rehacer el modulo de exportación", True, "ambas", 3, False),
    ("apóyame con este requerimiento", False, None, 0, False),
    ("el panel no cuadra", False, None, 0, False),
    ("apóyame con este requerimiento: nos piden exportar el reporte mensual de ventas en formato CSV", True, "ambas", 3, False),
    ("ayúdame con lo de ayer", True, "conversaciones", 3, False),
    ("¿hay forma de instalar node en windows?", False, None, 0, False),  # cómo-hacer general: se resuelve en la web
    ("brew install jq", False, None, 0, False),  # comando pegado
    ("checa el slack y dime qué pidió el cliente", False, None, 0, False),  # fuente externa: se lee primero
    ("[Image #1]", False, None, 0, False),  # imagen sin texto: se lee primero
    ("https://example.com/guia", False, None, 0, False),  # enlace externo solo: se abre primero
    ("listo que sigue?", False, None, 0, False),  # seguimiento dentro de la sesión
    ("dime cómo quedó lo del reporte de ventas", True, "ambas", 3, False),  # trabajo en curso o en cola
    ("como sigue lo del reporte mensual", True, "ambas", 3, False),
    ("revisa ~/Descargas/Reporte_Ventas_Q3.xlsx y dime qué falta", True, "ambas", 2, False),  # adjunto por ruta: se lee y se busca por nombre y tema
]
fallas = 0
for msg, buscar, fuente, k, urgente in CASOS:
    d = E.decidir(msg); ok = (d["buscar"], d["fuente"], d["k"], d["urgente"]) == (buscar, fuente, k, urgente)
    fallas += not ok; print("OK   " if ok else "FALLA", repr(msg[:60]), "→", (d["fuente"] or "no busca"), d["k"], "urgente" if d["urgente"] else "", "" if ok else f"(se esperaba {fuente} {k} {'urgente' if urgente else ''})")
d = E.decidir(CASOS[7][0]); ok = d.get("consulta", "").startswith("ABC-123") and "hablamos" not in d.get("consulta", "")
fallas += not ok; print("OK   " if ok else "FALLA", "ticket pegado: la consulta es el ID y el título, no todo el texto", repr(d.get("consulta")))
# consulta ya escrita con la receta (decidir_consulta, la que usa buscar_todo.py --auto desde 2026-12-10): siempre busca si queda algo buscable,
# no se recorta y muestra 5 conversaciones (BUSCADOR_K_CONV); solo un saludo o una consulta vacía no buscan
CONSULTAS = [  # (consulta, buscar, fuente)
    ("Zafiro", True, None),                                   # una sola pista: se busca sola
    ("render", True, None),
    ("contrato Grupo Norte cláusula penalización entregas tardías", True, None),
    ("checa slack cliente formato reporte", True, None),     # como mensaje crudo no buscaría (fuente externa)
    ("brew install jq error permisos", True, None),           # como mensaje crudo no buscaría (comando pegado)
    ("Ana reporte ventas por sucursal ayer", True, "conversaciones"),
    ("hola", False, None),
    ("", False, None),
]
for q, buscar, fuente in CONSULTAS:
    d = E.decidir_consulta(q)
    ok = d["buscar"] == buscar and (fuente is None or d["fuente"] == fuente) and (not buscar or d["fuente"] == "carpeta" or d.get("k_conv") == E.K_CONV) and (not buscar or d.get("consulta", q) == q)
    fallas += not ok; print("OK   " if ok else "FALLA", "consulta", repr(q), "→", (d["fuente"] or "no busca"), "carpeta", d["k"], "conversaciones", d.get("k_conv"), "" if ok else f"(se esperaba {'buscar' if buscar else 'no buscar'} {fuente or ''})")
ok = E.decidir("checa el slack y dime qué pidió el cliente")["buscar"] is False and E.decidir_consulta("slack cliente pidió formato")["buscar"] is True
fallas += not ok; print("OK   " if ok else "FALLA", "mismo tema: el mensaje crudo no busca y la consulta de la receta sí")
# --urgente / --ligero mandan aunque vaya --auto (antes se descartaban y solo contaba la urgencia escrita en el texto)
import json, os, subprocess, tempfile
with tempfile.TemporaryDirectory() as casa:
    entorno = dict(os.environ, BUSCADOR_HOME=casa, BUSCADOR_CALIBRACION="0")
    todo = str(Path(__file__).resolve().parents[1] / "scripts/buscador/buscar_todo.py")
    for extra, urgente in (([], False), (["--urgente"], True), (["--ligero"], True)):
        r = subprocess.run([sys.executable, "-I", todo, "reporte de ventas por sucursal", "--auto", "--explica", *extra], capture_output=True, text=True, env=entorno, timeout=60)
        d = json.loads(r.stdout or "{}")
        ok = r.returncode == 0 and d.get("urgente") is urgente and (not urgente or "urgente por bandera" in d.get("motivo", ""))
        fallas += not ok; print("OK   " if ok else "FALLA", "urgencia con --auto", extra or "(sin bandera)", "→ urgente", d.get("urgente"))
print("\n" + ("TODO OK" if not fallas else f"{fallas} FALLAS")); sys.exit(1 if fallas else 0)
