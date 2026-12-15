# Manual de instalación · Installation manual

> 💡 **Lo más fácil: dale el zip a tu Claude.** Descarga `memoria-local-para-claude.zip` (enlace al inicio del README) y pídele que lea `00-LEEME-PRIMERO_READ-ME-FIRST.md`: trae estos mismos pasos escritos para que Claude los ejecute, con las reglas de seguridad y la lista de verificación.
> 💡 **Easiest: give the zip to your Claude.** Download `memoria-local-para-claude.zip` (link at the top of the README) and ask it to read `00-LEEME-PRIMERO_READ-ME-FIRST.md`: it has these same steps written for Claude to run, with the safety rules and the checklist.
>
> 💡 **Pídele a tu Claude que te ayude con la instalación.** Abre Claude Code en tu proyecto y pega el mensaje de la sección «Mensaje para tu Claude».
> 💡 **Ask your Claude to help you install it.** Open Claude Code in your project and paste the message in the section "Message for your Claude".

---

# ESPAÑOL

## Mensaje para tu Claude (cópialo y pégalo)
```
Lee 00-LEEME-PRIMERO_READ-ME-FIRST.md de este repositorio e instala la memoria local, paso a paso.
Primero corre instalar.py sin opciones y explícame el plan: dónde tuviste presencia en mi equipo y si conviene instalar en un proyecto o para todo el equipo.
No apliques nada (--aplicar) sin mi visto bueno, no modifiques mi CLAUDE.md ni mi .claude/settings.json sin mostrarme el cambio exacto, y no subas nada a internet.
Los pasos con red son preparar_profundo.py (unos 2 GB) y, solo si lo quiero, preparar_maximo.py (≈ 1.2 GB; en Windows no aplican): pídeme confirmación antes de correrlos.
Al terminar cuéntame el resultado de las pruebas y, si instalaste modelos, el de scripts/buscador/verificar_aislamiento.py.
```

## 1. Requisitos
- **Claude Code** instalado y un proyecto donde ya hayas conversado (la búsqueda lee sus sesiones).
- **Python 3.12 o superior** (3.13, 3.14 o 3.15 también sirven). Comprueba con `python3 --version`. Si el tuyo es más viejo, el instalador se niega y dice cómo conseguirlo en tu sistema: macOS `brew install python@3.12`; Ubuntu 24.04, Debian 13 y Fedora ya lo traen; Debian 12 trae 3.11 (actualiza a 13 o usa `uv python install 3.12`); RHEL 9 `dnf install python3.12`; Windows, el instalador de python.org (no el de la Microsoft Store). Usa ese Python en lugar de `python3` en todos los comandos de este manual.
- **Disco:** unos 2.5 GB para los modelos del Ligero y del Profundo, más ≈ 1.2 GB si agregas el Máximo (Qwen3); el Ultra ligero no necesita nada.
- **Red:** únicamente durante el paso 5 (instalar los modelos) y el 5b (agregar el Máximo). Después, los modelos quedan sin forma de conectarse.
- **Sistema:** **macOS: probado completo** (el bloqueo de red del sistema usa `sandbox-exec`). **Linux: probado en contenedores** Ubuntu 24.04, Debian 13 y Fedora 45 (descubrimiento, instalación, búsqueda Ultra ligero y todas las pruebas). El bloqueo de red del sistema es un **filtro seccomp del kernel** (`scripts/buscador/sin_red_linux.py`, sin root ni paquetes): el kernel rechaza cualquier socket para los modelos y todos sus hijos, y funciona también donde `unshare` y `bwrap` no (Ubuntu 24.04 con AppArmor, contenedores). El buscador comprueba en el equipo que cada intento dé «sin permiso» antes de correr los modelos. En Debian y Ubuntu, el entorno de los modelos pide el paquete `python3.12-venv` (el preparador lo dice). **Windows: probado en Windows 11 para ARM** (máquina virtual sin red, 20 de 20 pruebas: descubrimiento, instalación, hooks sin consola, búsqueda, también en rutas de más de 260 caracteres, y pruebas automáticas). Windows no tiene bloqueo de red del sistema sin permisos de administrador: los modelos se niegan a correr y queda el Ultra ligero. **WSL:** es otro equipo para estos fines; sus conversaciones viven dentro de la distribución, así que se instala aparte, desde dentro. Forzar `BUSCADOR_PERMITIR_SIN_SANDBOX=1` quita la capa de sistema y es menos seguro. GPU Apple opcional (más rápido).

