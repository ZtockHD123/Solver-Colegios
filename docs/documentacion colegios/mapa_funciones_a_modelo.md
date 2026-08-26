# Mapa función por función: del modelo matemático del profesor Segovia al código

**Fecha**: 22 de agosto de 2026. Complementa a
[`auditoria_exhaustiva_restricciones.md`](./auditoria_exhaustiva_restricciones.md)
(que compara restricción por restricción) con la vista complementaria que
falta: **función por función**, recorriendo cada archivo de
`src/problem/horarios_escolares/` en el orden en que un vector de
prioridades realmente los atraviesa, sin saltarse ninguna. Cada entrada
dice: qué hace, qué parte del modelo de
`Documentacion_Proyecto.md` adapta, y cómo.

## 0. La adaptación de fondo, antes de entrar a las funciones

El modelo del profesor Segovia es un **MILP exacto**: variables binarias
$x, z, U, Y, v, n, B, Col$, etc., y un solver de programación lineal entera
que garantiza el óptimo (o prueba que no existe solución). Este código
**no resuelve un MILP** — implementa una **heurística constructiva**
(matching + coloreo de grafos Dsatur) envuelta en una **metaheurística**
(SBOA, ya existente en el framework), donde:

- Un vector continuo $\vec{x}\in[0,1]^{dim}$ (la "solución" que manipula
  SBOA) **no es** el conjunto de variables del MILP — es un vector de
  **prioridades** que un **decodificador determinístico**
  (`decoder.decodificar`) traduce a un horario completo.
- El horario que produce el decodificador es **siempre sintácticamente
  válido** (nunca hay dos clases en el mismo bloque, nunca se excede un
  tope duro de construcción) — lo que puede fallar es la **calidad**
  (permanencia física alta) o dejar **currícula sin ubicar**, no la
  estructura.
- Por eso, casi ninguna función de abajo "verifica una desigualdad y
  rechaza" como haría un solver MILP — en cambio, **construye directamente
  una solución que ya cumple la restricción por cómo fue construida**, o
  **calcula el valor derivado directo** (ej. $Span_{d,s}$) en vez de
  inferirlo de variables auxiliares ($f,\ell,Pre,Post$).

Esto explica un patrón que se repite en casi todas las entradas de abajo:
**"variable del modelo" → "campo de una estructura de datos ya construida",
en vez de "variable del modelo" → "variable de decisión + restricción que
la acota"**.

---

## 1. Capa de datos — `instancia.py`

Define las estructuras que reemplazan a los conjuntos y parámetros del
modelo ($D, R^{Med}, P, A$, etc.). Es una traducción directa; acá no hay
heurística, solo estructura.

