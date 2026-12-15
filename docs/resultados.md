# Resultados, lecciones y lo que no funcionó

> **Resumen:** mediciones del autor sobre su propio historial (≈ 6,000 turnos, 183 preguntas de control): ultra ligero (V2 solo) 0.467 de MRR, ligero ≈ 0.60, profundo ≈ 0.63 y máximo (Qwen3 en los 5 mejores) ≈ 0.66; ningún reordenador abierto probado fue significativamente mejor que otro por sí solo, pero promediar dos sí ayuda; un modelo propio pequeño entrenado por destilación no superó a V2.

## Método
Preguntas de control con una **ancla** (expresión regular que identifica el turno correcto; validada dentro de ese turno y en pocos turnos del índice). Tres tandas: 92 preguntas, 54 difíciles (paráfrasis fuertes, vagas, con ruido, de dos pasos) y 37 nuevas; parte las escribió Claude a partir de turnos reales. Métricas: top 5, 1.º lugar y MRR (tope de 2 resultados por sesión); intervalos de confianza al 95 % con bootstrap pareado de la diferencia de MRR. **Es un solo historial y una sola persona:** úsalo como orientación y mide con tus propias preguntas (`scripts/buscador/evaluacion/evaluar_metodos.py`).

## Modos (183 preguntas)
| Modo | Top 5 | 1.º | MRR | Comando completo |
|---|---|---|---|---|
| Ultra ligero (V2 solo) | 58 % | 38 % | 0.467 | ≈ 0.1 s |
| Ligero (V2 → reordenador) | 70 % | 54 % | ≈ 0.60 | ≈ 7 s |
| Profundo (V2 + vectores → reordenador) | 73 % | 56 % | ≈ 0.63 | ≈ 9 s |
| **Máximo** (profundo + Qwen3 en los 5 mejores) | 73 % | **62 %** | **0.66** | ≈ 7–12 s |
El profundo gana sobre todo en **paráfrasis** (MRR 0.854 contra 0.750 del ligero en la primera tanda); en preguntas de «dos pasos» (que necesitan dos turnos) todos fallan casi siempre.

## Reordenadores y vectores comparados (92 preguntas, reordenando V2 + vectores)
Reordenador gte-multilingual (0.730, 0.36 s por consulta) · Qwen3-Reranker-0.6B (0.745, 2.4 s) · bge-reranker-v2-m3 (0.735, 2.5 s). Ninguna diferencia fue significativa; se eligió gte por costo (1/7 del tiempo). Vectores: e5-small bastó (Qwen3-Embedding-0.6B costó 9 veces más sin ganar). Promediados sobre los 20 candidatos, Qwen3 + gte sumaron ≈ +0.02 de MRR (no significativo, 2.9 s por consulta); aplicados solo a los 5 mejores sí fue significativo (siguiente sección).

## Segunda etapa con Qwen3: el modo Máximo
Con el profundo (V2 + vectores → gte) como primera etapa, `Qwen3-Reranker-0.6B` reordena solo los mejores M que dejó gte y su puntaje se promedia (z dentro de esos M) con el de gte (183 preguntas; MRR; segundos por consulta con los modelos cargados): **M = 5 → 0.662** (+0.033 contra el profundo, IC95 [+0.014, +0.055], 1.0 s); M = 10 → 0.656 (+0.028 [+0.003, +0.054], 1.7 s); M = 20 → 0.652 (+0.023 [−0.003, +0.050], 2.9 s). Qwen3 solo (sin promediar) queda en 0.632–0.636, igual que gte solo. El top 5 no cambia (73 %): sube el primer lugar de 56 % a 62 %. Validado de punta a punta con la función de producción: 0.626 → 0.659 (+0.033 [+0.014, +0.055]). La mejora es positiva en las tres tandas, pero es la mejor de varias variantes probadas sobre las mismas preguntas: el valor exacto puede estar algo inflado. Sin V2 (candidatos solo de e5), igualar al Máximo exige 100 candidatos y Qwen3 en los 20 mejores (0.663), con 4 veces el tiempo.