## 1 bis. Por sistema: macOS, Windows y Linux
| | macOS | Windows | Linux |
|---|---|---|---|
| Python 3.12+ | `brew install python@3.12`; usa `python3.12` | instalador de python.org (no el de la Microsoft Store, que abre la tienda al teclear `python3`); usa `py -3.12` o la ruta completa de `python.exe` | Ubuntu 24.04, Debian 13 y Fedora ya traen 3.12 o más; Debian 12: actualiza a 13 o `uv python install 3.12`; RHEL 9: `dnf install python3.12` |
| Dónde viven tus conversaciones | `~/.claude/projects` (CLI y sesiones «Local» de la app) | `%USERPROFILE%\.claude\projects`; la app de escritorio, en `%APPDATA%\Claude` o en la ruta MSIX `Packages\Claude_*` (el descubrimiento las busca solo) | `~/.claude/projects` |
| Niveles | Ultra ligero, Ligero, Profundo y Máximo | **solo Ultra ligero** | los cuatro |
| Corte de red de los modelos | `sandbox-exec` (del sistema) | no existe sin administrador: los modelos se niegan a correr | filtro seccomp del kernel (`scripts/buscador/sin_red_linux.py`), sin root ni paquetes |
| Hooks | por la consola (`sh`) | sin consola (`command` + `args`) por `hook_seguro.py`, siempre salen con 0 y callados; requiere Claude Code 2.1.139 o superior (el instalador lo revisa) | por la consola (`sh`) |
| A tener en cuenta | — | las rutas de más de 260 caracteres se leen con el prefijo `\\?\`; WSL es otro equipo: sus conversaciones viven en la distribución, instala desde dentro | Debian y Ubuntu piden `python3.12-venv` para los modelos (el preparador lo dice); torch solo CPU |

## 2. Qué instalar: tres niveles
- **Ultra ligero (sin modelos):** copia `scripts/` y ya; usa `--ultraligero` (o `--solo-v2`). Rápido (≈ 0.1 s) pero de menor precisión.
- **Ligero y Profundo:** además instala los dos modelos (pasos 5 y 6). Ligero (≈ 3–7 s) y profundo (≈ 5–9 s).
- **Máximo (el mejor medido, opcional):** además agrega Qwen3-Reranker (paso 5b, ≈ 1.2 GB). Es el modo por defecto cuando está instalado (≈ 7–12 s).

## 3. Pasos
**Camino recomendado:** `instalar.py` hace estos pasos solo: sin opciones muestra el plan y con `--aplicar` lo ejecuta, corre las pruebas y se verifica (guía para tu Claude en `00-LEEME-PRIMERO_READ-ME-FIRST.md`). Lo de abajo es el camino a mano.

1. **Obtén el repo:** `git clone https://github.com/JonathanFVC/brain-optimized-memory-for-claude-code.git`
2. **Copia a tu proyecto** (en la carpeta de tu proyecto): `scripts/` → `scripts/`, `.context/` → `.context/`.
3. **Claude Code:** copia `plantillas/CLAUDE.md` como `CLAUDE.md` (si ya tienes uno, **mezcla** el contenido, no lo reemplaces); mezcla `plantillas/settings.json` en `.claude/settings.json` (los hooks; cambia `python3` por la **ruta absoluta de tu Python 3.12+**); copia también `docs/criterio-busqueda.md` a tu `docs/`; copia `skills/*` a `.claude/skills/`; opcional: `plantillas/memory/*` a `~/.claude/projects/<tu-proyecto>/memory/` (la ruta del proyecto es su ruta con los caracteres no alfanuméricos cambiados por `-`).
4. **Genera el mapa de directivas:** `python3.12 -I scripts/directivas-buscador/directivas_buscador.py mapa` (después edita `.context/directivas.md` con **tus** reglas; las de ejemplo son ficticias).
5. **Instala los modelos (con red, tarda varios minutos):** `python3.12 -I scripts/buscador/preparar_profundo.py`. Crea un entorno aislado en `~/.memoria-local/profundo`, descarga los dos modelos con commit fijado y huellas verificadas y, **al terminar, los sella solo contra internet** (si algo falla en el sellado, no queda marcada como lista).
5b. **(Opcional) Agrega el nivel Máximo (con red, ≈ 1.2 GB):** `python3.12 -I scripts/buscador/preparar_maximo.py`. Descarga `Qwen3-Reranker-0.6B` (Apache-2.0) con commit fijado y huellas verificadas, lo agrega al manifiesto, comprueba que funciona sin red (en el entorno sellado y dentro de `sandbox-exec`) y vuelve a sellar; si algo falla, deja la instalación como estaba.
6. **Verifica el aislamiento:** `python3.12 -I scripts/buscador/verificar_aislamiento.py` (debe terminar con «AISLADO: todo en orden») y la prueba de humo `python3.12 -I tests/smoke_test.py` (debe decir «TODO OK»).
7. **Primera búsqueda:** Claude escribe la consulta con `docs/receta-consulta-buscador.md` (nombres concretos, fechas tal cual, sin relleno) y la corre con `python3.12 -I scripts/buscador/buscar_todo.py "<consulta>" --auto --excluir <uuid de la sesión actual>` (solo conversaciones: `buscar_sesiones.py "<consulta>"`). La primera vez indexa tus sesiones (unos segundos) y, en profundo, vectoriza (≈ 40 s por cada 6,000 turnos).
8. **Reinicia Claude Code** para que cargue los hooks nuevos.
9. **(Opcional) Elige el modo base:** `python3.12 -I scripts/buscador/buscar_sesiones.py --modo ligero` (valores: `ultraligero`, `ligero`, `profundo`, `maximo`; sin valor muestra el actual).