| Función/clase | Qué es | Qué adapta del modelo |
|---|---|---|
| `Periodo` (dataclass) | orden, tipo, nombre, duracion_min | $P$, $\delta_p$. El campo `tipo` (`"clase"`\|`"recreo"`\|`"jefatura"`) reemplaza a tener $P^{Clases}$/$P^{Recr}$ como conjuntos separados — son subconjuntos derivados con un filtro, no estructuras propias. `"jefatura"` es un tercer tipo que el documento no contempla (RLE.08 extendido). |
| `Docente` (dataclass) | nombre, disponibilidad (dict), jornada_contractual_min, horas_no_lectivas_semanales_min | $D$, $Disp_{d,s,p}$ (como diccionario disperso en vez de tabla completa 0/1), $J_d^{Contr}$. `horas_no_lectivas_semanales_min` reemplaza a $T_d^{NL}$/$n_{d,s,p}$ agregados (ver §9.1 de la auditoría exhaustiva — $n$ nunca se implementó por bloque). |
| `Docente.disponible(dia, orden)` | método | Acceso a $Disp_{d,s,p}$, con `False` por defecto si no hay dato — evita tener que declarar explícitamente cada `0`. |
| `Curso` (dataclass) | codigo, nombre, max_bloques_dia, requiere_colacion_est, bloques_habilitados_dia | $R^{Med}$ (cada `Curso` = un par $(c,r)$, ej. "1MA" codifica nivel+paralelo en un solo string), $MaxDay_c^{\rho_c}$ (`max_bloques_dia`), $ReqCol_{c,r,s}^{Est}$ (`requiere_colacion_est`). `bloques_habilitados_dia` es la capacidad física real (RCP.02, dato sin usar en un chequeo dedicado — ver auditoría §5). |
| `CargaCurricular` (dataclass) | curso, asignatura, bloques_semanales, habilitados | $L_{c,r,a}^{Reg}$ (`bloques_semanales`) + $Q_{d,a,c}$ ya pre-filtrado dentro de `habilitados` (una tupla de nombres elegibles, no una tabla booleana aparte que hay que consultar cada vez). |
| `OfertaNoRegular` (dataclass) | agrupamiento, grupo_simultaneidad, modalidad, cursos, asignatura, seccion, docente, bloques_semanales, habilitados | Unifica $\Pi^{Opt}/\Pi^{Elect}/\Pi^{Dif}$, $K^{Elect}/K^{Dif}$, $L^{Elect}_{a,\pi,g}/L^{Dif}_{a,\pi,g}$ y $Q$ en una sola estructura — ver la nota arquitectónica de la auditoría exhaustiva §2 (ya conversada en detalle). |
| `Instancia` (dataclass grande) | dias, periodos, docentes, cursos, cargas, jefatura, ofertas_no_regulares, y ~13 parámetros normativos/blandos | $S$, $P$, $D$, $R^{Med}$, $Pjef$ (`jefatura`, como dict curso→docente en vez de tabla booleana), y todos los parámetros escalares: $\Theta$, $P^{Col-Doc}/P^{Col-Est}$, $JMax_d^{Contr}$, $\psi$, $MaxLabDay_d$, $\mathcal{r}/\mathcal{t}$, $LM_a$, $PM_p$, $ReqDays$, $MinRun/MaxRun$, $MinNL$. |
| `Instancia.periodos_clase()` | filtro | $P^{Clases}$ |
| `Instancia.periodos_recreo()` | filtro | $P^{Recr}$ |
| `Instancia.periodos_jefatura()` | filtro | Sin equivalente formal — soporte de la extensión RLE.08 |
| `Instancia.bloques_clase()` | (día,orden) para todo $P^{Clases}\times S$ | El dominio plano sobre el que itera Nivel 2 — versión aplanada de $S\times P^{Clases}$ |
| `Instancia.periodo_por_orden(orden)` | lookup | — |
| `Instancia.es_intermedio(dia, orden_recreo, activos, docente)` | función booleana directa | Implementa $B_{d,s,p}\ge Y_{d,s,p^-}+Y_{d,s,p^+}-1$ (RLD.04) como cálculo directo, no como desigualdad que un solver deba satisfacer |
| `instancia_ejemplo()` | fixture | Instancia de juguete ("Colegio Ejemplo") para tests/demos — no adapta nada del modelo, es solo un dato de prueba |

---

## 2. Capa de ingesta — `convertir_excel_fases.py`

Aquí es donde $Disp_{d,s,p}$, $Q_{d,a,c}$, $L_{c,r,a}^{Reg}$, $Pjef_{d,c,r}$,
etc. **dejan de ser abstractos** y se llenan con datos reales del colegio.
No es heurística de optimización — es la traducción Excel → `Instancia`,
con el criterio (establecido desde el inicio de esta revisión) de nunca
adivinar en silencio: todo dato ambiguo o faltante genera un aviso.

