# Receta universal: cómo escribir la consulta para el buscador

> **Resumen:** Criterio de búsqueda general: pasos que sigue cualquier asistente (Claude, Gemini, Codex u otro, de cualquier tamaño), para cualquier área y cualquier persona, para convertir el pedido del usuario en UNA consulta antes de usar un buscador de conversaciones o documentos. Es la directiva 00B de este paquete; se midió con 28 pedidos reales (2026-12-09).

_(versión 2026-12-10; cómo se midió: `docs/resultados.md`, secciones «Receta de consulta» y «Búsqueda automática con la consulta de la receta».)_

## Para qué sirve
Sirve igual en ventas, legal, finanzas, marketing, operaciones o sistemas. El usuario escribe poco: «¿te acuerdas de esto?», una captura, «sigue con lo de ayer». El buscador no ve tu conversación: solo ve la consulta. Si le pasas las palabras del usuario tal cual, encuentra lo buscado en 18 de 28 casos. Si sigues esta receta, con la segunda consulta del paso 8 cuando hace falta, en 24 o 25 de 28 (el máximo posible en esa prueba era 25), con modelos chicos y medianos por igual. No gasta tokens aparte: es parafrasear dentro de tu misma respuesta.

## Los pasos

**Paso 1. Junta lo que tienes a la vista.**
- El mensaje actual del usuario.
- Su mensaje anterior.
- Los últimos 2 o 3 turnos de la conversación.
- Lo que dice una captura o un texto pegado: léelo, porque lo que dice es justo lo que hay que buscar.

**Paso 2. Saca los nombres concretos:** lo que distingue ese asunto de cualquier otro. Haz una lista mental de:
- personas, equipos, clientes, proveedores;
- proyectos, productos, campañas, sucursales, lugares;
- documentos y archivos: contratos, cláusulas, facturas, folios, tickets o códigos (por ejemplo `PROJ-482`, `factura A-1093`);
- cifras o montos que se mencionaron;
- sistemas o herramientas;
- frases textuales: un mensaje de error, el asunto de un correo, el nombre de una junta.

**Paso 3. Escribe UNA consulta con esos nombres.**
- Empieza por el nombre más específico (un folio, un código, un nombre propio, una frase textual).
- Si se sabe qué se hizo y sobre qué, inclúyelo: «revisar cláusula de penalización», «editar tablero de ventas».
- Usa las palabras que se habrían escrito en la conversación pasada, no las del pedido de hoy.
- Corrige los errores de dedo («elr ender» → «el render»).
- Largo normal: de 3 a 12 palabras.

**Paso 4. Fechas: cópialas tal cual, nunca las calcules ni las agregues.**
- Si el usuario se refiere a un momento («ayer», «la semana pasada», «el lunes de la semana pasada», «el 12 de noviembre»), copia esa expresión tal como la dijo. El buscador la convierte en días.
- No la conviertas tú a `2026-11-10`: es fácil equivocarse de día.
- Nunca pongas la fecha de hoy ni una fecha que el usuario no dijo. Una fecha en la consulta filtra: si es la equivocada, el buscador no encuentra nada.

**Paso 5. Quita el relleno.** Estas palabras no ayudan y estorban:
- «recuerdas», «te acuerdas», «conversación», «tema», «captura», «imagen»;
- el nombre del usuario o del asistente;
- «por favor», «verifica», «revisa», «analiza».

**Paso 6. No inventes.**
- Cada palabra de la consulta tiene que salir del mensaje, del contexto o de la captura.
- Si solo hay una pista, búscala sola: no le agregues suposiciones para que se vea más larga.

**Paso 7. Revisa antes de buscar.** Contesta las cuatro preguntas:
1. ¿Tiene al menos un nombre concreto?
2. ¿Hay alguna fecha que el usuario no dijo? Quítala.
3. ¿Hay alguna palabra de relleno? Quítala.
4. ¿Cada palabra sale de lo que tienes a la vista? Si no, quítala.