## 3 bis. Carpetas (qué hay que tener y qué se crea solo)
No hay carpetas nuevas obligatorias: la búsqueda de la carpeta (V1) funciona sobre **cualquier** carpeta de proyecto. Lo único que copias es lo del paso 2.
| Dónde | Qué es | ¿Hay que crearla? |
|---|---|---|
| `scripts/buscador/` y `scripts/directivas-buscador/` (en tu proyecto) | El código (V1, V2, `buscar_todo.py`, enrutador, hook) | Se copia en el paso 2 |
| `.context/` (en tu proyecto) | Directivas y palabras de disparo para el hook | Solo si usas directivas |
| `~/.memoria-local/` (o `BUSCADOR_HOME`) | **Fuera del proyecto**, carpeta privada (700): `sesiones.db` y `index.db` (índices), `profundo/` (entorno, modelos, vectores de conversaciones y de la carpeta), `uso/` (registro local y `informe_criterios.md`), `directivas-estado/` | **No**: se crea sola al buscar o al instalar |
| `docs/` (en tu proyecto) | Tus notas en Markdown. Opcional: una línea `> **Resumen:** …` bajo el título sube el documento en el ranking y se muestra con el resultado | Opcional |
| `.context/indice.md` | Índice curado opcional (plantilla: `plantillas/indice.ejemplo.md`) | Opcional |
| `.context/buscador-alias.tsv` | Sinónimos propios opcionales: `término<TAB>equivalente` por línea | Opcional |
La primera búsqueda con `buscar_todo.py` indexa tu carpeta y vectoriza sus trozos (≈ 2–3 min por cada 28,000 trozos y ≈ 60 MB en `~/.memoria-local/profundo/vectores_carpeta.db`, una sola vez; después solo lo nuevo o cambiado). Requiere los modelos de los pasos 5 y 6; sin ellos usa `buscar.py` (BM25) directamente: `python3.12 -I scripts/buscador/buscar.py "<pregunta>"`.

## 3 ter. Dónde tuvo presencia Claude: proyecto o global, y el mapa de lugares
No todos trabajan en una carpeta de proyecto. Antes de instalar, `instalar.py` **sin opciones** (no cambia nada) busca los lugares donde Claude tuvo presencia en este equipo: carpetas donde se abrieron sesiones (aunque ya no existan), sesiones «Local» de la app abiertas sin carpeta (`scratch-workspaces`), la carpeta personal, `~/.config/claude`, `CLAUDE_CONFIG_DIR` y las carpetas donde Claude escribió o leyó archivos (sale de las transcripciones; no muestra su contenido). Recomienda:
- **`--proyecto RUTA`** si casi todo pasa en una carpeta: instrucciones, skills y hooks van en esa carpeta.
- **`--global`** si casi todo pasa fuera de una carpeta (sesiones «Local», carpeta personal): el buscador va a `~/.memoria-local/brain/`, la skill a `~/.claude/skills/`, el bloque de instrucciones al final de `~/.claude/CLAUDE.md` (con respaldo y marcas) y dos hooks a `~/.claude/settings.json`. No deja nada suelto en tu carpeta personal. La búsqueda de carpeta (V1) no aplica en este modo (no hay carpeta fija).