| Función | Qué hace | Nota |
|---|---|---|
| `leer_bloques(ruta_excel)` | Parsea la hoja única "Datos_Entrada" en bloques nombrados por título "FASE N · Familia" | Genérico por posición, no hardcodea números de fila |
| `_col`, `_normalizar`, `_minutos` | Helpers: extraer columna, normalizar 'º'/'°', convertir "HH:MM"→minutos | `_normalizar` existe porque el Excel real mezcla ambos símbolos entre hojas distintas |
| `_grupo_simultaneidad(agrupamiento, asignatura, modalidad)` | Calcula la llave de agrupamiento (adapta $K^{Elect}/K^{Dif}$) | Optativa: toda la oferta es un solo grupo (RCP.03 punto 2). Electiva/Diferenciado: usa el sufijo "G\<n\>" del nombre real de la asignatura |
| `construir_instancia(bloques)` | La función grande: puebla CADA campo de `Instancia` desde las 15 hojas del Excel | Aquí nacen $Disp$ (hoja "Disponibilidad docente"), $Q$ (hoja "Habilitaciones", cruzada contra regulares Y franjas desde agosto 2026), $Pjef$ (hoja "Jefatura de curso"), $L^{Reg}$ (hoja "Carga curricular — regulares"), y las validaciones de alcance por nivel de RCP.03/04/05 (agregadas 22-ago) |
| `main(ruta_excel, ruta_salida)` | CLI: lee, construye, corre `chequeo_factibilidad_necesaria`, escribe el JSON | Punto de entrada del script — no es parte del pipeline de optimización, se corre una sola vez por cambio de dato |

`io/io_instancias.py` (serialización `Instancia`↔JSON) es exactamente análogo
en espíritu — pura plomería de datos, sin lógica del modelo. No se detalla
función por función porque ninguna adapta una restricción.

---

## 3. Nivel 1 y 1.5 — `nucleo/construccion.py` (parte 1: quién dicta qué)

| Función | Nivel | Qué hace | Qué adapta |
|---|---|---|---|
| `Nodo` (dataclass) | — | id, tipo, cursos, docentes, demanda, etiqueta, secciones, bloques_asignados | Reemplaza a $x/z$: en vez de una variable binaria por (docente,curso,asignatura,día,período), es UN objeto cuya lista `bloques_asignados` se llena progresivamente. Ver auditoría §2 |
| `Nodo.satisfecho` | — | `len(bloques_asignados) >= demanda` | RCP.01 evaluado a nivel de nodo |
| `ResultadoConstruccion` (dataclass) | — | nodos, grilla, ocupacion_curso, ocupacion_docente, bloques_sin_ubicar | `ocupacion_curso` ES $u_{c,r,s,p}$; `ocupacion_docente` ES $v_{d,s,p}$ (y la base de $Y_{d,s,p}$) |
| `asignar_docentes(instancia, prioridad_docente)` | 1 | Para cada carga regular, elige UN docente entre los habilitados, con score = prioridad − 0.15×carga_ya_asignada (equilibrio de carga) | RLE.11 ($z_{d,c,r,a}^{Reg}$, decidido de una vez, no una variable que un solver deba fijar); fuerza RLE.08 literal (Orientación→jefe) cuando aplica. Adapta el "problema de asignación/transporte" del §6.3 del documento — pero con un score greedy, no un algoritmo de asignación óptimo (ej. húngaro) |
| `construir_nodos_franja(instancia, id_inicial)` | 1.5 | Agrupa `ofertas_no_regulares` por `grupo_simultaneidad` en un solo `Nodo` tipo `"franja"` por grupo | RCP.03/04/05 — la sincronización $U_{k,s,p}$ que el documento pide para las 3 modalidades, aplicada de una sola vez (ver nota arquitectónica ya conversada) |

---

## 4. Nivel 2 — `nucleo/construccion.py` (parte 2: en qué bloque)

Este es el corazón del decodificador: coloreo de grafos con grado de
saturación (Dsatur), adaptando el §6.4 del documento.

