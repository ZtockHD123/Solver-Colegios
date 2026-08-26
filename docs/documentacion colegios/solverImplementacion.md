# Implementación del Solver — Horarios Escolares

Documento de referencia técnica del dominio `H_E`, implementado
en `src/problem/horarios_escolares/` y conectado al framework en
`src/solver/domain_managers/horarios_escolares.py`. Describe la arquitectura,
el mapeo completo de las 31 restricciones del modelo a código, las
limitaciones deliberadas, y cómo correr y verificar el dominio.

Complementa (no reemplaza) a [`Documentacion_Proyecto.md`](./Documentacion_Proyecto.md)
(estado del arte, modelo matemático completo, planteamiento de la solución
y restricciones explicadas de forma simple), que describe el problema y el
diseño de la solución a nivel teórico. Este documento describe el código
que los implementa, tal como existe hoy.

## Contenido

1. [Estado general](#1-estado-general)
2. [Arquitectura: encoding y pipeline de decodificación](#2-arquitectura-encoding-y-pipeline-de-decodificación)
3. [Estructura de archivos](#3-estructura-de-archivos)
4. [Mapeo restricción → código](#4-mapeo-restricción--código)
5. [Limitaciones y decisiones de diseño deliberadas](#5-limitaciones-y-decisiones-de-diseño-deliberadas)
6. [Integración con el Domain Registry / BD](#6-integración-con-el-domain-registry--bd)
7. [Cómo correr y verificar](#7-cómo-correr-y-verificar)

---

## 1. Estado general

Las **31 restricciones** del modelo (RLE ×11, RCP ×5, RJE ×3, RLD ×7, RPE ×5)
están cubiertas por el código, con una salvedad documentada explícitamente
(**RCP.02**, ver §5). Cada restricción cae en una de tres categorías:

- **Verificada en tiempo de ejecución** por `auditoria.py` (OK/VIOLADA) —
  aplica a las que sí pueden fallar dado que la construcción es heurística
  (matching + Dsatur + reparación local), no un solver exacto.
- **Garantizada por construcción** — la restricción es, en esta
  representación (grilla derivada directamente de `bloques_asignados`, sin
  variables auxiliares tipo `Y`, `v`, `u`, `B`, `Huec` del modelo MILP
  original), estructuralmente imposible de violar. No tiene un chequeo
  dedicado porque no hay nada que verificar: estas restricciones existen
  en el modelo (`Documentacion_Proyecto.md`, Parte II §5.5) para *vincular*
  variables de una formulación exacta que este solver no usa.
- **Penalización blanda** (RPE) — nunca vuelve infactible una solución,
  solo penaliza el fitness.

Test suite específica del dominio: **258 tests, todos pasando**
(`tests/test_auditoria.py`, `test_horarios_escolares_domain.py`,
`test_horarios_escolares_pipeline.py`, `test_convertir_excel_fases.py`,
`test_familia_he.py`, `test_exportar_excel.py`, `test_generar_horarios.py`,
`test_vistas.py`, `test_poblar_db.py`, `test_rld03_colacion_docente.py`,
`test_reparaciones_menores.py`, `test_jefatura_bloque0.py`).

> **Notas de una revisión posterior (agosto 2026)** — cuatro hallazgos, los
> cuatro con test de regresión, más la implementación de "Jefatura":
> 1. **RLD.03 (bug real, corregido)**: la búsqueda de colación docente en
>    `completar.py` buscaba un período libre *dentro* de una ventana
>    continua ya construida, lo cual es lógicamente imposible (toda ventana
>    continua está, por definición, 100% ocupada). Esto hacía que
>    `factible` fuera casi inalcanzable sobre datos reales (0/30 en una
>    muestra de `colegio_real.json` antes del fix). Corregido moviendo la
>    prevención a Nivel 2 (`construccion._sellaria_racha_sin_colacion`), con
>    test de regresión en `test_rld03_colacion_docente.py`. Ver §4 (RLD.03).
> 2. **`_reparar_swap` (calidad de heurística, corregido)**: solo probaba
>    liberar un bloque moviendo un vecino que compartía DOCENTE con el nodo
>    atascado, nunca uno que solo compartía CURSO — así que un cuello de
>    botella de "curso sin más días disponibles" (RLE.02) nunca se
>    reparaba aunque el vecino causante tuviera margen para moverse.
>    Corregido en `construccion._reparar_swap` (ya no filtra por docente,
>    prueba con cualquier vecino de `adj`), test en
>    `test_reparaciones_menores.py`.
> 3. **Carga semanal inconsistente en una franja (validación agregada)**:
>    si dos secciones del mismo grupo de simultaneidad declaraban cargas
>    semanales distintas (dato inconsistente — viola RCP.03 punto 3 del
>    modelo), `construir_nodos_franja` tomaba en silencio la mayor,
>    sobre-asignando horas a la sección más liviana. Ahora se detecta y
>    reporta en `chequeo_factibilidad_necesaria` (decoder.py) y como aviso
>    en `convertir_excel_fases.py`, en vez de "arreglarse" en silencio.
> 4. **Docente "fantasma" en `habilitados` (validación agregada)**: un
>    nombre en `CargaCurricular.habilitados` que no existe en
>    `instancia.docentes` (p.ej. un typo en la hoja "Habilitaciones" del
>    Excel) nunca se validaba para cargas regulares — a diferencia de las
>    ofertas no regulares, que sí lo hacían. `asignar_docentes` podía
>    elegir igual ese nombre: sin disponibilidad que consultar (RLE.06 sin
>    efecto), nunca verificado en jornada laboral (RLD.01-06), e invisible
>    en las vistas/exportes por docente. Ahora se valida en
>    `chequeo_factibilidad_necesaria` y se filtra con aviso en el conversor.
> 5. **"Jefatura" (Bloque 0) — RLE.08 sobre el equivalente REAL, implementado**:
>    hasta esta revisión, RLE.08 solo forzaba la asignatura literal
>    `"Orientación"` — que no existe en `colegio_real.json`. Revisando el
>    Excel crudo se confirmó que **"Jefatura" (Bloque 0, Observación: "Hora
>    de curso con profesor(a) jefe(a)")** es el verdadero equivalente
>    ("Consejo" es una asignatura regular DISTINTA, sí delegable a otro
>    docente — no hay ninguna inconsistencia ahí). Se modeló como un nuevo
>    tipo de período (`tipo="jefatura"`, fuera de `periodos_clase()`) con
>    asignación DETERMINÍSTICA en `construccion._asignaciones_jefatura`
>    (no consume dimensión del vector). Dos bugs reales encontrados
>    DURANTE la implementación, antes de que llegaran a `main`:
>    - La primera versión condicionaba la asignación a
>      `docente.disponible()` — pero ningún jefe declara disponibilidad en
>      el horario de Bloque 0 (esa ventana es para clases regulares, un
>      concepto distinto), así que la asignación quedaba vacía para
>      TODOS los cursos. Corregido: es incondicional.
>    - Una vez incondicional, `auditoria._auditar_disponibilidad` (RLE.06)
>      empezó a marcar cada entrada de Jefatura como violación, porque
>      RLE.06 no sabía que debía aplicar solo a `P^Clases`. Corregido.
>
>    Efecto colateral deseado: la permanencia física (`Perm^Fís`) y la
>    jornada laboral (RLD.01/02/05/06/07) de los jefes ahora cuentan
>    correctamente los ~15 min/día de Jefatura, que antes se sub-contaban.
>    Test de regresión completo en `test_jefatura_bloque0.py`.
>
> Además, una verificación empírica adicional confirmó que **RJE.02
> (colación estudiantil) siempre se satisface cuando corresponde** — 0
> fallos en 340 semillas combinadas (instancia_ejemplo + he01-05 +
> colegio_real).

---

## 2. Arquitectura: encoding y pipeline de decodificación

### 2.1 Priority-vector encoding

SBOA (y cualquier metaheurística del framework) trabaja sobre un vector
continuo `x ∈ [0,1]^dim`. Ese vector **no representa directamente** las
variables del modelo (no hay un bit por cada `x_{d,a,c,s,p}`); representa
**prioridades** que un decodificador constructivo traduce en un horario
siempre factible por construcción — es el mismo patrón usado en otros
dominios de este framework para representaciones donde codificar
directamente las variables produciría demasiadas soluciones infactibles.

`dimension(instancia)` (`decoder.py`) fija el tamaño:

```
dim = n_docentes + n_cargas_regulares + n_grupos_de_simultaneidad
```

- 1 prioridad por **docente** → orienta el matching de Nivel 1.
- 1 prioridad por **carga regular** (asignatura×curso) → orienta el orden
  de coloreo de Nivel 2.
- 1 prioridad por **grupo de simultaneidad** (Optativa/Electiva/Plan
  Diferenciado) → mismo rol que la anterior, para los nodos de franja.

### 2.2 Grupo A / B / C (Documentacion_Proyecto.md, Parte III §3.2)

- **Grupo A** — variables de libre decisión, buscadas por la metaheurística
  vía prioridades: qué docente dicta cada carga, en qué bloque se ubica
  cada nodo (regular o franja).
- **Grupo B** — variables de bajo grado de libertad, completadas
  determinísticamente DESPUÉS de fijar Grupo A: recreo docente, colación
  docente, colación estudiantil.
- **Grupo C** — variables totalmente derivadas: permanencia física (Span),
  minutos de jornada, indicadores de violación de jornada laboral.

### 2.3 Pipeline de `decodificar()` (`decoder.py`)

```
vector[0,1]^dim
   │
   ├─ Nivel 1   asignar_docentes()          construccion.py   → nodos regulares (matching greedy tipo GAP,
   │                                                              RLE.08 fuerza jefatura en "Orientación")
   ├─ Nivel 1.5 construir_nodos_franja()     construccion.py   → nodos de franja (Optativa/Electiva/Dif.,
   │                                                              agrupados por grupo_simultaneidad)
   ├─ Nivel 2   colorear_dsatur()            construccion.py   → grilla (regulares + franjas, un solo grafo
   │            (siembra "Jefatura" primero,                      de conflictos), con reparación local (swap)
   │             RLE.08 real §2.6 — determinística,
   │             no es un Nodo)
   ├─ Nivel 2.5 completar_grupo_b()          completar.py      → GrupoB: recreo docente, colación docente,
   │                                                              colación estudiantil
   └─ Nivel 3   evaluar()                    objetivo.py       → Diagnostico: fitness, factible, jornada
                                                                   laboral (jornada_laboral.py) + blandas
                                                                   RPE (rpe.py)
```

`ResultadoDecodificacion` (retorno de `decodificar()`) trae `diagnostico`,
`grilla`, `grupo_b`, `nodos` (regulares + franjas, con `bloques_asignados`
— la fuente de verdad) y `vector_procesado`.

### 2.4 El concepto de "nodo" y por qué existe

`Nodo` (`construccion.py`) unifica cargas regulares (1 docente, 1 curso) y
franjas no regulares (N docentes, N cursos, N secciones simultáneas) bajo
una misma abstracción para que **un solo Dsatur** coloree ambos tipos a la
vez: `_construir_adyacencias()` conecta dos nodos si comparten cualquier
docente o cualquier curso, sea cual sea su tipo.

La grilla de salida etiqueta cada entrada con `(etiqueta, nodo_id)`:
`grilla[(dia,orden)][f"{docente}:{curso1}+{curso2}"] = (etiqueta, nodo_id)`.
El `nodo_id` es lo que permite distinguir dos secciones **legítimamente
simultáneas** de la misma franja (mismo `nodo_id`, comparten curso, no es
choque) de un choque real (cursos compartidos entre `nodo_id` distintos) —
sin este tag, RLE.02 tendría falsos positivos en cualquier Optativa/Electiva
con más de una sección.

### 2.5 Grupo de simultaneidad vs. agrupamiento

Un `agrupamiento` (columna del Excel) puede contener varios subgrupos
independientes que **no** deben bloquearse entre sí — típicamente Plan
Diferenciado con G1/G2/G3 en secciones separadas. `_grupo_simultaneidad()`
(`convertir_excel_fases.py`) extrae el patrón `G\d+` del nombre de la
asignatura para separar estos subgrupos; validado contra datos reales:
13 grupos de simultaneidad correctos a partir de 31 ofertas.

### 2.6 "Jefatura" (Bloque 0) — RLE.08 sobre el equivalente real

`ASIGNATURA_ORIENTACION` (§2.3, Nivel 1) solo forzaba el jefe cuando una
carga regular se llamaba literalmente `"Orientación"` — un nombre que no
existe en `colegio_real.json`. Revisando el Excel de origen se confirmó
que **"Jefatura"** (hoja "Asignaturas", Observaciones: **"Bloque 0"**) es
el verdadero equivalente: en la hoja de referencia "Horario actual"
aparece TODOS los días, en el bloque 0 (07:40-07:55, Observación del
período: *"Hora de curso con profesor(a) jefe(a)"*), siempre dictado por
el jefe declarado — a diferencia de **"Consejo"**, una asignatura regular
DISTINTA que el colegio sí delega a veces a otro docente (válido, no una
inconsistencia).

Jefatura no encaja en el patrón Nivel 1/2 normal (no hay nada que decidir:
mismo bloque, mismo jefe, todos los días), así que se modela aparte:

- `Periodo.tipo = "jefatura"` (nuevo, junto a "clase"/"recreo") — queda
  fuera de `periodos_clase()`/`bloques_clase()` a propósito, así que RJE.01,
  RCP.01 y el pool de Nivel 2 nunca lo tocan; RLE.06 tampoco aplica ahí
  (`auditoria._auditar_disponibilidad` lo excluye explícitamente — es
  disponibilidad sobre `P^Clases`, un concepto distinto de la obligación
  de Jefatura).
- `construccion._asignaciones_jefatura(instancia)`: determinística e
  **incondicional** — no se filtra por `docente.disponible()`. Se probó
  contra datos reales que ningún jefe declara disponibilidad en el horario
  de Bloque 0 (esa ventana describe horas para clases regulares); filtrar
  por ella dejaba la asignación vacía para TODOS los cursos.
- `colorear_dsatur` siembra `ocupacion_docente` con estas entradas ANTES
  de construir nada (así la compactación y la prevención de RLD.03 ya ven,
  desde el primer bloque, que el jefe empieza su día en Jefatura) y las
  reinyecta en la reconstrucción final de la grilla. No es un `Nodo`: nunca
  participa de `adj`/`_reparar_swap`, es inmune a que la reparación la mueva.
- No consume dimensión del vector de prioridades — `dimension(instancia)`
  no cambia.

Efecto colateral correcto: Perm^Fís y jornada laboral (RLD.01/02/05/06/07)
de los jefes ahora cuentan los ~15 min/día de Jefatura, que antes se
sub-contaban por no estar modelados. Test de regresión completo en
`tests/test_jefatura_bloque0.py`.

---

## 3. Estructura de archivos

`src/problem/horarios_escolares/` está organizado en 3 niveles (reordenado
agosto 2026 — antes eran 18 archivos sueltos en un mismo directorio, sin
agrupar; ver `docs/documentacion colegios/sugerencias_y_cambios.md` si
hace falta rastrear el porqué):

```
horarios_escolares/
├── instancia.py            # el modelo de datos — empezar por acá
├── nucleo/                 # el pipeline de decodificación + auditor
├── io/                     # serialización JSON, vistas de consola, export Excel
├── demo.py, generar_horarios.py, auditar_resultado.py,   # puntos de entrada CLI
│   validar_familia.py, familia_facil.py,                 # (python -m problem.horarios_escolares.X,
│   familia_progresiva.py, convertir_excel_fases.py       #  rutas de invocación SIN cambios)
└── Instances/               # instancias .json (datos, no código)
```

**Nivel superior** — el modelo de datos y los puntos de entrada de CLI
(cada uno se sigue invocando igual: `python -m
problem.horarios_escolares.<archivo>`, sin el prefijo de subcarpeta):

| Archivo | Responsabilidad |
|---|---|
| `instancia.py` | Dataclasses del modelo de datos (`Periodo`, `Docente`, `Curso`, `CargaCurricular`, `OfertaNoRegular`, `Instancia`) + `instancia_ejemplo()` (toy "Colegio Ejemplo", ejercita las 3 modalidades no regulares y jefatura). |
| `convertir_excel_fases.py` | Conversor del Excel real del colegio (15 hojas) → `Instancia` → `colegio_real.json`. |
| `familia_facil.py` | Familia sintética he01..he05 — instancias con margen holgado para validar el pipeline sin necesitar reparación local. |
| `familia_progresiva.py` | Familia he06..he09 — sube tamaño y restricciones (jefatura, Optativa/Electiva/Diferenciado) de a un escalón hasta igualar el tamaño de `colegio_real`. |
| `validar_familia.py` | CLI: mide empíricamente qué tan "fácil" es cada instancia de la familia (tasa de factibilidad sobre N vectores aleatorios). |
| `demo.py` | CLI: corre SBOA de punta a punta SIN pasar por la BD (usa `MetaheuristicAdapter` directamente) — para ver el dominio funcionando standalone. |
| `generar_horarios.py` | CLI: lee un experimento YA terminado en la BD y genera las grillas (consola o `.xlsx`) — no corre el solver. |
| `auditar_resultado.py` | CLI: lee un experimento YA terminado en la BD y le corre `auditoria.py` — no corre el solver. |

**`nucleo/`** — el pipeline de decodificación (vector → horario → fitness,
§2.3) más el auditor. Orden de lectura recomendado, de "qué decide" a "qué
verifica":

| Archivo | Responsabilidad |
|---|---|
| `construccion.py` | Nivel 1 (`asignar_docentes`, matching greedy tipo GAP) + Nivel 1.5 (`construir_nodos_franja`) + Nivel 2 (`colorear_dsatur`, Dsatur con reparación local por swap) + Jefatura (`_asignaciones_jefatura`, determinística, RLE.08 real — §2.6). |
| `completar.py` | Nivel 2.5 — Grupo B: recreo docente (RLD.04), colación docente (RLD.03), colación estudiantil (RJE.02). |
| `jornada_laboral.py` | Verificación de jornada laboral agregada por docente — RLD.01/02/05/06 (Grupo C, "verificación tardía", solo posible después de fijar Grupo A+B). |
| `rpe.py` | Las 4 preferencias blandas penalizadas explícitamente — RPE.02/03/04/05 (RPE.01 se explica en §4). |
| `objetivo.py` | FO real del modelo (permanencia física semanal), ensambla penalizaciones duras/blandas, decide `factible`, produce `Diagnostico`. |
| `decoder.py` | Ensambla el pipeline completo (§2.3) + `dimension()` + `chequeo_factibilidad_necesaria()` (condiciones necesarias, no suficientes, evaluables antes de construir nada). Punto de entrada del paquete: `decoder.decodificar(instancia, vector)`. |
| `auditoria.py` | Auditor restricción-por-restricción sobre un `ResultadoDecodificacion` ya calculado — usado para diagnóstico manual, no en el bucle de optimización. |

**`io/`** — entrada/salida, no participa del pipeline:

| Archivo | Responsabilidad |
|---|---|
| `io_instancias.py` | Serialización `Instancia` ↔ JSON (formato de archivo de instancia, análogo a los `scpNN.txt` de SCP pero en JSON). |
| `vistas.py` | Traduce `grilla` + `grupo_b` a texto de consola: horario por docente y por curso. |
| `exportar_excel.py` | Igual que `vistas.py` pero a `.xlsx` con color por tipo de bloque (clase/recreo/colación/no disponible), vía `openpyxl`. |

Wiring al framework: `src/solver/domain_managers/horarios_escolares.py` —
`HorariosEscolaresDomainManager(BaseDomainManager)` + `insertar_instancias()`
+ `execute_experiment()` + `_register()` en el Domain Registry.

Instancias (`Instances/`): `he01.json`..`he05.json` (familia sintética
fácil), `he06.json`..`he09.json` (familia progresiva, sube hasta el tamaño
real) y `colegio_real.json` (datos reales: 8 jefaturas, 30 docentes con
`jornada_contractual_min`, 31 ofertas no regulares en 13 grupos de
simultaneidad, `dim=131`).

---

## 4. Mapeo restricción → código

### RLE — Restricciones Lógicas Esenciales (11, todas duras)

| Código | Descripción | Mecanismo |
|---|---|---|
| RLE.01 | No solapamiento docente en un mismo bloque | Garantizada por construcción (`_construir_adyacencias` en `construccion.py` conecta nodos que comparten docente; Dsatur nunca colorea dos nodos adyacentes igual). Verificada además en `auditoria._auditar_no_solapamiento`. |
| RLE.02 | No solapamiento por curso, considerando todas las modalidades | Igual mecanismo, vía curso compartido; el `nodo_id` en la grilla evita falsos positivos entre secciones simultáneas de una misma franja (§2.4). Verificada en `auditoria._auditar_no_solapamiento`. |
| RLE.03 | Vinculación Clase → presencia docente (Y) | Garantizada por representación: no existe una variable `Y` separada de la clase misma — un bloque en `bloques_asignados`/`grilla` **es** la presencia. No aplica un chequeo dedicado. |
| RLE.04 | Vinculación Clase/franja → ocupación del curso (u) | Igual razón que RLE.03: la entrada de `grilla` para ese curso en ese bloque **es** la ocupación. |
| RLE.05 | Uso permitido de cada bloque según su tipo | Garantizada por construcción: `periodos_clase()` (`instancia.py`) excluye los períodos `tipo="recreo"` del dominio de colocación de Nivel 2; recreo/colación se asignan aparte en Nivel 2.5 solo sobre bloques reservados para eso. |
| RLE.06 | Disponibilidad del docente | `_candidatos_validos` (`construccion.py`) descarta cualquier `(dia,orden)` donde `docente.disponible()` sea falso, para todos los docentes del nodo. Verificada en `auditoria._auditar_disponibilidad`. |
| RLE.07 | Habilitación y elegibilidad del docente por asignatura | `asignar_docentes` (`construccion.py`) solo matchea dentro de `carga.habilitados`. Verificada en `auditoria._auditar_regulares`. |
| RLE.08 | Profesor Jefe dicta la asignatura de jefatura de su curso | **Dos mecanismos complementarios, coexisten**: (1) `asignar_docentes` fuerza el jefe cuando la asignatura de una carga regular es literalmente `ASIGNATURA_ORIENTACION` — usado por `instancia_ejemplo()`/familia HE sintética. (2) `construccion._asignaciones_jefatura` — asignación DETERMINÍSTICA e incondicional (no depende de `disponible()`) del jefe a "Jefatura" en todo período `tipo="jefatura"` (Bloque 0), todos los días — el mecanismo que sí aplica sobre `colegio_real.json` (ver §2.6 para el porqué). Ninguno consume dimensión extra del vector para el segundo mecanismo. `chequeo_factibilidad_necesaria` valida que la jefatura declarada exista entre los docentes y que nadie sea jefe de 2+ cursos. Verificada en `auditoria._auditar_regulares` (mecanismo 1) y `auditoria._auditar_jefatura` (mecanismo 2), ambas bajo el código RLE.08. |
| RLE.09 | Definición/acotación de la presencia (Y) | Igual razón que RLE.03/04: no hay variable `Y` auxiliar que definir/acotar por separado. |
| RLE.10 | Una sola actividad por período y docente | Subsumida por RLE.01: el mecanismo de adyacencia por docente compartido es literalmente "un docente no puede estar en dos nodos a la vez en el mismo bloque". |
| RLE.11 | Unicidad del docente por asignatura/modalidad/grupo receptor | `asignar_docentes` fija UN docente por carga antes de Nivel 2 (no hay forma de que dos docentes distintos terminen dictando la misma carga). Verificada en `auditoria._auditar_regulares` (chequeo de `docentes_por_carga`). |

### RCP — Currículum y Plan de Estudios (5, duras)

| Código | Descripción | Mecanismo |
|---|---|---|
| RCP.01 | Carga semanal exacta por asignatura/sección | El Dsatur intenta colorear exactamente `nodo.demanda` bloques por nodo; el déficit (si lo hay) queda en `bloques_sin_ubicar` y se penaliza fuerte (`PENALIZACION_BLOQUE_SIN_UBICAR=10_000` en `objetivo.py`) y bloquea `factible`. Verificada en `auditoria._auditar_regulares` / `_auditar_franjas`. |
| RCP.02 | Carga semanal total del curso, incluyendo horas de libre disposición exógenas | **No implementada** — el modelo de datos (`Instancia`/`Curso`) no tiene el concepto de "horas de libre disposición". Ver §5. |
| RCP.03 | Optativas (1°/2° medio): simultaneidad y bloqueo por nivel | `construir_nodos_franja` agrupa las `OfertaNoRegular` con `modalidad="Optativa"` por `grupo_simultaneidad` en un solo `Nodo` tipo `"franja"`; Dsatur lo colorea como una unidad (todas las secciones, mismos bloques). Verificada en `auditoria._auditar_franjas`. |
| RCP.04 | Electivas (3°/4° medio): simultaneidad por grupos y bloqueo vía agrupamientos | Mismo mecanismo que RCP.03, filtrando `modalidad="Electiva"`. |
| RCP.05 | Plan Diferenciado (3°/4° medio): simultaneidad por grupos | Mismo mecanismo, `modalidad="Plan diferenciado"`; `_grupo_simultaneidad()` separa correctamente G1/G2/G3 (§2.5) para no sobre-bloquear cursos que en realidad son independientes. |

### RJE — Jornada Escolar (3, duras)

| Código | Descripción | Mecanismo |
|---|---|---|
| RJE.01 | Topes diarios de bloques por curso | `_candidatos_validos` descarta bloques que harían exceder `curso.max_bloques_dia`. Verificada en `auditoria._auditar_carga_diaria`. |
| RJE.02 | Colación estudiantil por curso/día en franjas definidas | `completar_grupo_b` (Nivel 2.5) reserva, para cada curso que la requiere (`curso.requiere_colacion_est`), un bloque dentro de `periodos_colacion_est` sin clase; si no encuentra ninguno, lo registra en `GrupoB.cursos_sin_colacion_posible` (penalizado, bloquea `factible`). La construcción de Nivel 2 además **prefiere evitar** los bloques reservados a colación al ubicar clases (fallback solo si no hay alternativa) — evita el "silent failure" que existía antes de esta iteración. Verificada en `auditoria._auditar_grupo_b_y_jornada`. |
| RJE.03 | Recreos estudiantiles: coherencia y bloqueo del curso | Redundante con RLE.05 por diseño explícito del propio modelo (Documentacion_Proyecto.md, Parte II §5.5: "restricción... redundante si RLE.05 está activa"); como Nivel 2 nunca coloca clases en períodos `tipo="recreo"`, no hay nada adicional que verificar. |

### RLD — Normativa Laboral Docente (7)

| Código | Tipo | Descripción | Mecanismo |
|---|---|---|---|
| RLD.01 | **Dura** | Jornada máxima semanal (tope contractual/legal) | `verificar_jornada_laboral` (`jornada_laboral.py`): `J_FxDoc = T_lectivo + T_recreo + T_colación` (con `n=0`, ver §5) comparado contra `min(jornada_contractual_min, jornada_max_legal_min)`. Bloquea `factible`. |
| RLD.02 | **Blanda** (decisión deliberada) | Proporción lectiva máxima (65%) sobre la jornada efectiva | Mismo módulo; se informa/penaliza pero no bloquea `factible`. Ver §5 para la razón exacta. |
| RLD.03 | Dura | Colación docente obligatoria si hay ventana continua ≥ 300 min | Prevención en Nivel 2 (`construccion._candidatos_validos` / `_sellaria_racha_sin_colacion`, `construccion.py`): mientras haya alternativa, evita colocar un bloque que dejaría a un docente en una racha continua ≥ Θ sin ningún período libre en `periodos_colacion_doc` dentro de esa racha — mismo patrón que RJE.02. `completar_grupo_b` → `_ventanas_continuas` (`completar.py`) calcula las ventanas resultantes y coloca la colación en el hueco que Nivel 2 dejó; si de todas formas no hay margen (p.ej. la disponibilidad propia del docente ese día ya es, en sí misma, una racha empaquetada ≥ Θ), se registra en `GrupoB.docentes_sin_colacion_posible` (penalizado, bloquea `factible`) — ahora sí refleja una limitación real de datos, no una búsqueda imposible de satisfacer. |
| RLD.04 | Dura | Registro/validación de recreos docentes | `completar_grupo_b`: `recreo_docente` se calcula directamente como el conjunto de bloques-recreo "intermedios" (`Instancia.es_intermedio()`, docente activo antes Y después) — es la variable ya derivada correctamente, no hay una `B` auxiliar que validar por separado. |
| RLD.05 | Dura | Tope diario de permanencia laboral | `verificar_jornada_laboral` reutiliza `spans_por_docente_dia` (`objetivo.py`, primer bloque activo → último bloque activo, por día) contra `max_permanencia_diaria_min`. Bloquea `factible`. |
| RLD.06 | **Dura** (resuelta 22-ago-2026) | Tiempo mínimo semanal de recreo — según el horario propio del colegio, no la fórmula proporcional | Garantizada por construcción, mismo mecanismo que RLD.04. La fórmula legal se sigue calculando aparte (`jornada_laboral.detalle_recreo_legal`) solo como referencia informativa, sin bloquear ni penalizar. Ver `sugerencias_y_cambios.md` §1.6 (nota: el resto de esta sección aún no se actualizó tras esa decisión). |
| RLD.07 | Dura | Semántica de "primer/último bloque/huecos" por docente-día | `spans_por_docente_dia` (`objetivo.py`) calcula directamente primer/último bloque activo por (docente,día) desde `bloques_asignados` — es la definición operacional usada por RLD.05 y (para huecos) por RPE.05; no requiere una variable `Huec` separada porque se deriva directo de los datos, no se infiere por restricciones lógicas. |

### RPE — Políticas del Establecimiento (5, todas blandas — nunca bloquean `factible`)

| Código | Descripción | Mecanismo |
|---|---|---|
| RPE.01 | Compactación docente (huecos internos) | **"Gratis"**: con contenido activo fijo, minimizar `Perm_Fis` (la FO principal en `objetivo.py`) es matemáticamente equivalente a minimizar los huecos internos — no hay una penalización separada porque ya está cubierta por el objetivo principal. Documentado explícitamente en el docstring de `rpe.py`. |
| RPE.02 | Preferencia matinal para asignaturas de alta carga cognitiva | `_penalizacion_rpe02` (`rpe.py`): penaliza bloques de `instancia.asignaturas_alta_carga` fuera de `instancia.periodos_manana`. |
| RPE.03 | Distribución semanal mínima (evitar concentración) | `_penalizacion_rpe03`: penaliza cuando los días usados por un nodo caen por debajo de `instancia.dias_min_por_bloques[demanda]`. |
| RPE.04 | Preferencia por bloques continuos | `_penalizacion_rpe04`: penaliza corridas (`_runs()`) fuera de `[min_run_preferido, max_run_preferido]`. |
| RPE.05 | Preferencia por huecos docentes no-lectivos ≥ 90 min | `_penalizacion_rpe05`: recorre huecos entre bloques activos (clase+recreo+colación) de un docente en un día y penaliza los que quedan por debajo de `no_lectivo_min_preferido`. |

`calcular_penalizacion_rpe()` suma las cuatro penalizaciones explícitas y se
integra al fitness en `objetivo.evaluar()` junto con la penalización de las
violaciones blandas de jornada (RLD.02/06). `auditoria._auditar_rpe` siempre
reporta `INFO` con el total, nunca `VIOLADA` (coherente con que son blandas).

---

## 5. Limitaciones y decisiones de diseño deliberadas

### 5.1 `n_{d,s,p} = 0` (tiempo no lectivo programado)

El modelo original permite que el solver reserve explícitamente tiempo no
lectivo (`n`) dentro de la jornada de un docente. Esta implementación lo
fija en 0 — no hay ningún mecanismo que reserve "tiempo muerto" a propósito
para un docente. Consecuencia directa: `J_FxDoc = T_L + T_recreo + T_colación`
siempre, sin margen adicional.

Esto hace que **RLD.02** (proporción lectiva ≤ 65% de la jornada efectiva) y
**RLD.06** (recreo mínimo proporcional a lo lectivo) sean estructuralmente
casi imposibles de cumplir para un docente de carga liviana cuyo horario no
llegue a cruzar un recreo dentro de su franja activa — violarían la
restricción **siempre**, sin importar qué vector de prioridades explore la
metaheurística, porque nada en la construcción puede rellenar ese margen.

**Decisión**: RLD.02 y RLD.06 se marcaron `dura=False`
(`jornada_laboral.RESTRICCIONES_BLANDAS`) — se penalizan (para preferir,
entre soluciones igualmente factibles, la que deja más margen), pero no
bloquean `factible`. RLD.01 y RLD.05 no tienen este problema estructural y
se mantuvieron duras. Razonamiento completo documentado en el docstring de
`jornada_laboral.py`.

### 5.2 RLD.03 sigue sin poder garantizarse si la disponibilidad propia del docente ya viene empaquetada

La prevención de Nivel 2 (§4, RLD.03) evita SELLAR una racha ≥ Θ cuando hay
alguna alternativa real — verificado: 0 fallos en 100 semillas sobre una
instancia sintética con holgura real (2 bloques libres de 7 disponibles).
Pero si la disponibilidad declarada de un docente para un día concreto es,
en sí misma, ya una racha continua ≥ Θ sin ningún hueco (p.ej. disponible
exactamente en 6 bloques consecutivos con recreo intermedio, sin ningún
séptimo bloque libre ese día), no hay ninguna elección de Nivel 2 que lo
evite — el problema es de los datos de entrada (disponibilidad demasiado
ajustada), no del algoritmo. En ese caso `docentes_sin_colacion_posible`
queda correctamente poblado y penalizado.

**Confirmado sobre `colegio_real.json`** (revisión agosto 2026): con
vectores aleatorios sin optimizar, RLD.03 aparece violada en 20/20 semillas
de muestra, casi siempre por los mismos 2-3 docentes. Revisando sus datos
declarados directamente:

- **Camilo Aguilera** — disponible el Miércoles *solo* en los bloques
  `[2,3,5,6,8,9]`: exactamente los 6 que, juntos (con el recreo intermedio
  entre medio contando como activo), forman una racha continua de 305 min
  sin ningún hueco. No hay margen posible ese día con esos datos.
- **Andrés Hernández** — disponible solo 3 de 5 días (Lunes, Martes,
  Jueves — nada Miércoles/Viernes), con Lunes y Jueves siguiendo el mismo
  patrón ajustado de 6 bloques que Camilo.

Es la misma tensión de fondo de `n=0` (§5.1) pero manifestada docente por
docente según qué tan angosta sea su disponibilidad declarada, no de forma
global — por eso no se trató igual que RLD.02/06.

**Decisión (agosto 2026)**: se mantiene RLD.03 **dura**, sin ablandar. El
fitness ya penaliza fuerte cada caso (`PENALIZACION_COLACION_INCUMPLIDA =
2_000`) y SBOA con iteraciones reales debería preferir, cuando exista la
opción, repartir la carga hacia otros docentes habilitados en vez de saturar
a estos. Si tras correr un experimento real `factible` sigue sin alcanzarse
por esta causa, las dos salidas reales son: (a) revisar con el colegio si la
disponibilidad declarada de estos docentes específicos puede ampliarse un
bloque, o (b) reconsiderar ablandar RLD.03 igual que RLD.02/06.

### 5.3 RCP.02 no implementada

"Horas de libre disposición" (tiempo curricular exógeno, no asignado por el
solver) no existe como concepto en `Instancia`/`Curso`. Si el colegio
necesita modelar esto, requiere: (a) un campo en `Curso` con las horas de
libre disposición ya fijadas, y (b) una verificación de que
`carga_regular + carga_franjas + libre_disposición == L_total_del_curso`.
No se agregó porque el Excel de datos de entrada (`03 - Datos de Entrada
por Fases.xlsx`) no trae esa información todavía.

### 5.4 Un solo template de periodos por semana

`Instancia.periodos` es una única lista (no varía por día). Si el colegio
real tiene, por ejemplo, jornada distinta los viernes, hay que representarlo
igual manteniendo el mismo template y usando `disponibilidad`/
`max_bloques_dia` por día para acotar, no cambiando la grilla de bloques.

### 5.5 Sin asignación de estudiantes a secciones

Las franjas de Optativa/Electiva registran **secciones** (docente + curso +
bloques), no qué estudiante individual va a cuál sección — eso es un
problema de asignación de alumnos, fuera del alcance de "armar el horario".

### 5.6 Heurística constructiva, no solver exacto

Todo lo "duro" que la construcción puede garantizar por sí misma (RLE
completo, RCP.03-05, RJE.01) lo garantiza siempre. Lo que depende de que
existan suficientes bloques/docentes libres en el momento de colorear
(RCP.01 completo, RJE.02, RLD.03) puede fallar según el vector de
prioridades — por eso existen penalizaciones fuertes
(`PENALIZACION_BLOQUE_SIN_UBICAR`, `PENALIZACION_COLACION_INCUMPLIDA`,
`PENALIZACION_JORNADA_LABORAL`) y por eso `chequeo_factibilidad_necesaria()`
existe: para descartar de entrada instancias donde ni siquiera es posible
en teoría (déficit de disponibilidad agregada, demanda semanal imposible,
etc.), antes de gastar evaluaciones de la metaheurística en ellas.

Confirmado empíricamente (revisión agosto 2026, auditoría sobre 20
vectores aleatorios sin optimizar contra `colegio_real.json`): RCP.01
aparece violada en 20/20 y RCP.03-05 en 3-7/20 — exactamente el
comportamiento esperado de esta categoría (vectores sin optimizar, no una
corrida real de SBOA), no un defecto nuevo. RLE completo, RJE.01/02 y
RLD.01/02/04/05/06 no mostraron ninguna violación inesperada en la misma
corrida.

---

## 6. Integración con el Domain Registry / BD

`src/solver/domain_managers/horarios_escolares.py` registra el dominio
igual que SCP/KP:

- `DOMAIN_TYPE = "H_E"`, `CONFIG_KEY = "horarios_escolares"`.
- `HorariosEscolaresDomainManager(BaseDomainManager)`: `dim`/`lb`/`ub` desde
  `decoder.dimension()`; `evaluate()`/`fo()` decodifican y devuelven el
  fitness; `mejor_grilla_encontrada()` guarda la mejor solución **factible**
  vista durante la corrida (grilla + grupo_b + diagnóstico).
- `insertar_instancias(bd)`: una fila en `instancias` por cada `.json` en
  `Instances/` (idempotente).
- `execute_experiment(id, data, datosInstancia, parametros)`: carga la
  instancia por nombre y delega en `universal_solver()` (mismo contrato que
  usaban SCP/KP).
- `analysis_meta`: `sub`, `inst_key`, `uses_bin=False` (dominio continuo, sin
  binarización), `title_prefix`, `obtenerArchivos_kwargs`.
- `_register()` se dispara automáticamente vía
  `domain_managers.ensure_registered()`.

Para correr un experimento real: habilitar `"horarios_escolares": true` y
listar instancias en `src/util/json/experiments_config.json`, luego
`Scripts/crearBD.py` + `Scripts/poblarDB.py` + `main.py` — igual que el
resto de los dominios del framework.

---

## 7. Cómo correr y verificar

> Nota: estos comandos los corre el usuario — no forman parte de una
> ejecución automática. Se listan para referencia.

```bash
cd src

# Demo standalone (sin BD) — Colegio Ejemplo, familia HE, o colegio_real
python -m problem.horarios_escolares.demo
python -m problem.horarios_escolares.demo --instancia he04
python -m problem.horarios_escolares.demo --instancia colegio_real --iter 300 --pop 40

# Regenerar la familia sintética he01..he05
python -m problem.horarios_escolares.familia_facil

# Medir qué tan "fácil" es cada instancia de la familia
python -m problem.horarios_escolares.validar_familia 300

# Convertir el Excel real -> colegio_real.json
python -m problem.horarios_escolares.convertir_excel_fases

# Sobre un experimento YA terminado en la BD:
python -m problem.horarios_escolares.generar_horarios --instancia he01        # genera .xlsx
python -m problem.horarios_escolares.generar_horarios --instancia he01 --solo-consola
python -m problem.horarios_escolares.auditar_resultado --instancia he01       # auditoría restricción-por-restricción
```

Suite de tests del dominio (pytest, aislada de la BD real vía `tmp_path` /
`OII_DB_PATH`):

```bash
cd src
python -m pytest ../tests/test_horarios_escolares_domain.py ../tests/test_horarios_escolares_pipeline.py ../tests/test_auditoria.py ../tests/test_convertir_excel_fases.py ../tests/test_familia_he.py ../tests/test_exportar_excel.py ../tests/test_generar_horarios.py ../tests/test_vistas.py ../tests/test_poblar_db.py ../tests/test_rld03_colacion_docente.py ../tests/test_reparaciones_menores.py ../tests/test_jefatura_bloque0.py -q
```