En los dos modos:
- **Se indexan todas tus conversaciones** (`~/.memoria-local/fuentes.txt`, una carpeta o glob por línea; `--fuentes proyecto` deja solo las de la carpeta). Antes, indexar una carpeta borraba del índice las de otras.
- **Mapa de lugares** `~/.memoria-local/lugares.md` (+ `lugares.json`): los lugares donde Claude tuvo presencia, ordenados en activos (últimos 90 días), antiguos y los que ya no existen. Claude lo consulta antes de buscar a ciegas o de decir que algo no existe. Se revisa solo al abrir Claude Code (como máximo cada 6 h; solo relee las conversaciones nuevas o cambiadas) y crece cuando trabajas en un lugar nuevo. Se excluyen carpetas ocultas (`.ssh`, `.aws`…), temporales y datos de programas.
- **Ajustes del usuario:** al instalar, `--lugar RUTA` agrega un lugar y `--sin-lugar RUTA` lo excluye; después, `scripts/buscador/descubrir_contexto.py --agregar RUTA | --quitar RUTA`. Se conservan en cada revisión.

## 4. Variables de entorno (opcionales)
`BUSCADOR_HOME` (dónde viven índice y modelos; por defecto `~/.memoria-local`) · `CLAUDE_PROJECT_DIR` (proyecto cuyas sesiones se buscan) · `BUSCADOR_ZONA` (zona horaria, p. ej. `America/Bogota`) · `BUSCADOR_SIGLAS` (siglas de 2 letras que cuentan como palabra) · `BUSCADOR_PERMITIR_SIN_SANDBOX=1` (solo si no hay aislamiento del sistema; menos seguro).

## 5. Problemas frecuentes
| Síntoma | Causa probable | Qué hacer |
|:--|:--|:--|
| `SyntaxError` al correr un script | Python menor a 3.12 | Instala Python 3.12 y usa `python3.12` |
| En Windows, `python3` abre la Microsoft Store o no existe | Windows trae un acceso directo a la tienda en lugar de Python | Instala Python desde python.org y usa `py -3.12` (o la ruta completa de `python.exe`) |
| `[ALTO] no hay forma de aislar la red…` | No hay `sandbox-exec` (macOS) ni filtro seccomp (Linux en una arquitectura distinta de x86_64 o aarch64), o es Windows | En macOS y Linux x86_64/aarch64 no debería pasar; si no, usa el Ultra ligero (`--solo-v2`) |
| En Windows un hook falla o Claude no arranca la sesión | Hooks escritos para Bash corriendo en PowerShell | El instalador los deja en forma sin consola (`command` + `args`) a través de `scripts/buscador/hook_seguro.py`, que siempre sale con 0 y no imprime nada; requiere Claude Code 2.1.139 o superior (el instalador lo revisa). Los errores quedan en `~/.memoria-local/hooks.log` |
| `pip` falla en el paso 5 | Sin red, proxy o poco disco | Revisa la conexión y el espacio (≈ 2.5 GB) y repite el paso |
| Aviso «el nivel Máximo no está instalado» | Falta Qwen3-Reranker | Corre `preparar_maximo.py` (con red) o usa `--profundo` |
| «ALTO: … alterado (huella distinta)» | Un archivo de modelo cambió | Reinstala: `preparar_profundo.py --reinstalar` |
| «Ya está instalado y AISLADO…» | Ya se instaló y se selló | Es normal; para actualizar usa `--reinstalar` |
| Las búsquedas no traen nada | No encuentra tus sesiones | Revisa `~/.memoria-local/fuentes.txt` (lo escribe el instalador; sin él solo busca en el proyecto actual) y `CLAUDE_PROJECT_DIR`, o usa `--sesiones "~/.claude/projects/*"` |
| Termina con «→ Sugerencia: confianza baja» | Consulta vaga o con otras palabras | Haz UNA segunda consulta con otros nombres de lo mismo (receta, paso 8); o repite sin `--ligero` (usa el modo base) |
| Los hooks no se disparan | `settings.json` mal mezclado o Claude Code sin reiniciar | Revisa `.claude/settings.json` y reinicia |