| Función | Qué hace | Qué adapta |
|---|---|---|
| `_construir_adyacencias(nodos)` | Dos nodos son adyacentes si comparten CUALQUIER docente o CUALQUIER curso | RLE.01 + RLE.02 combinadas en un solo grafo de conflicto (§6.1 del documento) |
| `_bloques_ocupados_por_vecinos(nodo, nodos_por_id, adj)` | Qué (día,orden) ya ocupan los vecinos de un nodo | Helper de soporte para el filtrado de candidatos |
| `_tramo_si_se_agrega(instancia, docente, dia, orden_nuevo, ocupacion_docente)` | Si se agregara este bloque, ¿cuál sería el tramo CONTINUO resultante? (camina hacia afuera mientras haya actividad) | $W^{Doc}/I_{p,q}$ (RLD.03) calculado de forma **anticipada**, antes de que el bloque se coloque — el documento lo define como verificación posterior, acá se usa preventivamente |
| `_sellaria_racha_sin_colacion(instancia, docente, dia, orden_nuevo, ocupacion_docente)` | ¿Esta colocación sellaría una racha ≥Θ sin ningún hueco? | La mitad "prevención" de RLD.03 — evita, cuando hay alternativa, crear el problema que `completar.py` tendría que resolver después |
| `_candidatos_validos(instancia, nodo, ocupados_por_conflicto, ocupacion_curso_dia, ocupacion_docente)` | Filtra bloques válidos: sin conflicto (RLE.01/02), todos los docentes disponibles (RLE.06), sin exceder el tope diario del curso (RJE.01); clasifica los que sobreviven en 3 niveles de riesgo (sella colación estudiantil reservada / sella racha docente riesgosa) | RLE.01/02/06, RJE.01, y la prevención de RJE.02/RLD.03 combinadas en un solo filtro |
| `_elegir_color(candidatos, docentes, ocupacion_docente, prioridad)` | Ordena candidatos por compactación (distancia a bloques ya ocupados del docente ese día); usa el valor de prioridad del vector para elegir CUÁL de la lista ordenada tomar | Intento de adaptar RPE.01 — pero, como ya se documentó, la prioridad puede elegir el candidato MENOS compacto de la lista (⚠️, ver auditoría §8) |
| `_asignaciones_jefatura(instancia)` | Asignación determinística e incondicional del jefe a "Jefatura" (Bloque 0), todos los días | Extensión de RLE.08 (ver auditoría §4, sin equivalente formal directo) |
| `colorear_dsatur(instancia, nodos, prioridad_nodo)` | EL bucle principal: siembra Jefatura, ordena nodos por grado de saturación (desempate con prioridad), coloca cada bloque con `_candidatos_validos`+`_elegir_color`, repara con `_reparar_swap` si no hay candidato, cuenta `bloques_sin_ubicar` si tampoco eso funciona | Adapta el §6.4 completo del documento — el algoritmo constructivo central que reemplaza al solver MILP |
| `_reparar_swap(instancia, nodo, nodos_por_id, adj, ocupacion_curso_dia, ocupacion_docente)` | Si un nodo se queda sin candidatos, intenta mover un bloque ya colocado de un vecino (que comparte docente o curso) para liberar espacio | La "reparación local" del §6.4/§6.6 del documento — alternativa heurística al backtracking exacto de un solver MILP |

---

## 5. Nivel 2.5 — `nucleo/completar.py` (recreo y colación)

| Función | Qué hace | Qué adapta |
|---|---|---|
| `GrupoB` (dataclass) | recreo_docente, colacion_docente, colacion_estudiantil, docentes_sin_colacion_posible, cursos_sin_colacion_posible | $B_{d,s,p}$, $Col_{d,s,p}^{Doc}$, $Col_{c,r,s,p}^{Est}$ — como conjuntos ya decididos, no variables de un LP |
| `completar_grupo_b(instancia, resultado)` | En orden: (1) recreo docente intermedio vía `es_intermedio()` — RLD.04; (2) colación docente vía `_colacion_requerida_y_candidato()` — RLD.03; (3) colación estudiantil — RJE.02 | Adapta literalmente el §6.5 del documento, "Nivel 2.5 — Completar $n,B,Col^{Doc},Col^{Est}$" (salvo $n$, que no se calcula acá — ver §9.1 de la auditoría) |
| `_colacion_requerida_y_candidato(instancia, docente, dia, resultado, grupo_b)` | Detecta rachas GENUINAMENTE continuas (corregido 22-ago) y, si alguna llega a Θ, busca un candidato en `periodos_colacion_doc` (preferido) o cualquier bloque de clase libre (fallback) dentro del tramo activo del día | RLD.03 completo — la función más revisada de toda esta sesión (ver auditoría §7.3 y `sugerencias_y_cambios.md` §1.9) |