**Paso 8. La segunda consulta: siempre si la pregunta es por cómo están las cosas hoy; en las demás, solo si no aparece lo que buscas.** Este paso es el que vuelve confiable la receta: con una sola consulta, el mismo modelo a veces acierta y a veces no; con la segunda, acierta casi siempre.
- **Pregunta por el estado actual** (una regla o política vigente; un dato o configuración actual: qué sistema, qué cuenta, dónde vive algo, quién se encarga de qué; un proceso o costumbre vigente): haz la segunda consulta **siempre**, aunque la primera parezca traer la respuesta. Lo que cambió con el tiempo suele aparecer primero en su versión vieja, que parece una respuesta y se toma por buena. Lee los dos juegos de resultados mirando las fechas; si aparecen dos versiones, manda la más reciente y di que la otra quedó superada. **Si dudas de si la pregunta es por el estado actual, trátala como si lo fuera:** cuesta una búsqueda más.
- **Cualquier otra pregunta** (qué pasó, qué se dijo, cuándo, por qué quedó así): haz la segunda consulta solo si entre los resultados no está claramente lo que buscas.
- Usa OTROS nombres de lo mismo: la persona en vez del ticket, el error textual en vez del sistema, el nombre largo en vez de la sigla, el nombre nuevo en vez del viejo.
- No repitas la primera con sinónimos.
- Máximo 2 consultas por pedido.
- _Medido por el autor (2026-12-14): revisando si la respuesta final traía la versión vigente, en 93 preguntas (21 de ellas reales) la segunda consulta en preguntas de estado actual subió de 58 % a 73 % sin empeorar 183 preguntas de control; leer más resultados de una sola consulta no ayudó, porque la versión nueva no salía en la primera búsqueda. Es orientación: mide con lo tuyo._

## Ejemplos

| Lo que escribe el usuario | Lo que tienes a la vista | Consulta |
|---|---|---|
| «¿cómo quedó lo del contrato de Grupo Norte?» | Revisaban la cláusula de penalización por entregas tardías | `contrato Grupo Norte cláusula penalización entregas tardías` |
| «lo de la campaña que no jaló» | La campaña «Regreso a clases» tuvo pocos clics en Facebook | `campaña Regreso a clases Facebook pocos clics` |
| «revisa lo de Ana de ayer» | Ana pidió un reporte de ventas por sucursal | `Ana reporte ventas por sucursal ayer` |
| «mira esto» + captura | La captura dice «Factura A-1093 rechazada: RFC del receptor no válido» | `factura A-1093 rechazada RFC receptor no válido` |
| «¿te acuerdas de lo de Zafiro?» | Nada más | `Zafiro` (sola; no le agregues suposiciones como «proyecto» o «cliente») |
| «sigue con PROJ-482» | El ticket se llama «Índice por estatus en la tabla de pedidos» | `PROJ-482 índice estatus tabla pedidos` |
| «lo que vimos la semana pasada del inventario de Monterrey» | Nada más | `inventario Monterrey la semana pasada` (la fecha, copiada tal cual) |
| «¿quién aprueba hoy los reembolsos?» | Nada más (es pregunta por el estado actual) | 1.ª `aprobación reembolsos responsable`; 2.ª, siempre: `política devoluciones autoriza gerente finanzas cambio` (otros nombres de lo mismo; si una dice «lo aprueba Marta» en marzo y otra «desde junio lo aprueba Finanzas», manda la de junio) |

**Consulta mal hecha:** `recuerdas la conversación del tema de Ana 2026-12-09 por favor`. Tiene relleno («recuerdas», «conversación», «tema», «por favor»), la fecha de hoy (filtra a hoy y no encuentra lo de antes) y ningún nombre concreto además de Ana. Bien hecha: `Ana reporte ventas por sucursal`.

## Notas para quien instala el buscador
- Con el buscador de este proyecto, toda consulta va por `buscar_todo.py "<consulta>" --auto`, aunque quede de 1 o 2 palabras: con la consulta de la receta el enrutador siempre busca si queda algo buscable, decide la fuente (carpeta, conversaciones o las dos) y muestra 5 resultados de conversaciones (2 o 3 de la carpeta). Para buscar solo en conversaciones también sirve `buscar_sesiones.py "<consulta>"`.
- La receta no depende del modelo ni del área. Se probó con modelos chicos y medianos, y con las reglas por escrito todos llegan al mismo nivel. Si un modelo nuevo se equivoca, se mejora la redacción de esta receta, no se hace una receta aparte.
- Los ejemplos son inventados a propósito: no salen de ninguna conversación real, para que la receta sirva a cualquier persona sin exponer datos.