## Ideas que no mejoraron el Máximo (183 preguntas, mismas condiciones)
- **Stemmers y lematizadores** (Snowball, Light de Savoy y Minimal de Lucene portados, simplemma) como tercera lista junto a palabras y prefijos: ΔMRR entre −0.017 y +0.007; Snowball en lugar de los prefijos −0.012; Snowball solo −0.053. LanceDB usa el mismo Snowball (y su idioma por defecto es inglés).
- **Cascadas** (Snowball encuentra y prefijos ordenan, y al revés): −0.003 a −0.051.
- **Más candidatos** para el reordenador (30 a 60), con y sin vectores: +0.000 a +0.003 de MRR aunque la cobertura sube de 150 a 163 de 183 (el cuello de botella es el orden, no encontrar).
- **Fusionar variantes** del Máximo (promedio z o de posiciones, 5 o 10 mejores) por RRF: 0.653–0.655 contra 0.658; dos corridas iguales dan exactamente lo mismo.
- **Mezclar** el orden del reordenador con el de BM25 por RRF: −0.014 a −0.052.
- **Contexto del turno anterior** antepuesto al turno (versión sin LLM del «contextual retrieval»): −0.012 (solo turnos cortos) y −0.031 (todos).
- **Instrucción de tarea** de Qwen3-Reranker en español o inglés en lugar de la de fábrica: −0.004 a −0.006.
Sin probar por costo: contexto escrito por un modelo de lenguaje local, datos extraídos por turno (key expansion de LongMemEval) y afinar el reordenador con tus registros de uso (`--util` / `--inutil`) cuando se acumulen. Punto débil conocido: las preguntas de «dos pasos» (≈ 30 % en el top 5).

## ¿Y los modelos sin V2?
Con los mismos modelos pero sin BM25: **e5 solo 0.357** (peor que V2 solo); e5 → gte con 20, 50 y 100 candidatos: 0.496, 0.555 y **0.591**; contra el profundo (0.625) la diferencia con 100 candidatos no es significativa (−0.034, IC95 [−0.087, +0.017]) pero cuesta 5 veces más trabajo del reordenador. Con 100 candidatos gana en las preguntas difíciles (0.534 contra 0.475) y pierde en las literales. La respuesta correcta estaba entre los 100 primeros candidatos en 153 de 183 preguntas con vectores y en 163 con BM25: se complementan.

## Lo que no funcionó: un modelo propio pequeño
Se probó una «bolsa de raíces» (vectores de palabras iniciados con e5 más un peso por palabra) entrenada por **destilación** de dos reordenadores (≈ 4,700 preguntas calificadas por los maestros). Resultado: solo MRR 0.208; reordenando los 20 de V2, 0.351 contra 0.466 de V2; mezclado con V2, −0.037. Causas probables: sin contexto no capta paráfrasis, vectores iniciales de palabras sueltas, y consultas sintéticas con mucho traslape de palabras con su turno. **Lección:** con pocos miles de ejemplos conviene usar modelos preentrenados y medirlos, no entrenar uno desde cero. Si se retoma: afinar `e5-small` (un transformer) con negativos duros, etiquetas de un cross-encoder y consultas reales.