---

## 6. Orquestación y chequeo pre-vuelo — `nucleo/decoder.py`

| Función | Qué hace | Qué adapta |
|---|---|---|
| `_n_franjas(instancia)`, `dimension(instancia)` | Cuentan cuántas "decisiones" hay (cargas + franjas + bloques por nodo) para saber el largo del vector | §6.11 "definición formal del espacio de búsqueda" — el tamaño de $\vec{x}\in[0,1]^{dim}$ |
| `_partir_vector(instancia, vector)` | Corta el vector en la parte que decide docentes y la que decide bloques | §6.12 "codificación por prioridades" |
| `ResultadoDecodificacion` (dataclass) | diagnostico, grilla, grupo_b, nodos, vector_procesado | El "individuo evaluado" completo que ve la metaheurística |
| `decodificar(instancia, vector)` | LA función central: `asignar_docentes` → `construir_nodos_franja` → `colorear_dsatur` → `completar_grupo_b` → `evaluar`, en ese orden | Todo el mapeo modelo→horario en una sola llamada — el "decoder" que reemplaza a "correr el solver MILP" |
| `ChequeoFactibilidad` (dataclass), `chequeo_factibilidad_necesaria(instancia)` | Condiciones NECESARIAS (no suficientes), baratas, antes de construir nada: habilitación (RLE.07/08), tope-vs-físico (RJE.01), déficit agregado (RCP.01/03-05), consistencia de franjas simultáneas, disponibilidad agregada (RLE.06), colación apuntando a un período de clase real (RLE.05) | §6.2 "chequeo de factibilidad necesaria (pre-vuelo)" |

---

## 7. Nivel 3 / Función Objetivo — `nucleo/objetivo.py`

| Función | Qué hace | Qué adapta |
|---|---|---|
| `Diagnostico` (dataclass) | perm_fis_min, bloques_sin_ubicar, colaciones_incumplidas, colaciones_est_incumplidas, violaciones_jornada_laboral, penalizacion_blanda, fitness, factible, detalle_jornada, detalle_recreo_legal | El resultado final: valor de FO + estado de cada restricción dura |
| `_offsets_minutos(instancia)` | (inicio,fin) acumulado por orden | $\tau_p^{ini}/\tau_p^{fin}$ |
| `activos_por_docente_dia(instancia, resultado, grupo_b)` | Une clase+recreo+colación por (docente,día) | $Y_{d,s,p}$ agregado |
| `spans_por_docente_dia(instancia, resultado, grupo_b)` | `fin(último activo) − inicio(primer activo)` | $Span_{d,s}$ (RLD.07) calculado directo, sin $f,\ell,Pre,Post$ |
| `calcular_perm_fis(instancia, resultado, grupo_b)` | Suma de todos los `Span` | $Perm_d^{Fis}$ — el término PRINCIPAL de la FO |
| `evaluar(instancia, resultado, grupo_b)` | Combina `perm_fis` + penalización dura (RCP.01/03-05 vía `bloques_sin_ubicar`×10.000, RLD.03 vía `colaciones_incumplidas`×2.000, RJE.02 vía `colaciones_est_incumplidas`×2.000, RLD.01/02/05/06 vía `violaciones_jornada_duras`×3.000) + penalización blanda (`calcular_penalizacion_rpe`) | La función objetivo completa del §5.4 del documento — reemplazando los términos $\lambda$ (que en un MILP hacen un trade-off suave) por penalizaciones grandes que en la práctica actúan casi como restricciones duras (técnica estándar de metaheurística: "penalizar fuerte" en vez de "prohibir estructuralmente") |

