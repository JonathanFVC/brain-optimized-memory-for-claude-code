# 🚀 Dale esta carpeta a tu Claude · Give this folder to your Claude

**🇲🇽 Español:** abre Claude Code en **tu proyecto**, deja esta carpeta (o el zip) donde Claude pueda leerla y pégale:
```
Lee 00-LEEME-PRIMERO_READ-ME-FIRST.md de esta carpeta e instala la memoria local en mi proyecto, paso a paso.
Antes de ejecutar nada dime tu plan y pídeme confirmación antes de cualquier descarga o cambio a mis archivos de configuración. No subas nada a internet.
```
**🇬🇧 English:** open Claude Code in **your project**, leave this folder (or the zip) where Claude can read it and paste:
```
Read 00-LEEME-PRIMERO_READ-ME-FIRST.md in this folder and install the local memory in my project, step by step.
Before running anything tell me your plan and ask me for confirmation before any download or change to my configuration files. Do not upload anything to the internet.
```
> Todo corre en tu equipo y sin red; no se envía nada a ningún servidor. · Everything runs on your machine, offline; nothing is sent anywhere.

---

# ESPAÑOL · Para Claude: instala así (síguelo tal cual)

**Qué es:** búsqueda 100 % local de lo que ya hablaron (conversaciones pasadas) y de lo que ya está escrito en el proyecto, con un hook que te trae las reglas y memorias afines en cada mensaje. **El trabajo mecánico lo hace `instalar.py`** (probado, sin red, con respaldos); tú conversas, confirmas y personalizas.

**Reglas:** (1) plan primero; (2) confirmación del usuario antes de: descargas, cambiar archivos que ya existen, instalar programas; (3) sin `sudo`, sin subir nada, solo los comandos de esta guía; (4) si algo falla, detente y muestra el mensaje exacto (ver `docs/instalacion.md` § 5).

**Paso 1 · Pregunta una sola vez, con opciones:**
- Nivel: **Ultra ligero** (sin descargas) · **Profundo** (≈ 2 GB, recomendado) · **Máximo** (≈ 3.2 GB, el más preciso). En **Windows** solo hay Ultra ligero (no hay corte de red del sistema sin administrador): no preguntes el nivel, díselo.
- Carpeta del proyecto (la actual por defecto).
- ¿Conservar todas sus conversaciones? (**sí, recomendado**: Claude Code las borra a los 30 días si no se ajusta).
- ¿De qué área es su trabajo? (para adaptar las reglas de ejemplo).

**Paso 2 · Python 3.12+:** macOS y Linux: `command -v python3.12 || command -v python3` y `<py> --version`. Windows (PowerShell): `py -3.12 -c "import sys; print(sys.executable)"` (si no hay, el instalador de python.org; no el de la Microsoft Store). Si es menor a 3.12, propón cómo conseguirlo y espera su sí: macOS `brew install python@3.12`; Ubuntu 24.04, Debian 13 y Fedora ya lo traen; Debian 12 trae 3.11 (actualizar o `uv python install 3.12`); RHEL 9 `dnf install python3.12` (los comandos con `sudo` los corre el usuario). `<py>` = la ruta absoluta de ese Python (el instalador la pone en los hooks).

**Paso 2 bis · Dónde tuvo presencia Claude:** `<py> instalar.py` (sin opciones; no cambia nada) muestra los lugares donde Claude tuvo presencia en este equipo (carpetas donde se abrieron sesiones, sesiones «Local» sin carpeta, carpetas donde escribió o leyó archivos) y recomienda `--proyecto` o `--global`. **Enséñaselo con tus palabras y pregúntale:** ¿falta algún lugar donde guarde archivos o trabaje con Claude? (→ `--lugar RUTA`) ¿sobra alguno que no quiera en el mapa? (→ `--sin-lugar RUTA`). Si casi todo está fuera de una carpeta de proyecto, usa `--global` en lugar de `--proyecto`.

**Paso 3 · Plan:** desde esta carpeta, `<py> instalar.py --proyecto "<carpeta del proyecto>" --nivel <ultraligero|profundo|maximo>` (agrega `--sin-retencion` solo si dijo que NO a conservar). No cambia nada: muestra la lista exacta de lo que hará. **Enséñasela tal cual y pide confirmación.**

**Paso 4 · Aplicar:** el mismo comando + `--aplicar`. Debe terminar en «🟢 Instalación completa y verificada». Si no, detente y muestra las fallas.

**Si ya estaba instalado:** los mismos pasos 3 y 4 lo actualizan y migran, con respaldo, lo que cambió de nombre (desde 2026-12-15, «marca» → «etiqueta»); el plan dice qué.

**Paso 5 · Modelos (solo Profundo o Máximo, con confirmación porque descarga):** corre los comandos que imprimió el instalador (`preparar_profundo.py`, `preparar_maximo.py` y `verificar_aislamiento.py`, que debe decir «AISLADO: todo en orden»). Si dice que no a la descarga, queda en Ultra ligero y funciona igual.

**Paso 6 · Personaliza con el usuario:** las reglas de `.context/directivas.md` son de ejemplo y ficticias. Pregúntale 3 cosas que quiera que siempre hagas o nunca hagas en su área, escríbelas en el mismo formato del archivo (Cuándo / Haz / Límite) y corre `<py> -I scripts/directivas-buscador/directivas_buscador.py mapa`.