## 6. Actualizar o desinstalar
- **Actualizar modelos o librerías:** `python3.12 -I scripts/buscador/preparar_profundo.py --reinstalar` (necesita red; retira el sello y lo vuelve a poner).
- **Actualizar a una versión nueva del repo:** baja la versión nueva y vuelve a correr el instalador como la primera vez (plan y después `--aplicar`). Copia el código nuevo y migra, con respaldo, lo que cambió de nombre en versiones anteriores: desde 2026-12-15 «marca» se llama «etiqueta» (`--etiqueta`, registro `uso_enrutador_etiquetas.jsonl` con el campo `etiqueta`, hook `etiquetas_pendientes.py`). También actualiza el bloque de la memoria local en tu `CLAUDE.md` (solo lo que está entre sus comentarios de inicio y fin) y las guías de referencia copiadas a `docs/` si son las viejas. Tus `.context/directivas.md` no se tocan: si dicen `--marca`, el plan te avisa.
- **Desinstalar:** si quieres que Claude Code vuelva a borrar las conversaciones a los 30 días, quita `cleanupPeriodDays` de `~/.claude/settings.json` (el instalador dejó respaldo `.bak-<fecha>`); quita los hooks de `.claude/settings.json`, borra `scripts/` y `.context/` de tu proyecto y, para el índice y los modelos: en macOS `chflags -R nouchg ~/.memoria-local/profundo`; luego `chmod -R u+w ~/.memoria-local && rm -rf ~/.memoria-local`.

## 7. Privacidad (léelo)
`~/.memoria-local` contiene **una copia sin enmascarar de tus conversaciones**. No la subas, no la compartas y no la incluyas en repositorios. Más detalle en `docs/seguridad-y-privacidad.md`.

---

# ENGLISH

## Message for your Claude (copy and paste it)
```
Read 00-LEEME-PRIMERO_READ-ME-FIRST.md in this repository and install the local memory, step by step.
First run instalar.py with no options and explain the plan: where you have been on my machine and whether to install in one project or for the whole machine.
Do not apply anything (--aplicar) without my OK, do not modify my CLAUDE.md or my .claude/settings.json without showing me the exact change, and do not upload anything to the internet.
The steps that use the network are preparar_profundo.py (about 2 GB) and, only if I want it, preparar_maximo.py (≈ 1.2 GB; not on Windows): ask me for confirmation before running them.
When finished, tell me the result of the tests and, if you installed models, of scripts/buscador/verificar_aislamiento.py.
```

## 1. Requirements
- **Claude Code** installed and a project where you have already had conversations (the search reads its sessions).
- **Python 3.12 or newer** (3.13, 3.14 and 3.15 work too). Check with `python3 --version`. If yours is older, the installer refuses and says how to get one on your system: macOS `brew install python@3.12`; Ubuntu 24.04, Debian 13 and Fedora already ship it; Debian 12 ships 3.11 (upgrade to 13 or use `uv python install 3.12`); RHEL 9 `dnf install python3.12`; Windows, the python.org installer (not the Microsoft Store one). Use that Python instead of `python3` in every command below.
- **Disk:** about 2.5 GB for the Light and Deep models, plus ≈ 1.2 GB if you add Max (Qwen3); Ultra-light needs nothing.
- **Network:** only during step 5 (installing the models) and 5b (adding Max). Afterwards the models have no way to connect.
- **System:** **macOS: fully tested** (the system-level network block uses `sandbox-exec`). **Linux: tested in containers** Ubuntu 24.04, Debian 13 and Fedora 45 (discovery, install, Ultra-light search and every test). The system-level network block is a **kernel seccomp filter** (`scripts/buscador/sin_red_linux.py`, no root, no packages): the kernel refuses any socket for the models and all their children, and it also works where `unshare` and `bwrap` do not (Ubuntu 24.04 with AppArmor, containers). The search checks on the machine that every attempt gets «permission denied» before running the models. On Debian and Ubuntu the models' environment needs the `python3.12-venv` package (the setup script says so). **Windows: tested on Windows 11 for ARM** (offline virtual machine, 20 of 20 tests: discovery, install, no-shell hooks, search, also on paths longer than 260 characters, and the automatic tests). Windows has no system-level network block without admin rights: the models refuse to run and Ultra-light remains. **WSL:** counts as another computer here; its conversations live inside the distro, so install separately, from inside it. Forcing `BUSCADOR_PERMITIR_SIN_SANDBOX=1` removes the system layer and is less safe. Apple GPU optional (faster).