---

## 8. RLD — `nucleo/jornada_laboral.py`

| Función | Qué hace | Qué adapta |
|---|---|---|
| `ViolacionJornada` (dataclass) + `.dura` | codigo, docente, detalle | Registro de qué restricción de jornada falló y para quién |
| `_minutos_por_docente(pares, instancia)` | Suma duraciones para una lista de (docente,día,orden) | Helper de agregación |
| `verificar_jornada_laboral(instancia, resultado, grupo_b)` | RLD.01 ($J_{FxDoc}\le$ techo), RLD.02 ($T_L\le\psi\times$techo), RLD.05 (`Span`≤tope diario) | Las 3 restricciones de jornada que SÍ pueden fallar (dependen de decisiones de Nivel 1/2, no están garantizadas por construcción) |
| `detalle_recreo_legal(instancia, resultado, grupo_b)` | Calcula, por docente, `(recreo_real, mínimo_legal_según_fórmula)` — sin bloquear nada | RLD.06, con fines puramente informativos desde la decisión de equipo del 22-ago (ver auditoría §7.6) |

---

## 9. RPE — `nucleo/rpe.py`

| Función | Qué hace | Qué adapta |
|---|---|---|
| `_min_dias_exigidos(instancia, bloques_semanales)` | Lookup en `dias_min_por_bloques` | $ReqDays$ |
| `_penalizacion_rpe02(instancia, resultado)` | Penaliza asignaturas de alta carga fuera de la mañana | RPE.02 ($\lambda^{LM,PM}$) |
| `_penalizacion_rpe03(instancia, resultado)` | Penaliza cuando los días usados por un nodo caen bajo `_min_dias_exigidos` | RPE.03 (holgura $\varsigma^{Reg}$, sin la variable $\Gamma$ auxiliar) |
| `_runs(ordenes_ordenados)` | Largos de corridas de enteros consecutivos | Helper puro, sin equivalente formal directo |
| `_penalizacion_rpe04(instancia, resultado)` | Por nodo, penaliza corridas fuera de `[min_run_preferido, max_run_preferido]` | RPE.04 |
| `_penalizacion_rpe05(instancia, resultado, grupo_b)` | Penaliza huecos docentes internos más cortos que `no_lectivo_min_preferido` | RPE.05 |
| `calcular_penalizacion_rpe(instancia, resultado, grupo_b)` | Suma las 4 anteriores | El bloque RPE completo de la FO — nota: RPE.01 no tiene función propia acá, vive implícito en `calcular_perm_fis` (ver auditoría §8) |

---

## 10. Auditoría post-hoc — `nucleo/auditoria.py`

**Importante**: este módulo NO participa del bucle de optimización — corre
DESPUÉS, sobre un resultado ya decodificado, solo para diagnóstico
(§"Cómo se resuelve" de `mapa_restricciones.md`). Es la única capa que
vuelve a verificar explícitamente cosas que la construcción ya garantiza
por diseño (RLE.01/02) — como red de seguridad, no como mecanismo de
control.

| Función | Qué audita |
|---|---|
| `_auditar_no_solapamiento(grilla)` | RLE.01/RLE.02 — re-verificación defensiva sobre la grilla final |
| `_auditar_disponibilidad(instancia, grilla)` | RLE.06 |
| `_auditar_regulares(instancia, nodos)` | RLE.07, RLE.11, RCP.01 (regulares) |
| `_auditar_jefatura(instancia, grilla)` | RLE.08 |
| `_auditar_franjas(nodos)` | RCP.03/04/05 |
| `_auditar_carga_diaria(instancia, nodos)` | RJE.01 |
| `_auditar_grupo_b_y_jornada(grupo_b, diagnostico)` | RJE.02, RLD.03, RLD.01/02/05, RLD.06 (informativo) |
| `_auditar_rpe(diagnostico)` | RPE.01-05 (agregado, siempre INFO) |
| `auditar(instancia, resultado)` | Orquesta todas las anteriores |
| `imprimir_reporte(hallazgos)` | Salida de texto para consola/CLI |