**Paso 7 · Cierre:** pídele **reiniciar Claude Code** (para cargar los hooks) y entrégale el resumen que imprimió el instalador (qué cambió, respaldos, cómo desinstalar) más este aviso: `~/.memoria-local/` guarda una copia privada y sin enmascarar de sus conversaciones; no la compartas.

**Uso diario:** antes de buscar, escribe la consulta con `docs/receta-consulta-buscador.md` (directiva 00B: nombres concretos, fechas tal como las dijo el usuario, sin relleno ni palabras inventadas; nunca su mensaje tal cual) y córrela con `<py> -I scripts/buscador/buscar_todo.py "<consulta>" --auto --excluir <uuid actual>`: siempre busca si queda algo buscable y muestra 5 resultados de conversaciones. UNA segunda consulta con otros nombres de lo mismo: siempre si la pregunta es por cómo están las cosas hoy (manda la versión más reciente) y, en lo demás, solo si no aparece claramente. Al cerrar una trazabilidad que cambió algo, `scripts/buscador/vigencia_revisar.py` dice dónde marcar lo viejo como «SUPERADO». Al cumplirse la tarea, etiquétala con `--etiqueta v1|v2|ambas|ninguna "<tarea>"` (así se calibra solo). Detalle: `skills/` y `docs/`.

---

# ENGLISH · For Claude: install like this (follow it as is)

**What it is:** 100 % local search over past conversations and project files, plus a hook that brings related rules and memories on every message. **`instalar.py` does the mechanical work** (tested, offline, with backups); you talk, confirm and personalize.

**Rules:** (1) plan first; (2) user confirmation before downloads, changing existing files, installing programs; (3) no `sudo`, upload nothing, only the commands in this guide; (4) if something fails, stop and show the exact message (`docs/instalacion.md` § 5).

**Step 1 · Ask once, with options:** level (**Ultra light**, no downloads · **Deep** ≈ 2 GB, recommended · **Maximum** ≈ 3.2 GB) — on **Windows** only Ultra light exists (no system network cut without admin), so tell them instead of asking; project folder (current by default); keep all conversations? (**yes, recommended**: Claude Code deletes them after 30 days otherwise); their work area (to adapt the example rules).

**Step 2 · Python 3.12+:** macOS and Linux: `command -v python3.12 || command -v python3` and `<py> --version`. Windows (PowerShell): `py -3.12 -c "import sys; print(sys.executable)"` (if missing, the python.org installer; not the Microsoft Store one). If lower than 3.12, propose how to get it and wait for a yes: macOS `brew install python@3.12`; Ubuntu 24.04, Debian 13 and Fedora already have it; Debian 12 ships 3.11 (upgrade or `uv python install 3.12`); RHEL 9 `dnf install python3.12` (commands with `sudo` are run by the user). `<py>` = that Python's absolute path (the installer writes it into the hooks).

**Step 2 bis · Where Claude has been:** `<py> instalar.py` (no options; changes nothing) shows the places where Claude had presence on this machine (folders where sessions were opened, «Local» sessions without a folder, folders where it wrote or read files) and recommends `--proyecto` or `--global`. **Explain it and ask:** is any place missing? (→ `--lugar PATH`) any place they don't want in the map? (→ `--sin-lugar PATH`). If almost everything is outside a project folder, use `--global` instead of `--proyecto`.

**Step 3 · Plan:** from this folder, `<py> instalar.py --proyecto "<project folder>" --nivel <ultraligero|profundo|maximo>` (add `--sin-retencion` only if they said NO to keeping conversations). It changes nothing; **show the list as is and ask for confirmation.**

**Step 4 · Apply:** same command + `--aplicar`. It must end with «🟢 Instalación completa y verificada»; otherwise stop and show the failures.

**If it was already installed:** steps 3 and 4 update it and migrate, with backups, what was renamed (since 2026-12-15, «marca» → «etiqueta»); the plan says what.

**Step 5 · Models (Deep/Maximum only, with confirmation):** run the commands the installer printed; `verificar_aislamiento.py` must say «AISLADO: todo en orden». If they decline the download, it stays Ultra light and works.

**Step 6 · Personalize:** the rules in `.context/directivas.md` are fictitious examples. Ask for 3 things they always/never want in their area, write them in the same format (Cuándo / Haz / Límite) and run `<py> -I scripts/directivas-buscador/directivas_buscador.py mapa`.

**Step 7 · Close:** ask them to **restart Claude Code** and give them the installer's summary plus this notice: `~/.memoria-local/` keeps a private, unmasked copy of their conversations; do not share it.

**Daily use:** before searching, write the query with `docs/receta-consulta-buscador.md` (directive 00B: concrete names, dates as the user said them, no filler or invented words; never their message as is) and run `<py> -I scripts/buscador/buscar_todo.py "<query>" --auto --excluir <current uuid>`: it always searches when anything searchable is left and shows 5 conversation results. ONE second query with other names for the same thing: always when the question is how things stand today (the newest version wins) and, otherwise, only if it is not clearly there. When closing a traceability note that changed something, `scripts/buscador/vigencia_revisar.py` says where to mark the old text as «SUPERADO». When the task's criteria are met, label it with `--etiqueta v1|v2|ambas|ninguna "<task>"` (it calibrates itself). Details: `skills/` and `docs/`.
