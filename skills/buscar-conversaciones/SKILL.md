---
name: buscar-conversaciones
description: Busca en las conversaciones pasadas de Claude Code y en los archivos del proyecto (100 % local) cuando el usuario pregunta qué se dijo, decidió, corrió o devolvió antes, al empezar una tarea nueva y antes de afirmar «no consta» o «no hay». Primero escribe la consulta con la receta (directiva 00B) y después corre buscar_todo.py --auto.
---

# Buscar en conversaciones pasadas (y en los archivos del proyecto)

Usa esta skill cuando la pregunta es sobre **lo hablado y no documentado** («¿qué dijimos de X?», «¿por qué quedó así?», «¿qué comando corrimos?», «¿qué decidimos el 12 de enero?»), al **empezar una tarea nueva** o un ticket pegado, o cuando vayas a responder «no consta» sin haber mirado.

## Cómo
0. **Dónde:** si no sabes en qué lugar pasó algo o dónde quedó un archivo, lee `~/.memoria-local/lugares.md` (mapa de los lugares donde Claude tuvo presencia: conversaciones, contexto y carpetas de archivos). Las conversaciones ya están todas indexadas; los archivos se buscan con tus herramientas de archivos dentro de esos lugares.
1. **Escribe la consulta con la receta** `docs/receta-consulta-buscador.md` (directiva 00B). Nunca pases el mensaje del usuario tal cual:
   - junta lo que tienes a la vista: el mensaje, el anterior, los últimos turnos y lo que diga una captura o un texto pegado;
   - UNA consulta con los nombres concretos (personas, clientes, proyectos, folios, sistemas, frases textuales), con los errores de dedo corregidos;
   - las fechas, tal como las dijo el usuario («ayer», «la semana pasada»): no las conviertas ni agregues la de hoy, porque una fecha filtra;
   - sin relleno («recuerdas», «conversación», «tema», «captura») ni palabras inventadas. Si solo hay una pista, búscala sola.
2. **Corre** `python3 -I scripts/buscador/buscar_todo.py "<consulta>" --auto --excluir <uuid de la sesión actual>` (el uuid sale del nombre del `.jsonl` de la sesión actual). Con la consulta de la receta, el enrutador **siempre busca** si queda algo buscable (aunque sea una sola palabra), elige la fuente (archivos del proyecto, conversaciones o las dos) y muestra **5 resultados de conversaciones** y 2 o 3 de la carpeta. Para buscar solo en conversaciones: `python3 -I scripts/buscador/buscar_sesiones.py "<consulta>" --excluir <uuid>`.
3. **La segunda consulta**, con OTROS nombres de lo mismo (la persona en vez del ticket, el error textual en vez del sistema, el nombre largo en vez de la sigla, el nombre nuevo en vez del viejo): **siempre** si la pregunta es por cómo están las cosas hoy (regla vigente, dato o configuración actual, quién hace qué; si dudas, cuenta como actual), aunque la primera parezca traer la respuesta; lee los dos juegos mirando las fechas y, si salen dos versiones, manda la más reciente y di que la otra quedó superada. En cualquier otra pregunta, solo si lo buscado no aparece claramente. Máximo 2 consultas por pedido. Un resultado con `[SUPERADO]` es la versión vieja: la línea de la marca dice qué es lo vigente y dónde.
4. **Modo:**
   - **Modo base (sin bandera):** el que el usuario haya elegido (con `--modo`); por defecto **Máximo** si está instalado (≈ 7–12 s) y, si no, **Profundo** (≈ 5–9 s). En Windows no hay modelos: se usa el Ultra ligero.
   - **Urgente** («lo necesito YA», «apúrate», «urgente»): `buscar_todo.py` lo detecta y busca en rápido; con `buscar_sesiones.py`, agrega `--ligero`. Si no encuentra nada o termina con «→ Sugerencia: confianza baja», dile al usuario que no encontraste nada y que sigues con una búsqueda completa, y córrela sin `--ligero`.
   - **`--ultraligero` (o `--solo-v2`):** sin modelos (≈ 0.1 s) y de menor precisión; solo si el usuario lo elige.
5. **Lee el resultado como un mapa:** abre el rango citado (`uuid:línea` en el `.jsonl`, o `ruta:línea` en la carpeta), confirma, mira la fecha (puede haber decisiones superadas) y verifica el estado vivo.
6. **Registra el uso:** con `buscar_sesiones.py`, `--util N` si el fragmento sirvió y `--inutil N` si no. Con `buscar_todo.py`, cuando detectes que se cumplieron los criterios de la tarea (no al terminar la conversación), `--etiqueta v1|v2|ambas|ninguna "<tarea>" --id <búsqueda>` con la fuente que aportó: así el enrutador se calibra solo (`docs/criterio-busqueda.md`).

## Límites
- Busca en las fuentes de `~/.memoria-local/fuentes.txt` (el instalador pone ahí todas tus conversaciones: proyectos, sesiones «Local» sin carpeta y carpeta personal); sin ese archivo, solo en las del proyecto actual (otra carpeta con `--sesiones`).
- El índice guarda todo sin enmascarar: es una copia sensible; `--ocultar` solo enmascara al mostrar.
- Si el modo con modelos no está instalado, avisa y usa V2: en macOS y Linux se instala con `python3 -I scripts/buscador/preparar_profundo.py` (Ligero y Profundo) y, opcional, `preparar_maximo.py` (Máximo); son las únicas partes con red.
- Las preguntas con dos partes en turnos distintos («¿cómo se llamó X y cuándo hicimos Y?») fallan más: si no aparecen las dos, busca cada parte por separado (cuenta como la segunda consulta).
- Si no aparece nada tras la segunda consulta, no digas «no hay»: dilo con la confianza que tengas y revisa documentos y memoria.
