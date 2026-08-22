# Mapa de restricciones — Horarios Escolares

Vista rápida de las 31 familias de restricciones del modelo (26 duras + 5
blandas, "Restricciones a detalle" en Notion) contra lo que hoy hace el
código en `src/problem/horarios_escolares/`. Complementa — no reemplaza —
la tabla en prosa de `solverImplementacion.md` §4: acá el objetivo es que
alguien nuevo (un profesor, un integrante nuevo del equipo) ubique en 30
segundos qué restricción vive en qué archivo y qué tan fiel es al
documento original, sin leer 500 líneas.

**Leyenda de estado**

| Símbolo | Significado |
|---|---|
| ✅ | Implementada tal cual el documento, o garantizada por construcción (estructuralmente imposible de violar) |
| ⚠️ | Funciona, pero con una decisión de diseño distinta al MILP original (sin variable auxiliar, o extendida más allá del texto) |
| 🔴 | No implementada, o blanda cuando el documento la pide dura — con razón documentada, no un olvido |

---

## 1. Cómo se resuelve — el pipeline

Un vector de prioridades `[0,1]^dim` entra por un extremo; un horario +
fitness sale por el otro. Cada restricción se resuelve en una etapa
concreta — esto es lo que hay que entender primero, antes que la lista de
31 códigos, porque explica *por qué* el código está partido como está.

```mermaid
flowchart TD
    V["vector de prioridades<br/><code>[0,1]^dim</code>"]

    subgraph N1["Nivel 1 · nucleo/construccion.py<br/><code>asignar_docentes</code>"]
        n1["¿quién dicta cada carga regular?<br/>matching greedy tipo GAP"]
    end
    subgraph N15["Nivel 1.5 · nucleo/construccion.py<br/><code>construir_nodos_franja</code>"]
        n15["agrupa Optativa/Electiva/Dif.<br/>por grupo_simultaneidad"]
    end
    subgraph N2["Nivel 2 · nucleo/construccion.py<br/><code>colorear_dsatur</code>"]
        n2["¿en qué bloque?<br/>Dsatur + reparación local (swap)"]
    end
    subgraph N25["Nivel 2.5 · nucleo/completar.py<br/><code>completar_grupo_b</code>"]
        n25["recreo docente, colación<br/>docente y estudiantil"]
    end
    subgraph N3["Nivel 3 · nucleo/objetivo.py + jornada_laboral.py + rpe.py<br/><code>evaluar</code>"]
        n3["jornada laboral, preferencias<br/>blandas, fitness, factible"]
    end

    V --> N1 --> N15 --> N2 --> N25 --> N3
    N3 --> D["Diagnostico<br/>(fitness, factible, detalle)"]

    N1 -.-> r1["RLE.07, RLE.08, RLE.11"]
    N15 -.-> r15["RCP.03, RCP.04, RCP.05"]
    N2 -.-> r2["RLE.01, RLE.02, RLE.06,<br/>RJE.01, RCP.01"]
    N25 -.-> r25["RLD.03, RLD.04, RJE.02"]
    N3 -.-> r3["RLD.01, RLD.02, RLD.05, RLD.06,<br/>RLD.07, RPE.01-05"]

    classDef stage fill:#eef2ff,stroke:#6366f1,color:#1e1b4b
    classDef codes fill:transparent,stroke:none,color:#6366f1,font-style:italic
    class N1,N15,N2,N25,N3 stage
    class r1,r15,r2,r25,r3 codes
```

`nucleo/auditoria.py` no aparece en el flujo: corre *después*, sobre un
`ResultadoDecodificacion` ya calculado — es diagnóstico manual, no parte
del bucle de optimización.

---

## 2. Estado general

```mermaid
pie showData
    title 31 familias de restricciones
    "✅ Fiel / garantizada (21)" : 21
    "⚠️ Adaptada (8)" : 8
    "🔴 Pendiente (2)" : 2
```

---

## 3. RLE — Restricciones Lógicas Esenciales (11, duras)