---

## 11. Capa de presentación — `io/vistas.py`, `io/exportar_excel.py`

Ninguna de estas funciones adapta una restricción — son, literalmente,
"tomar `grilla`+`grupo_b` (que ya cumplen todo lo de arriba) y mostrarlas
en una tabla de texto o un `.xlsx`". Se listan por completitud, ya que
"no podemos saltarnos nada":

- `vistas._separar_por_docente_y_curso`, `_celda_docente`, `_celda_curso`,
  `_celda_con_relleno`, `_formato_tabla`, `vista_docente`, `vista_curso`,
  `todas_las_vistas_docente`, `todas_las_vistas_curso` — arman las tablas
  de texto plano usadas en `demo.py`/consola.
- `exportar_excel._clasificar_celda_docente`, `_clasificar_celda_curso`,
  `_armar_filas`, `_escribir_hoja`, `exportar_docente_excel`,
  `exportar_curso_excel` — arman los `.xlsx` reales que revisamos en esta
  sesión (los de `outputs/horarios/colegio_real/`).

---

## 12. Resumen: qué tipo de adaptación es cada pieza

Para cerrar, agrupando las ~70 funciones de arriba por el TIPO de
adaptación que representan:

1. **Traducción directa de estructura de datos** (sin heurística):
   `instancia.py` completo, `convertir_excel_fases.py`, `io_instancias.py`.
2. **Cálculo directo que reemplaza variables auxiliares + restricciones**
   (el resultado es matemáticamente equivalente, sin riesgo de
   inconsistencia porque no hay nada que un solver pudiera decidir mal):
   `es_intermedio`, `spans_por_docente_dia`, `activos_por_docente_dia`,
   `_offsets_minutos`, todo lo marcado ✅\* en la auditoría exhaustiva.
3. **Heurística constructiva que GARANTIZA una restricción por diseño**
   (nunca puede fallar, no hace falta verificarla): `_construir_adyacencias`
   + `colorear_dsatur` (RLE.01/02), `Instancia.periodos_clase/recreo`
   (RLE.05/RJE.03), `construir_nodos_franja` (RCP.03/04/05).
4. **Heurística constructiva que INTENTA cumplir una restricción, con
   penalización si falla** (puede fallar, y el fitness lo penaliza fuerte
   en vez de bloquear estructuralmente): `colorear_dsatur`+`_reparar_swap`
   (RCP.01), `_colacion_requerida_y_candidato` (RLD.03),
   `completar_grupo_b` (RJE.02), `verificar_jornada_laboral` (RLD.01/02/05).
5. **Preferencia blanda incorporada al fitness** (nunca bloquea,
   solo ordena entre soluciones factibles): `rpe.py` completo, la parte
   de `_elegir_color` que intenta compactar (RPE.01, ⚠️ no siempre
   efectiva).
6. **Extensión razonada del equipo, sin equivalente en el extracto del
   documento**: `_asignaciones_jefatura`, `Instancia.periodos_jefatura`
   (RLE.08/Jefatura), `detalle_recreo_legal` (RLD.06 informativo).
7. **Decisión de equipo que reemplaza deliberadamente una fórmula del
   documento**: el criterio de RLD.06 (22-ago), la exclusión de "Jefatura"
   de $T_L$ (21-ago).
8. **Diagnóstico posterior, fuera del bucle de optimización**:
   `auditoria.py` completo.
9. **Presentación pura, sin lógica del modelo**: `vistas.py`,
   `exportar_excel.py`.