## 1 bis. Per system: macOS, Windows and Linux
| | macOS | Windows | Linux |
|---|---|---|---|
| Python 3.12+ | `brew install python@3.12`; use `python3.12` | python.org installer (not the Microsoft Store one, which opens the Store when you type `python3`); use `py -3.12` or the full path to `python.exe` | Ubuntu 24.04, Debian 13 and Fedora ship 3.12 or later; Debian 12: upgrade to 13 or `uv python install 3.12`; RHEL 9: `dnf install python3.12` |
| Where your conversations live | `~/.claude/projects` (CLI and the app's «Local» sessions) | `%USERPROFILE%\.claude\projects`; the desktop app, in `%APPDATA%\Claude` or the MSIX path `Packages\Claude_*` (discovery finds them) | `~/.claude/projects` |
| Levels | Ultra-light, Light, Deep and Max | **Ultra-light only** | all four |
| Network cut for the models | `sandbox-exec` (built in) | none without admin rights: the models refuse to run | kernel seccomp filter (`scripts/buscador/sin_red_linux.py`), no root, no packages |
| Hooks | through the shell (`sh`) | no shell (`command` + `args`) through `hook_seguro.py`, always exit 0 and quiet; needs Claude Code 2.1.139 or later (the installer checks) | through the shell (`sh`) |
| Keep in mind | — | paths longer than 260 characters are read with the `\\?\` prefix; WSL is another machine: its conversations live inside the distribution, install from inside it | Debian and Ubuntu need `python3.12-venv` for the models (the preparer says so); CPU-only torch |

## 2. What to install: three levels
- **Ultra-light (no models):** just copy `scripts/` and use `--ultraligero` (or `--solo-v2`). Fast (≈ 0.1 s) but less accurate.
- **Light and Deep:** also install the two models (steps 5 and 6). Light (≈ 3–7 s) and deep (≈ 5–9 s).
- **Max (best measured, optional):** also add Qwen3-Reranker (step 5b, ≈ 1.2 GB). It is the default mode when installed (≈ 7–12 s).

## 3. Steps
**Recommended path:** `instalar.py` does these steps for you: with no options it shows the plan and with `--aplicar` it runs it, runs the tests and verifies itself (guide for your Claude in `00-LEEME-PRIMERO_READ-ME-FIRST.md`). What follows is the manual path.

1. **Get the repo:** `git clone https://github.com/JonathanFVC/brain-optimized-memory-for-claude-code.git`
2. **Copy into your project** (in your project folder): `scripts/` → `scripts/`, `.context/` → `.context/`.
3. **Claude Code:** copy `plantillas/CLAUDE.md` as `CLAUDE.md` (if you already have one, **merge** it, do not replace it); merge `plantillas/settings.json` into `.claude/settings.json` (the hooks; replace `python3` with the **absolute path of your Python 3.12+**); also copy `docs/criterio-busqueda.md` to your `docs/`; copy `skills/*` to `.claude/skills/`; optional: `plantillas/memory/*` to `~/.claude/projects/<your-project>/memory/` (the project path is its path with non-alphanumeric characters replaced by `-`).
4. **Generate the directive map:** `python3.12 -I scripts/directivas-buscador/directivas_buscador.py mapa` (then edit `.context/directivas.md` with **your** rules; the examples are fictional).
5. **Install the models (needs network; takes several minutes):** `python3.12 -I scripts/buscador/preparar_profundo.py`. It creates an isolated environment in `~/.memoria-local/profundo`, downloads the two models with a pinned commit and verified hashes and, **when it finishes, seals them from the internet** (if sealing fails, the install is not marked as ready).
5b. **(Optional) Add the Max level (needs network, ≈ 1.2 GB):** `python3.12 -I scripts/buscador/preparar_maximo.py`. It downloads `Qwen3-Reranker-0.6B` (Apache-2.0) with a pinned commit and verified hashes, adds it to the manifest, checks it works offline (in the sealed environment and inside `sandbox-exec`) and seals again; if anything fails it leaves the install as it was.
6. **Verify the isolation:** `python3.12 -I scripts/buscador/verificar_aislamiento.py` (must end with "AISLADO: todo en orden") and the smoke test `python3.12 -I tests/smoke_test.py` (must say "TODO OK").
7. **First search:** Claude writes the query with `docs/receta-consulta-buscador.md` (concrete names, dates as said, no filler) and runs it with `python3.12 -I scripts/buscador/buscar_todo.py "<query>" --auto --excluir <current session uuid>` (conversations only: `buscar_sesiones.py "<query>"`). The first time it indexes your sessions (a few seconds) and, in deep mode, builds vectors (≈ 40 s per 6,000 turns).
8. **Restart Claude Code** so it loads the new hooks.
9. **(Optional) Pick the base mode:** `python3.12 -I scripts/buscador/buscar_sesiones.py --modo ligero` (values: `ultraligero`, `ligero`, `profundo`, `maximo`; with no value it shows the current one).

## 3 bis. Folders (what you need and what is created by itself)
No new folder is mandatory: folder search (V1) works on **any** project folder. All you copy is what step 2 says.
| Where | What it is | Do I create it? |
|---|---|---|
| `scripts/buscador/` and `scripts/directivas-buscador/` (in your project) | The code (V1, V2, `buscar_todo.py`, router, hook) | Copied in step 2 |
| `.context/` (in your project) | Directives and trigger words for the hook | Only if you use directives |
| `~/.memoria-local/` (or `BUSCADOR_HOME`) | **Outside the project**, private folder (700): `sesiones.db` and `index.db` (indexes), `profundo/` (environment, models, conversation and folder vectors), `uso/` (local log and `informe_criterios.md`), `directivas-estado/` | **No**: it is created by itself when you search or install |
| `docs/` (in your project) | Your Markdown notes. Optional: a `> **Resumen:** …` line under the title raises the document in the ranking and is shown with the result | Optional |
| `.context/indice.md` | Optional curated index (template: `plantillas/indice.ejemplo.md`) | Optional |
| `.context/buscador-alias.tsv` | Optional own synonyms: `term<TAB>equivalent` per line | Optional |
The first `buscar_todo.py` search indexes your folder and vectorizes its chunks (≈ 2–3 min per 28,000 chunks and ≈ 60 MB in `~/.memoria-local/profundo/vectores_carpeta.db`, once; afterwards only what is new or changed). It needs the models from steps 5 and 6; without them use `buscar.py` (BM25) directly: `python3.12 -I scripts/buscador/buscar.py "<question>"`.

## 3 ter. Where Claude has been: project or global, and the places map
Not everyone works in a project folder. Before installing, `instalar.py` **with no options** (changes nothing) finds the places where Claude had presence on this machine: folders where sessions were opened (even if gone), «Local» app sessions without a folder (`scratch-workspaces`), the home folder, `~/.config/claude`, `CLAUDE_CONFIG_DIR`, and folders where Claude wrote or read files (from the transcripts; their content is never shown). It recommends:
- **`--proyecto PATH`** if almost everything happens in one folder: instructions, skills and hooks go there.
- **`--global`** if almost everything happens outside a folder: the search engine goes to `~/.memoria-local/brain/`, the skill to `~/.claude/skills/`, the instruction block to the end of `~/.claude/CLAUDE.md` (with backup and markers) and two hooks to `~/.claude/settings.json`. Nothing is left loose in your home folder. Folder search (V1) does not apply in this mode.

In both modes:
- **All your conversations are indexed** (`~/.memoria-local/fuentes.txt`, one folder or glob per line; `--fuentes proyecto` keeps only the folder's). Before, indexing one folder removed the others from the index.
- **Places map** `~/.memoria-local/lugares.md` (+ `lugares.json`): places where Claude had presence, as active (last 90 days), old and gone. Claude reads it before searching blindly or saying something doesn't exist. Refreshed when Claude Code opens (at most every 6 h; only new or changed transcripts are re-read); it grows when you work somewhere new. Hidden folders (`.ssh`, `.aws`…), temp folders and app data are excluded.
- **User adjustments:** at install, `--lugar PATH` adds and `--sin-lugar PATH` excludes; later, `scripts/buscador/descubrir_contexto.py --agregar PATH | --quitar PATH`. They are kept on every refresh.

## 4. Environment variables (optional)
`BUSCADOR_HOME` (where the index and models live; default `~/.memoria-local`) · `CLAUDE_PROJECT_DIR` (project whose sessions are searched) · `BUSCADOR_ZONA` (time zone, e.g. `America/Bogota`) · `BUSCADOR_SIGLAS` (two-letter acronyms that count as words) · `BUSCADOR_PERMITIR_SIN_SANDBOX=1` (only if there is no system isolation; less safe).

## 5. Common problems
| Symptom | Likely cause | What to do |
|:--|:--|:--|
| `SyntaxError` when running a script | Python older than 3.12 | Install Python 3.12 and use `python3.12` |
| On Windows, `python3` opens the Microsoft Store or does not exist | Windows ships a Store shortcut instead of Python | Install Python from python.org and use `py -3.12` (or the full path to `python.exe`) |
| `[ALTO] no hay forma de aislar la red…` | No `sandbox-exec` (macOS) nor seccomp filter (Linux on an architecture other than x86_64 or aarch64), or it is Windows | Should not happen on macOS and Linux x86_64/aarch64; otherwise use Ultra-light (`--solo-v2`) |
| On Windows a hook fails or Claude does not start the session | Hooks written for Bash running in PowerShell | The installer writes them in no-shell form (`command` + `args`) through `scripts/buscador/hook_seguro.py`, which always exits 0 and prints nothing; needs Claude Code 2.1.139 or newer (the installer checks). Errors go to `~/.memoria-local/hooks.log` |
| `pip` fails in step 5 | No network, proxy or low disk | Check connection and space (≈ 2.5 GB) and repeat the step |
| Warning "el nivel Máximo no está instalado" | Qwen3-Reranker is missing | Run `preparar_maximo.py` (needs network) or use `--profundo` |
| "ALTO: … alterado (huella distinta)" | A model file changed | Reinstall: `preparar_profundo.py --reinstalar` |
| "Ya está instalado y AISLADO…" | Already installed and sealed | Normal; to update use `--reinstalar` |
| Searches return nothing | It cannot find your sessions | Check `~/.memoria-local/fuentes.txt` (written by the installer; without it only the current project is searched) and `CLAUDE_PROJECT_DIR`, or use `--sesiones "~/.claude/projects/*"` |
| Ends with "→ Sugerencia: confianza baja" | Vague or differently worded query | Run ONE second query with other names for the same thing (recipe, step 8); or repeat without `--ligero` (it uses the base mode) |
| Hooks do not fire | `settings.json` merged wrongly or Claude Code not restarted | Check `.claude/settings.json` and restart |

## 6. Update or uninstall
- **Update models or libraries:** `python3.12 -I scripts/buscador/preparar_profundo.py --reinstalar` (needs network; removes the seal and puts it back).
- **Update to a new version of the repo:** get the new version and run the installer again as the first time (plan, then `--aplicar`). It copies the new code and migrates, with backups, what was renamed in earlier versions: since 2026-12-15 «marca» is called «etiqueta» (`--etiqueta`, log `uso_enrutador_etiquetas.jsonl` with the `etiqueta` field, hook `etiquetas_pendientes.py`). It also updates the local-memory block in your `CLAUDE.md` (only what sits between its start and end comments) and the reference guides copied to `docs/` if they are the old ones. Your `.context/directivas.md` is not touched: if it says `--marca`, the plan warns you.
- **Uninstall:** if you want Claude Code to delete conversations after 30 days again, remove `cleanupPeriodDays` from `~/.claude/settings.json` (the installer left a `.bak-<date>` backup); remove the hooks from `.claude/settings.json`, delete `scripts/` and `.context/` from your project and, for the index and models: on macOS `chflags -R nouchg ~/.memoria-local/profundo`; then `chmod -R u+w ~/.memoria-local && rm -rf ~/.memoria-local`.

## 7. Privacy (read this)
`~/.memoria-local` holds **an unmasked copy of your conversations**. Do not upload it, share it or include it in repositories. More detail in `docs/seguridad-y-privacidad.md`.