| Código | Descripción corta | Estado | Dónde vive |
|---|---|:---:|---|
| RLE.01 | No solapamiento docente | ✅ | `nucleo/construccion.py` → `_construir_adyacencias` (garantizado por construcción) |
| RLE.02 | No solapamiento curso | ✅ | `nucleo/construccion.py` → `_construir_adyacencias` |
| RLE.03 | Clase → presencia docente (Y) | ⚠️ | sin variable `Y` separada — la grilla ES la presencia |
| RLE.04 | Clase → ocupación curso (u) | ⚠️ | sin variable `u` separada — `ocupacion_curso` ES la ocupación |
| RLE.05 | Uso permitido por tipo de bloque | ✅ | `nucleo/construccion.py` (`periodos_clase()`) + `nucleo/completar.py` |
| RLE.06 | Disponibilidad del docente | ⚠️ | aplicada a clases; no formalmente a recreo/colación docente (sin dato que validar) |
| RLE.07 | Habilitación por asignatura/nivel | ✅ | `nucleo/construccion.py` (regulares) + `decoder.py` (franjas, agregado ago-2026) |
| RLE.08 | Profesor Jefe dicta Orientación | ⚠️ | mecanismo original fiel + extensión "Jefatura/Bloque 0" que no está en el documento crudo |
| RLE.09 | Definición de presencia (Y) | ⚠️ | igual razón que RLE.03 |
| RLE.10 | Una sola actividad por período | ⚠️ | estructural — una grilla, un valor por celda |
| RLE.11 | Unicidad docente por asignatura | ✅ | `nucleo/construccion.py` → `asignar_docentes` |

## 4. RCP — Currículum y Plan de Estudios (5, duras)

| Código | Descripción corta | Estado | Dónde vive |
|---|---|:---:|---|
| RCP.01 | Carga semanal exacta | ✅ | `nucleo/construccion.py` (Dsatur) + `nucleo/objetivo.py` (penalización fuerte si falta) |
| RCP.02 | Carga total + libre disposición | 🔴 | no implementada — dato candidato encontrado, falta decisión de semántica (ver `sugerencias_y_cambios.md` §2.2) |
| RCP.03 | Optativa (1°/2° medio) | ✅ | `nucleo/construccion.py` → `construir_nodos_franja` |
| RCP.04 | Electiva (3°/4° medio) | ✅ | mismo mecanismo, filtro `modalidad="Electiva"` |
| RCP.05 | Plan Diferenciado | ✅ | mismo mecanismo, grupos G1/G2/G3 separados |

## 5. RJE — Jornada Escolar (3, duras)

| Código | Descripción corta | Estado | Dónde vive |
|---|---|:---:|---|
| RJE.01 | Topes diarios por curso | ✅ | `nucleo/construccion.py` → `_candidatos_validos` |
| RJE.02 | Colación estudiantil | ✅ | `nucleo/completar.py` → `completar_grupo_b` — bug de numeración corregido agosto 2026 (`convertir_excel_fases.py` reservaba Recreo 2 en vez del bloque real, ver `sugerencias_y_cambios.md` §1.4) |
| RJE.03 | Recreos: coherencia y bloqueo | ✅ | redundante con RLE.05 — así lo dice el propio documento |

## 6. RLD — Normativa Laboral Docente (7)

| Código | Descripción corta | Tipo (documento) | Estado | Dónde vive |
|---|---|:---:|:---:|---|
| RLD.01 | Jornada máxima semanal | Dura | ✅ | `nucleo/jornada_laboral.py` |
| RLD.02 | Proporción lectiva ≤ 65% | Dura | ✅ | `nucleo/jornada_laboral.py` — corregida agosto 2026 (techo contractual, no lo agendado) |
| RLD.03 | Colación docente por continuidad | Dura | ✅ | `nucleo/construccion.py` (prevención) + `nucleo/completar.py` (asignación) — bug corregido agosto 2026 |
| RLD.04 | Recreo docente intermedio | Dura | ✅ | `nucleo/completar.py` → `es_intermedio` |
| RLD.05 | Tope diario de permanencia | Dura | ✅ | `nucleo/jornada_laboral.py` |
| RLD.06 | Recreo mínimo semanal | Dura | 🔴 | sigue blanda — depende de topología del horario, no de un dato (ver `sugerencias_y_cambios.md` §2.1) |
| RLD.07 | Semántica primer/último/huecos | Dura | ⚠️ | cálculo directo de `Span`, sin variables auxiliares (válido: no hay solver LP que pueda "hacer trampa") |

