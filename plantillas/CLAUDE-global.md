# Memoria local de conversaciones (instalación global: sirve en cualquier carpeta y en las sesiones sin carpeta)

- **Preguntas sobre lo hablado y no documentado** («¿qué dijimos de X?», «¿qué decidimos?», «¿qué comando corrimos?») o antes de afirmar «no consta»: busca en tus conversaciones pasadas con la skill `buscar-conversaciones`.
- **Antes de cualquier búsqueda, escribe la consulta con `{BRAIN}/docs/receta-consulta-buscador.md`:** nunca la frase del usuario tal cual.
- Comando: `"{PY}" -I "{BRAIN}/scripts/buscador/buscar_sesiones.py" "<consulta escrita con la receta>" --excluir <uuid de la sesión actual>` (5 resultados). Busca en todas las conversaciones listadas en `~/.memoria-local/fuentes.txt`. Si lo buscado no aparece claramente, UNA segunda consulta con otros nombres de lo mismo.
- **Dónde buscar:** `~/.memoria-local/lugares.md` es el mapa de los lugares donde Claude tuvo presencia en este equipo (conversaciones, contexto y carpetas donde escribió o leyó archivos; se revisa solo al abrir Claude Code). Léelo antes de buscar a ciegas o de decir que algo no existe.
- El resultado es un mapa: abre el rango citado, mira la fecha y verifica el estado vivo antes de afirmar.