## Cómo se entrenaron los dos modelos (fuentes públicas)
- **multilingual-e5-small** ([informe técnico](https://arxiv.org/abs/2402.05672)): parte de un transformer preentrenado; ≈ 1,000 millones de pares con pérdida contrastiva y, después, ≈ 1.6 millones de ejemplos etiquetados con negativos duros y destilación de un cross-encoder.
- **gte-multilingual-reranker-base** ([mGTE](https://arxiv.org/abs/2407.19669)): encoder de ≈ 300 M de parámetros entrenado desde cero con MLM sobre ≈ 1 billón de tokens y luego un cross-encoder con pérdida contrastiva y negativos duros.
- **Qwen3-Reranker-0.6B** ([informe técnico de Qwen3 Embedding y Reranker](https://arxiv.org/pdf/2506.05176)): reordenador basado en un modelo de lenguaje que acepta una instrucción de tarea; aquí se usa con la instrucción de fábrica (otras no mejoraron).
- **Receta general para adaptar un modelo a un dominio chico** (resumen de la literatura, no verificada aquí): consultas del dominio, negativos duros de un buen recuperador, etiquetas de un cross-encoder y destilación (mejor listwise y junto con la pérdida contrastiva).

## Receta de consulta: la consulta importa más que el modelo (2026-12-09)
Prueba con 28 pedidos reales de un usuario, cada uno con la conversación pasada que de verdad lo resolvió, y viaje en el tiempo: solo cuenta lo que existía antes del pedido. Distintos modelos escribieron la consulta con lo que el asistente tenía a la vista: el mensaje, el mensaje anterior, los últimos turnos y la fecha. Se midió con el modo Máximo, contando en cuántos casos la conversación correcta queda entre los 5 primeros resultados (el máximo posible en esa prueba era 25).

| Quién escribe la consulta | Top 5 de 28 |
|---|---|
| Nadie: las palabras del usuario tal cual | 18 |
| Modelo grande, sin reglas | 24 |
| Modelos chicos y medianos, sin reglas | 17 a 24 |
| Modelos chicos y medianos con `docs/receta-consulta-buscador.md` y la segunda consulta de respaldo | 24 o 25 en todas las corridas |

Lo que más pesó:
1. **Una fecha en la consulta filtra.** Agregar la fecha de hoy bajó un modelo de 24 a 17.
2. **Calcular «el lunes de la semana pasada» falla seguido.** Copiarlo tal cual funciona.
3. **Inventar palabras para alargar la consulta hace perder el resultado.**
4. **La segunda consulta, con otros nombres de lo mismo, estabiliza el resultado.** Con una sola consulta, el mismo modelo varió hasta 3 casos entre corridas.

## Búsqueda automática con la consulta de la receta (2026-12-10)
Mismos 28 pedidos reales, pero contando solo lo que **de verdad le llega al asistente** («acierto visible»): antes, el enrutador de `buscar_todo.py --auto` trataba la consulta reescrita como un mensaje crudo, descartaba las de 1 o 2 palabras y mostraba 2 o 3 conversaciones, aunque la correcta estuviera en el lugar 4 o 5. Ahora (`decidir_consulta`) siempre busca si queda algo buscable y muestra 5 conversaciones.

| Quién escribe la consulta | Antes, 1 consulta | Antes, con la 2.ª | Ahora, 1 consulta | Ahora, con la 2.ª |
|---|---|---|---|---|
| Receta, modelos chicos y medianos (8 corridas, 224 búsquedas) | 73 % | 80 % | **83 %** | **88 %** |
| El asistente en su momento, sin receta (16 casos) | 15 | 15 | **16** | **16** |
| Palabras del usuario tal cual (28) | 17 | 17 | 18 | 18 |

- El techo del modo Máximo en esa prueba es 83 % con una consulta: lo que falla ahora ya solo falla en el orden del modelo, no en el enrutador.
- Las reglas para mensajes crudos (`--mensaje`) deciden igual que antes en 291 mensajes de prueba.
- La carpeta sin `.venv` ni `venv`: igual en las 54 consultas de evaluación (MRR 0.825), un poco mejor en 34 casos reales (0.577 → 0.582) y más rápida (14 → 11 ms por consulta).
- Costo: ≈ +270 tokens de salida por búsqueda.
- Cifras de un solo usuario; mide con las tuyas.

## Dónde tuvo presencia Claude: modo global y mapa de lugares (2026-12-09)
Prueba con usuarios ficticios (HOME falso, sin red): 33 de 33. Un proyecto; varias carpetas (una borrada); solo sesiones «Local» sin carpeta (→ global); carpeta personal (→ global); `~/.config/claude` y `CLAUDE_CONFIG_DIR`; sin conversaciones; índice con varias fuentes que ya no borra las de otras carpetas; instalación global idempotente; mapa de lugares (fuera del proyecto, sin ocultas ni temporales, antiguos, crecimiento, revisión cada 6 h, ajustes del usuario, carpeta borrada). Recorrer 671 transcripciones reales (2.7 GB) toma ≈ 3 s la primera vez; después solo las nuevas.

## Linux en contenedores y formato de Windows (2026-12-09)
Cada distribución en su propio contenedor (1 GB de RAM, 2 CPU, uno a la vez), con un usuario normal, el paquete en `~/Descargas`, tres conversaciones ficticias y **sin red** durante las pruebas. Se instaló con la recomendación del propio descubrimiento y se buscó lo sembrado.

| Distribución | Python | Descubre e instala | Busca | Pruebas | Bloqueo de red de sistema |
|---|---|---|---|---|---|
| Ubuntu 24.04 | 3.12.3 | sí (proyecto recomendado) | sí, 1.º lugar | 37/37 y 13/13 (la 11 se salta: no hay Python viejo) | **filtro seccomp**: 8/8 (unshare falla aquí) |
| Debian 13 | 3.13.5 | sí | sí, 1.º lugar | 37/37 y 13/13 | filtro seccomp: 8/8 |
| Fedora 45 | 3.15.2 | sí | sí, 1.º lugar | 37/37 y 13/13 | filtro seccomp: 8/8 |
| Debian 12 | 3.11.2 | descubre; **se niega a instalar** y dice cómo conseguir 3.12 en Debian | — | (exigen 3.12) | filtro seccomp: 8/8 |
| Linux donde `unshare -rn` sí funciona (escritorio normal; simulado) | 3.13.5 | — | — | — | **red vacía + filtro seccomp**: 8/8 |

**Corte de red de raíz en Linux (`sin_red_linux.py`).** Un filtro seccomp del kernel, sin root ni paquetes, que funciona donde `unshare` y `bwrap` no (Ubuntu 24.04 con AppArmor, contenedores): el kernel rechaza todo socket (IPv4, IPv6, Unix, netlink, paquetes crudos), `io_uring`, `ptrace` y `pidfd_getfd` para el modelo y todos sus hijos; solo deja el par local `socketpair(AF_UNIX)`, que Python usa por dentro y no llega a ninguna red. Las 8 comprobaciones (`pruebas/probar_sin_red_linux_2026-12-09.py`), **con la red del contenedor conectada**: ningún socket ni DNS; un nieto (sh → python) hereda el corte (`NoNewPrivs 1`, `Seccomp 2`); otro filtro que todo lo permite no lo afloja; el socket de bajo nivel (`_socket`) también da EACCES; igual con el Python de un entorno virtual. Antes de usar cualquier aislante, el buscador exige que cada intento dé «sin permiso» (un equipo desconectado no cuenta como aislado); en macOS da «aislado» con `sandbox-exec` y «hay red» sin él.

**Modelos de punta a punta en Ubuntu 24.04, con la red conectada** (contenedor de 1.8 GB): `preparar_profundo.py` pidió `python3.12-venv` con un mensaje claro, instaló torch solo CPU (`2.15.0+cpu`, sin bibliotecas de NVIDIA; el entorno ocupa 1.3 GB) y el blindaje comprobó que el corte bloquea la conexión de bajo nivel y que los dos modelos funcionan dentro; `verificar_aislamiento.py`: todo en orden. Búsqueda Ligero y Profundo: el resultado sembrado en 1.er lugar; el proceso del modelo, visto por el kernel, con `NoNewPrivs 1` y `Seccomp 2`; pico de memoria 1.0 GB (Ligero) y 1.45 GB (Profundo). El Máximo (Qwen3) no se probó en contenedor por memoria.

**No probado:** x86_64 real (los números de llamadas al sistema son los de la tabla del kernel; esta Mac solo corre aarch64 y la emulación no sería representativa). Comprobarlo en un x86_64 toma un segundo: `python3 -I scripts/buscador/sin_red_linux.py --probar` debe decir `sin-red`. Windows se probó después en un equipo real (sección «Windows 11 real»).

## Windows 11 real (2026-12-10)
Windows 11 Pro para ARM (26H2), en una máquina virtual **sin red**, con el Python 3.15 oficial de python.org y `LongPathsEnabled=0` (el valor de fábrica). Un kit copia el paquete a Descargas, siembra tres conversaciones ficticias (acentos, ñ, espacios y una carpeta con ruta de 315 caracteres), instala con la recomendación del propio descubrimiento, corre los hooks como los corre Claude Code (sin consola), busca lo sembrado y corre las pruebas automáticas.

- **Primera corrida: 7 de 16.** Tres errores propios de Windows, ya corregidos:
  1. La ruta de Python (con `\`) se metía sin escapar en el JSON de los hooks: el instalador fallaba y, en cascada, los hooks, el mapa y las búsquedas.
  2. Las conversaciones de carpetas con ruta de más de 260 caracteres se saltaban: ahora se leen con el prefijo `\\?\`.
  3. Los lugares fuera del proyecto se guardaban con `/` y los demás con `\`: el mismo lugar no coincidía.
- **Segunda corrida: 20 de 20.**
  - Descubrimiento con acentos, ñ, espacios y la ruta de 315 caracteres.
  - Instalación verificada sola.
  - Los 4 hooks sin consola: salen con 0 y no ensucian el contexto; el de cada mensaje inyecta las directivas afines.
  - Las 4 búsquedas encuentran lo sembrado en 1.er lugar, incluida la ruta larga.
  - El mapa de lugares.
  - El modo con modelos se niega a correr porque Windows no puede cortar la red sin administrador.
  - Pruebas automáticas 37/37 y 13/13.
- El aviso «este equipo tiene WSL» ahora solo sale si hay una distribución instalada (`wsl.exe` viene de fábrica en Windows 11).
- **No probado:** Windows x64 nativo. El código es Python puro y usa las mismas funciones del sistema.

## Lecciones operativas
- **Prueba sobre copias del índice y de los vectores.** Abrir el índice real en otro modo lo vació y borró los vectores; todo se regenera, pero la prueba salió en ceros.
- **Prueba el hook con una sesión distinta por mensaje:** con una sola, el tope por sesión lo calla y parece roto.
- **Los números de línea de las directivas se mueven** al agregar una: en las pruebas, resuélvelos por el texto.
- **«hoy» no debe tapar otra fecha** («el mes pasado hablamos de X, ¿cómo lo cambiaría hoy?»).
- **Pega consultas cortas y específicas** al buscador; con el mensaje completo se diluye el ranking.

## Comparativas: conjuntos de preguntas y cómo leerlas
Las cifras de la imagen y del README salen de **conjuntos distintos** y no se pueden mezclar:
- **183 preguntas** (92 + 54 difíciles + 37 nuevas): comparativas finales (modos, modelos sin V2, reordenadores).
- **92 preguntas** (documentadas y no documentadas): «el camino» (de la búsqueda solo en carpeta hasta el reordenador). Clasificación objetiva: *documentada* = el ancla de la respuesta aparece en documentos o memorias (57); *no documentada* = no aparece (35), por eso la búsqueda en carpeta saca 0 % ahí **por construcción**.
- **77 preguntas** (48 independientes + 29 de calibración): vectores solos contra BM25 y afinación de BM25.
- **48 preguntas independientes** (redactadas por un subagente a partir de turnos aleatorios, anclas validadas): búsqueda en carpeta 19 % contra índice de sesiones 54 %.
Sesgos a tener presentes: las preguntas las redactaron modelos y no la persona; la respuesta siempre existe en el índice de sesiones (los métodos de sesiones parten con ventaja sobre la búsqueda en carpeta); las cifras con pocas preguntas tienen intervalos amplios; las evaluaciones de herramientas de terceros son de octubre y noviembre de 2026 y se hicieron leyendo documentación, README y código (solo graphify se ejecutó, sin LLM y sin llaves de API).

## Alternativas consideradas (resumen; la tabla completa está en el README)
Graph y RAG con grafos (graphify; no para recuperar conversaciones), servicio de vectores (Qdrant; innecesario: ≈ 22 mil vectores = ≈ 34 MB), solo semántico (e5-small 57 % y bge-m3 56 % contra BM25 61 %), modelo propio pequeño (MRR 0.208), matemática clásica entrenada (42 % sola), afinar BM25 (27 variantes y 64 configuraciones sin mejora), MemPalace (sus dos ideas probadas por separado: el índice de sesiones sí, el guardado al compactar no), stemmers y lematizadores en español, LanceDB, cascadas, más candidatos, fusión de variantes, contexto del turno anterior, instrucciones para Qwen3 y JEV (ver «Ideas que no mejoraron el Máximo»), servicios que envían texto fuera (mem4dev), plugins que resumen con un LLM (claude-mem), qmd (no probado) y Engram (no evaluado).