## 7. RPE — Políticas del Establecimiento (5, blandas — coincide con el documento)

| Código | Descripción corta | Estado | Dónde vive |
|---|---|:---:|---|
| RPE.01 | Compactación docente (huecos) | ⚠️ | "gratis" al minimizar `Perm_Fis` en `nucleo/objetivo.py` — argumentado, no una equivalencia matemática estricta |
| RPE.02 | Preferencia matinal | ✅ | `nucleo/rpe.py` → `_penalizacion_rpe02` |
| RPE.03 | Distribución semanal mínima | ✅ | `nucleo/rpe.py` → `_penalizacion_rpe03` |
| RPE.04 | Bloques continuos (min y max run) | ✅ | `nucleo/rpe.py` → `_penalizacion_rpe04` |
| RPE.05 | No lectivo ≥ 90 min | ✅ | `nucleo/rpe.py` → `_penalizacion_rpe05` |

---

## 8. Cómo llegar al 100% — plan concreto por restricción

**10 restricciones (de 31) no quedaron ✅ fiel/garantizada: 8 ⚠️ adaptadas
y 2 🔴 pendientes.** De esas 8 ⚠️, **5 ya están efectivamente
satisfechas** y no necesitan ningún cambio de código (RLE.03, RLE.04,
RLE.09, RLE.10, RLD.07) — quedaron ⚠️ solo porque el mecanismo es distinto
al MILP original (sin variable auxiliar `Y`/`u`/`Huec`), no porque falte
algo; ver §"ya están al 100% en efecto" más abajo. Las otras 3 ⚠️
(RLE.06, RLE.08, RPE.01) y las 2 🔴 (RCP.02, RLD.06) sí tienen algo
puntual — un camino concreto para llegar a ✅, o una razón documentada de
por qué no corresponde forzarlo. Mapa de esfuerzo vs. impacto de esas 5
con algo pendiente (las 5 "ya al 100%" no entran acá, no tienen nada que
priorizar):

```mermaid
quadrantChart
    title Esfuerzo vs. impacto de lo pendiente
    x-axis Bajo esfuerzo --> Alto esfuerzo
    y-axis Bajo impacto --> Alto impacto
    quadrant-1 Grande, pero vale la pena
    quadrant-2 Hacer primero
    quadrant-3 Bajo impacto, dejar para después
    quadrant-4 Reconsiderar el enfoque
    "RLE.08 confirmar trazabilidad": [0.08, 0.5]
    "RLE.06 Disp en B/Col-Doc": [0.15, 0.12]
    "RPE.01 formalizar término": [0.2, 0.3]
    "RCP.02 libre disposición": [0.5, 0.78]
    "RLD.06 recreo mínimo dura": [0.78, 0.85]
```

### 🔴 RCP.02 — Carga semanal total + libre disposición (no implementada)

El dato candidato ya está identificado (§2.2 de `sugerencias_y_cambios.md`):
la hoja real trae "Bloques habilitados para clases" (10 físicos, L-J) vs.
"Máximo de bloques de clases" (9) — la diferencia (1 bloque/día) es, con
altísima probabilidad, la hora de libre disposición.

1. Agregar `Curso.bloques_habilitados_dia: Dict[str,int]` en `instancia.py`
   (dato nuevo, no reemplaza `max_bloques_dia`).
