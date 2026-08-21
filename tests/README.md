# `tests/` — qué es esto y para qué se usa

Esta carpeta **no es parte del solver**. Nada de acá corre cuando ejecutás
`demo.py`, `main.py` o cualquier comando normal del framework. Es código
aparte, que solo corre cuando vos (o alguien) decide chequear que todo
sigue funcionando — antes de dar por bueno un cambio.

Se llama `tests/` porque es el nombre estándar de Python: la herramienta
que los corre (`pytest`) busca automáticamente una carpeta con ese nombre
y archivos que empiecen con `test_`. Si la carpeta tuviera otro nombre,
`pytest` no la encontraría sola.

## Cómo correrlos

```bash
cd src
python -m pytest ../tests/ -q                                  # todos (285 al momento de escribir esto)
python -m pytest ../tests/ -k horarios -q                      # solo los del dominio de horarios escolares
python -m pytest ../tests/test_rld03_colacion_docente.py -v    # uno puntual, con detalle
```

Si todos pasan (puntitos verdes, `285 passed`), el código sigue
comportándose como se espera. Si algo falla, te dice exactamente qué
archivo y qué línea — es la forma más rápida de enterarte de que algo se
rompió, sin tener que correr el solver completo y revisar el resultado a
mano.

## Qué prueba cada archivo

| Archivo | Qué verifica |
|---|---|
| `test_auditoria.py` | Que el auditor de restricciones (`auditoria.py`) detecte violaciones de verdad, no que siempre diga "OK" sin fijarse |
| `test_convertir_excel_fases.py` | Que el conversor Excel real → JSON (`convertir_excel_fases.py`) lea bien los datos del colegio |
| `test_domain_registry.py` | El registro de dominios del framework general (no es específico de horarios) |
| `test_exportar_excel.py` | Que los `.xlsx` que se exportan salgan bien formados |
| `test_familia_he.py` | Que la familia `he01`-`he05` (`familia_facil.py`) siga siendo "fácil": factible casi siempre |
| `test_generar_horarios.py` | El CLI que lee un experimento ya terminado en la BD y genera las grillas |
| `test_horarios_escolares_domain.py` | La integración del dominio con el framework (dimensión, límites, evaluación) |
| `test_horarios_escolares_pipeline.py` | El camino completo real: registrar el dominio, poblar la BD, correr un experimento |
| `test_jefatura_bloque0.py` | El mecanismo de "Jefatura" (Bloque 0) específicamente |
| `test_poblar_db.py` | El script que encola experimentos en la base de datos |
| `test_reparaciones_menores.py` | El swap de reparación local dentro del coloreo Dsatur |
| `test_resolve_effective_max_iter.py` | Cálculo de iteraciones efectivas del framework general |
| `test_rld03_colacion_docente.py` | La colación docente (RLD.03) — acá vive la regresión del bug corregido en agosto 2026 |
| `test_vistas.py` | Las vistas de consola (horario por docente/curso en texto) |

## Por qué importa (ejemplo real de esta sesión)

Cuando se reordenaron los ~18 archivos de `problem/horarios_escolares/` en
`nucleo/`/`io/`, hubo que reescribir 26 líneas de `import` en todo el
repo. Mover archivos y tocar imports a mano es fácil de romper sin darse
cuenta — correr `python -m pytest ../tests/ -q` después del movimiento fue
lo que confirmó, en segundos, que ningún import había quedado mal, en vez
de descubrirlo recién corriendo el solver de verdad varios pasos después.