2. `convertir_excel_fases.py`: leer esa columna (hoy se descarta) y
   poblarla.
3. **Decisión de equipo, no de código**: ¿la igualdad exigida es
   `demanda_regular + demanda_franjas + libre_disposición ==
   bloques_habilitados`? Si sí, `libre_disposición` se deriva directo
   (`bloques_habilitados − max_bloques_dia`), sin inventar ningún dato
   nuevo.
4. Implementar como condición agregada en
   `decoder.chequeo_factibilidad_necesaria` (no depende de la
   construcción — se puede validar antes de correr nada) y, si se quiere,
   como hallazgo nuevo en `auditoria.py`.
5. Test de regresión: una instancia sintética con libre disposición > 0
   donde el total NO cuadre, y confirmar que el chequeo lo detecta.

### 🔴 RLD.06 — Recreo mínimo semanal (sigue blanda)

A diferencia de RCP.02, esto no es un dato faltante — es que
`construccion._elegir_color`/`_candidatos_validos` no tienen ningún
criterio que prefiera bloques pegados a un recreo para docentes de carga
liviana.

1. Agregar un nivel de preferencia adicional en `_candidatos_validos`
   (mismo patrón ya usado para RJE.02/RLD.03: niveles 0/1/2 según qué tan
   "riesgoso" es cada candidato) — acá el riesgo sería "deja al docente
   sin ningún bloque adyacente a un recreo ese día".
2. Medir el efecto empíricamente **igual que se hizo con RLD.03**: correr
   N semillas antes/después sobre `colegio_real` y las familias, contar
   cuántas violaciones de RLD.06 quedan.
3. Si baja a un nivel razonable (mismo estándar ya usado para "familia
   fácil": ≥85% de factibilidad), promover a dura. Si sigue siendo
   estructuralmente inalcanzable para ciertos docentes (carga tan liviana
   que ningún bloque del día linda con un recreo), documentarlo como
   limitación real de datos — igual que ya se hizo con Camilo
   Aguilera/Andrés Hernández en RLD.03.
4. **Riesgo a vigilar**: este cambio compite con RPE.01/RPE.04
   (compactación, continuidad) — conviene revalidar la suite completa y
   comparar el fitness promedio antes/después, no solo la factibilidad.

### ⚠️ RPE.01 — Formalizar el término explícito (mejora de fidelidad, no de comportamiento)

Hoy "funciona gratis" porque minimizar `Perm_Fis` empuja en la misma
dirección que penalizar huecos — pero el documento pide un término
explícito (`λ^Huec · Σ Huec`) en la función objetivo.

1. Agregar `_penalizacion_rpe01` en `nucleo/rpe.py` — la lógica para
   detectar huecos internos ya existe y es reusable de
   `_penalizacion_rpe05`.
2. Sumarlo en `calcular_penalizacion_rpe()` con un peso chico (mismo orden
   de magnitud que `PESO_RPE04_CONTINUIDAD`).
3. Esto **no debería cambiar el comportamiento observable** (el argumento
   de "gratis" ya apunta para el mismo lado) — el valor real es hacer el
   código textualmente fiel al documento, y dejar una red de seguridad
   por si algún día cambia la función objetivo principal y el argumento
   de equivalencia deja de sostenerse.
4. Test: inyectar un hueco interno artificial y confirmar que el fitness
   sube específicamente por este término (no solo por `Perm_Fis`).

### ⚠️ RLE.06 — Disponibilidad para recreo/colación docente

No hay ningún dato de origen que describa "disponible para recreo" o
"disponible para colación" — la disponibilidad declarada solo cubre
bloques de clase. **No hay nada que implementar honestamente hoy**: forzar
un chequeo sin dato contra el cual fallar sería una validación
permanentemente vacía, no una restricción real.

- Si el colegio algún día declara ese dato, ahí sí: agregarlo a `Docente`
  y consultarlo en `completar.es_intermedio()` / la búsqueda de colación.
- Mientras tanto, dejarlo documentado como está (nota de bajo riesgo, no
  sugerencia activa) es la opción honesta.

### ⚠️ RLE.08 — Confirmar trazabilidad de "Jefatura" (investigación, no código)

El mecanismo de Jefatura (Bloque 0) funciona bien, pero no aparece en el
extracto de restricciones usado para esta revisión — es una extensión del
equipo, justificada por los datos reales, no una traducción directa del
texto.

1. Revisar el documento fuente completo (fuera de "Restricciones a
   detalle") — específicamente la sección de conjuntos/parámetros — para
   ver si "Jefatura"/Bloque 0 está definida ahí.
2. Si aparece: se actualiza este mapa de ⚠️ a ✅ con la referencia exacta
   — no hace falta tocar código, el mecanismo ya está bien implementado.
3. Si no aparece: no hay nada que "arreglar" — es una decisión de
   ingeniería necesaria (el dato real no tiene la asignatura
   "Orientación"), y ya está documentada como tal.

### ✅ (sin acción) RLE.03, RLE.04, RLE.09, RLE.10, RLD.07 — ya están al 100% en efecto

Estas 5 quedaron marcadas ⚠️ en las tablas de arriba solo porque el
código no crea una variable auxiliar (`Y`, `u`, `Huec`) separada de la
grilla — pero el propio documento dice explícitamente que esas
restricciones son "redundancia de implementación si las variables se
crean solo en dominios válidos" (RLE.05, nota técnica al final de la
sección RLE). Como acá las variables se crean exactamente así, la
condición lógica que exige el documento **ya se cumple siempre**, sin
excepción posible. No hay ningún cambio de código que las haga "más
implementadas" — agregar una variable `Y` que sea idéntica a la grilla
no cambiaría ningún comportamiento, solo agregaría código muerto.

---

## 9. Caso de estudio — el bug de RLD.03

Vale la pena mirar este caso puntual porque el error no era "falta código",
era una búsqueda **lógicamente imposible de tener éxito**: buscaba un
período libre *dentro* de un tramo que, por definición, no tenía ninguno.

```mermaid
flowchart LR
    subgraph ANTES["❌ Antes — completar.py"]
        direction TB
        a1["ventana = tramo continuo<br/>100% ocupado"]
        a2["buscar período LIBRE<br/>dentro de esa misma ventana"]
        a3["nunca encuentra nada<br/>(0 casos, siempre)"]
        a1 --> a2 --> a3
    end
    subgraph DESPUES["✅ Después — completar.py"]
        direction TB
        d1["tramo = [primer activo,<br/>último activo] del día"]
        d2["buscar período libre<br/>en TODO ese rango"]
        d3["encuentra el hueco real<br/>(40 casos en colegio_real)"]
        d1 --> d2 --> d3
    end

    classDef bad fill:#fef2f2,stroke:#dc2626,color:#7f1d1d
    classDef good fill:#f0fdf4,stroke:#16a34a,color:#14532d
    class a1,a2,a3 bad
    class d1,d2,d3 good
```

Un período libre real **corta** un tramo continuo en dos — por eso buscarlo
"adentro" del tramo era imposible por construcción, no por mala suerte.
Detalle completo, con números reales de `colegio_real.json`, en
`sugerencias_y_cambios.md` §1.1.

---

## 10. Referencias

- [`solverImplementacion.md`](./solverImplementacion.md) — documentación técnica completa, mecanismo en prosa restricción por restricción (§4).
- [`Documentacion_Proyecto.md`](./Documentacion_Proyecto.md) — modelo matemático completo, estado del arte.
- [`sugerencias_y_cambios.md`](./sugerencias_y_cambios.md) — qué se corrigió, qué se investigó y se dejó tal cual (con la razón), y qué queda pendiente como sugerencia.
- [`mecanica_del_solver.md`](./mecanica_del_solver.md) — cómo el decoder y la metaheurística (SBOA) convierten un vector de prioridades en un horario: espacio de búsqueda y movimiento de la población.
