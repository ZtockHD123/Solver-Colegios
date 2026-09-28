# Registro de adaptaciones al modelo original

Registro único de **toda diferencia entre lo que implementa el solver y el
modelo original** — tanto las adaptaciones deliberadas (el código hace algo
distinto a la formulación, con una razón) como las correcciones de
fidelidad (el código no hacía lo que dice el modelo y se corrigió).

**Modelo de referencia**: `02 - Modelo - V20260622 - 15.1 - Entregado para
diseño y pruebas de solver.pdf` y su extracto en Notion "Restricciones a
detalle" (26 duras + 5 blandas). Detalle técnico y números de cada entrada
en `sugerencias_y_cambios.md` (§ indicado en cada una) y en
`auditoria_exhaustiva_restricciones.md`.

---

## Cómo se usa este registro (obligatorio)

1. **Todo cambio que altere qué restricción se verifica, cómo se
   interpreta, qué dato del modelo se usa o cómo se pondera, se anota
   aquí en el mismo cambio** — no después.
2. Una entrada nueva va al final de §2 con el siguiente ID libre
   (`A-NN`) y se agrega su fila a la tabla de §1.
3. Si una decisión posterior reemplaza a una anterior, **no se borra**: la
   entrada vieja se marca `Reemplazada por A-NN` y la nueva explica el
   cambio.
4. Lo que se probó y se revirtió no es una adaptación: va solo en
   `sugerencias_y_cambios.md`. Tampoco van acá los bugs internos que no
   cambian la semántica del modelo (ej. conteos, `pBest` de PSO).
5. Una propuesta aún no aplicada va en §3 y pasa a §2 cuando se implementa.

**Tipos**:
- **Diseño** — decisión de arquitectura del solver frente a la formulación MILP.
- **Decisión** — tomada por el equipo, el colegio o el profesor guía (se indica quién).
- **Corrección** — el código no cumplía el modelo; ahora sí.
- **Simplificación** — se implementa una versión reducida del modelo.
- **Calibración** — parámetros o pesos ajustados contra datos reales.

---

## 1. Resumen

| ID | Fecha | Elemento del modelo | Tipo | Estado |
|---|---|---|---|---|
| A-01 | ago-2026 | Método de solución (MILP → decodificador + MH) | Diseño | Vigente |
| A-02 | ago-2026 | $\Pi/x/U$ de Opt/Elect/Dif | Diseño | Vigente |
| A-03 | ago-2026 | $n_{d,s,p}$ y RLD.02 | Simplificación | Vigente |
| A-04 | 21-ago-2026 | RLE.08 (Jefatura / Bloque 0) y $T^L$ | Decisión (equipo; confirmada por el profesor guía el 25-ago) | Vigente |
| A-05 | ago-2026 | RLE.07 en no regulares | Corrección | Vigente |
| A-06 | ago-2026 | $P^{Col\text{-}Est}$ (RJE.02) | Corrección | Vigente |
| A-07 | 22-ago-2026 | RLD.03 (racha continua $I_{p,q}$) | Corrección | Vigente |
| A-08 | 25-ago-2026 | $P^{Col\text{-}Doc}$ / $P^{Col\text{-}Est}$ = Bloque 7/8 estricto | Decisión (colegio/usuario) | Vigente |
| A-09 | 22-ago-2026 | RLD.06 (recreo mínimo) | Decisión (equipo) | Vigente |
| A-10 | 22/23-ago-2026 | "Minor" (Electiva en 1°/2° medio) | Decisión (profesor guía) | Vigente |
| A-11 | 25-ago-2026 | RCP.02 (carga total + libre disposición) | Decisión (verificación con datos) | Vigente |
| A-12 | ago-2026 | RLE.06 sobre $B$ y $Col^{Doc}$ | Simplificación | Vigente |
| A-13 | 2-sep-2026 | RPE.03 / RPE.04 | Calibración | Vigente |
| A-14 | ago-2026 | $MinRun/MaxRun$, alta carga, mañana (globales) | Simplificación | Vigente |
| A-15 | ago-2026 | Pesos de la FO | Calibración | Vigente |
| A-16 | ago-2026 | RPE.01 (huecos) sin término explícito | Simplificación | Vigente |
| A-17 | 24-sep-2026 | Regla de bloques dobles (RPE.03/RPE.04 pasan a construcción) | Decisión (profesor guía + usuario) | Vigente |
| A-18 | 24-sep-2026 | RJE.02 dura en construcción | Corrección | Vigente |
| A-19 | 24-sep-2026 | RLD.03: colación obligatoria solo si sigue trabajando después de B7/B8 | Decisión (usuario, según regla del profesor guía) | Vigente |

---

## 2. Entradas

### A-01 — Método de solución: decodificador constructivo + metaheurística

- **Modelo**: formulación MILP con variables $x, z, U, Y, v, B, Col, n, \dots$
- **Implementación**: la metaheurística busca sobre un vector continuo en
  $[0,1]^{dim}$, con $dim$ = 1 por docente + 1 por carga regular + 1 por
  grupo de simultaneidad (125 en `colegio_real`). El decodificador lo
  convierte en un horario: Nivel 1 asigna docentes (matching tipo GAP),
  Nivel 2 ubica bloques (Dsatur), Nivel 2.5 completa el Grupo B y al
  final se evalúa la FO.
- **Consecuencia**: RLE.01/02/05/06/07/10/11, RJE.01, RJE.03 y (desde
  A-18) RJE.02 se cumplen **por construcción**. RCP.01, RJE.02, RLD.01–05 se pueden violar y se
  **penalizan** en la FO. El Grupo B toma la primera opción válida cuando
  el modelo deja varias (ej. qué bloque exacto de colación).
- **Por qué**: el tamaño de la instancia real y la tesis (comparar MH).
- **Detalle**: `Documentacion_Proyecto.md` Parte III §6; `mecanica_del_solver.md`.
- **Código**: `nucleo/decoder.py`, `nucleo/construccion.py`, `nucleo/completar.py`, `nucleo/objetivo.py`.

### A-02 — Optativa / Electiva / Plan Diferenciado unificados

- **Modelo**: tres familias paralelas ($\Pi^{Opt}/\Pi^{Elect}/\Pi^{Dif}$,
  $x^{\cdot}$, $U^{\cdot}$, $\chi, \zeta, \xi$).
- **Implementación**: una sola estructura, `OfertaNoRegular` +
  `grupo_simultaneidad`. Cada grupo es **un** nodo "franja" que bloquea a
  todos sus cursos y docentes a la vez. El nivel permitido por modalidad
  (Opt → 1°/2°, Elect y Dif → 3°/4°) se valida al convertir los datos.
- **Por qué**: la mecánica de fondo es idéntica (simultaneidad + bloqueo);
  la triplicación del MILP responde al nivel, no a reglas distintas.
- **Detalle**: `auditoria_exhaustiva_restricciones.md` §2.
- **Código**: `instancia.py`, `convertir_excel_fases.py`, `construccion.construir_nodos_franja`.

### A-03 — $n_{d,s,p}$ no es variable; RLD.02 contra el techo contractual

- **Modelo**: $n_{d,s,p}$ (no lectivo por bloque) es variable libre;
  RLD.02: $T_d^L \le \psi \cdot J_d^{FxDoc}$ con $\psi = 0{,}65$.
- **Implementación**: $n$ queda en 0 por bloque. Existe solo un agregado
  semanal (`horas_no_lectivas_semanales_min`, dato "Total horas
  equivalentes"). RLD.02 compara $T^L$ contra
  $\psi \cdot \min(J^{Contr}, J^{MaxLegal})$ en lugar de lo agendado,
  porque un solver exacto rellenaría $n$ sin costo hasta el techo.
  RLD.01 sigue usando lo realmente agendado.
- **Efecto**: las violaciones de RLD.02 bajaron de 30/30 a 2/30 docentes;
  los 2 restantes eran sobrecarga real.
- **Detalle**: `sugerencias_y_cambios.md` §1.3; auditoría §9.1 (la brecha estructural más profunda).
- **Código**: `nucleo/jornada_laboral.py`, `instancia.Docente`.

### A-04 — RLE.08 vía "Jefatura" (Bloque 0), fuera de $T^L$

- **Modelo**: RLE.08 solo habla de la asignatura "Orientación".
- **Implementación**: se conserva "Orientación" y **además** se agrega
  "Jefatura": un período tipo `jefatura` (Bloque 0), asignado de forma
  determinística al profesor jefe los 5 días. No usa dimensión del vector
  y **no cuenta como lectivo** para RLD.02.
- **Por qué**: los datos reales no traen "Orientación", solo "Jefatura".
  El profesor guía confirmó en la reunión del 25-ago tratarla como
  "bloque 0", dentro de la jornada no lectiva.
- **Detalle**: `sugerencias_y_cambios.md` §2.3; `solverImplementacion.md` §2.6.
- **Código**: `construccion._asignaciones_jefatura`, `instancia.periodos_jefatura`.

### A-05 — RLE.07 validado también para ofertas no regulares (corrección)

- **Modelo**: $x^{Opt/Elect/Dif} \le Q_{d,a,c}$.
- **Antes**: el docente de una oferta no regular venía fijo desde el Excel
  y nadie validaba que estuviera habilitado.
- **Ahora**: `OfertaNoRegular.habilitados` se llena desde la hoja
  "Habilitaciones" y el chequeo previo lo valida.
- **Detalle**: `sugerencias_y_cambios.md` §1.2.
- **Código**: `convertir_excel_fases.py`, `decoder.chequeo_factibilidad_necesaria`.

### A-06 — Colación estudiantil en el bloque correcto (corrección)

- **Modelo**: $P^{Col\text{-}Est}$ = bloques de almuerzo declarados por el colegio.
- **Antes**: "7,8" se usaba como `orden` interno y apuntaba a Recreo 2 y
  Bloque 5, así que RJE.02 nunca fallaba porque se ubicaba sobre un recreo.
- **Ahora**: se traduce por el nombre "Bloque N", y
  `periodos_colacion_est = (10, 11)`, que corresponden a Bloque 7 y 8
  (13:00–14:30).
- **Detalle**: `sugerencias_y_cambios.md` §1.4.
- **Código**: `convertir_excel_fases.py`.

### A-07 — RLD.03 sobre rachas genuinamente continuas (corrección)

- **Modelo**: $I_{p,q}$ mide ventanas continuas de actividad; "no opera
  sobre el total diario acumulado".
- **Antes**: (1) se buscaba el hueco de colación dentro de una racha ya
  llena, lo que es imposible (0 colaciones asignadas siempre); (2) luego
  se tomó el span completo del día como si fuera una sola racha.
- **Ahora**: las rachas se cortan en cualquier período inactivo; la
  colación se exige si alguna llega a $\Theta = 300$ min, y el candidato
  se busca en el tramo activo del día.
- **Detalle**: `sugerencias_y_cambios.md` §1.1 y §1.9.
- **Código**: `completar._colacion_requerida_y_candidato`.

### A-08 — Colación (docente y estudiantil) solo en Bloque 7/8

- **Modelo**: $P^{Col\text{-}Doc}$ como conjunto de períodos habilitados.
- **Implementación**: $P^{Col\text{-}Doc} = P^{Col\text{-}Est} =$
  {Bloque 7, Bloque 8}, **sin excepción**. El Viernes no exige colación
  estudiantil.
- **Historia**: en §1.7 (22-ago) quedó como bloque preferido con
  alternativa; en §1.12 (25-ago) pasó a estricta por instrucción explícita.
  Se verificó en la parrilla real: 32 de 32 casos caen en 7 u 8.
- **Detalle**: `sugerencias_y_cambios.md` §1.7, §1.12.
- **Código**: `convertir_excel_fases.py`, `completar.py`.

### A-09 — RLD.06: horario fijo del colegio en lugar de la fórmula legal

- **Modelo**: $T_d^R \ge (r/t)\cdot T_d^L$.
- **Implementación**: se cumple si el docente recibe los recreos que el
  horario del colegio ya define, y eso lo garantiza RLD.04 por
  construcción. La fórmula legal se calcula solo como dato informativo y
  no afecta el fitness ni la factibilidad.
- **Por qué**: la fórmula depende de cómo queda armado el horario, no de
  un dato. Hecha dura, dejaba la instancia infactible siempre.
- **Detalle**: `sugerencias_y_cambios.md` §1.6, §2.1. Es la **única**
  restricción donde el código no reproduce la ecuación del documento
  (auditoría §9.6).
- **Código**: `jornada_laboral.detalle_recreo_legal`.

### A-10 — "Minor" como asignación exógena y fija

- **Modelo**: RCP.04 (Electivas) aplica a 3°/4° medio; el Excel trae 6
  ofertas "Minor" como Electiva en 1°/2° medio.
- **Historia**: el 22-ago se excluyeron por estar fuera de alcance (§1.5).
  El 23-ago el profesor guía lo corrigió: excluirlas rompe las horas
  mínimas, así que deben ir como asignación **exógena y fija** desde la
  solución inicial.
- **Implementación**: `AsignacionFija` (12 filas: 6 ofertas × 2 bloques)
  con día, bloque y docente fijos, sembrada antes de Dsatur. Coincide
  exacto con la hoja `Minor` del Excel v21.
- **Detalle**: `sugerencias_y_cambios.md` §1.5, §1.10, §1.11.
- **Código**: `instancia.AsignacionFija`, `construccion.colorear_dsatur`.

### A-11 — RCP.02 cerrada por verificación de datos, sin mecanismo en código

- **Modelo**: carga semanal total $L_{c,r}^{Tot}$ + horas de libre disposición.
- **Implementación**: no existe $L^{Tot}$ en el código. Se reconstruyó a
  mano que las 6 h de libre disposición de 1°/2° medio son exactamente
  2 h Minor + 2 h Filosofía + 2 h de Educación Física extra, lo que
  coincide con el Delta = 0 que el colegio muestra en su hoja
  `Anál CargaCol vs BasesCurr`. La demanda cuadra con el tope (42 = 42
  en los 8 cursos).
- **Nota**: `auditoria_exhaustiva_restricciones.md` todavía la marca 🔴,
  lo que quedó desactualizado después de §1.11.
- **Detalle**: `sugerencias_y_cambios.md` §1.11, §2.2.

### A-12 — RLE.06 no se aplica a recreo ni a colación docente

- **Modelo**: $B_{d,s,p} \le Disp$ y $Col^{Doc}_{d,s,p} \le Disp$.
- **Implementación**: la disponibilidad solo se exige para bloques de
  clase, porque el dato real no define disponibilidad para recreo o
  colación. La reunión del 25-ago recomendó no tratar la colación como
  restricción fuerte en la planilla.
- **Detalle**: `sugerencias_y_cambios.md` §2.4.

### A-13 — RPE.03 / RPE.04 recalibradas contra la parrilla real

- **Modelo**: RPE.04 con $[MinRun, MaxRun]$; RPE.03 con días mínimos por carga.
- **Cambio**: `min_run_preferido` pasó de 1 a 2 (con 1 la penalización
  por fragmentación nunca se activaba); `dias_min_por_bloques` pasó de
  `{2:2,3:2,4:3,5:3}` a `{2:1,3:2,4:2,5:3}`; RPE.04 ahora también mide
  las franjas.
- **Por qué**: la FO castigaba 63 de las 88 asignaturas del horario real
  del colegio (1575 puntos). La observación del profesor guía se refería
  a continuidad (bloques dobles).
- **Pendiente**: el peso de RPE.04 sigue en 10 a propósito, hasta ver una
  corrida real de la MH.
- **Detalle**: `sugerencias_y_cambios.md` §1.22.
- **Código**: `instancia.py`, `nucleo/rpe.py`, `Instances/colegio_real.json`.

### A-14 — Parámetros de preferencia globales, no por asignatura

- **Modelo**: $MinRun/MaxRun$, asignaturas de alta carga y períodos de
  mañana pueden variar por asignatura, nivel u oferta.
- **Implementación**: son constantes globales de la instancia.
  `periodos_manana` está vacío en `colegio_real.json`, así que **RPE.02
  no tiene efecto hoy**.
- **Detalle**: auditoría §9.2; `sugerencias_y_cambios.md` §1.22.

### A-15 — Pesos de la FO fijados por criterio

- **Modelo**: sugiere calibrar con reglas de referencia (ej.
  $\lambda^{Huec} \approx m^*/\delta_p$, §5.2.3).
- **Implementación**: FO = Perm^Fis + penalizaciones duras + penalizaciones blandas, con estos pesos:

  | Término | Peso |
  |---|---|
  | Bloque sin ubicar (RCP.01/03–05) | 10.000 c/u |
  | Colación incumplida (RLD.03, RJE.02) | 2.000 c/u |
  | Violación de jornada, dura (RLD.01/02/05) | 3.000 c/u |
  | Violación de jornada, blanda | 150 c/u (hoy ninguna está marcada blanda: `RESTRICCIONES_BLANDAS` está vacío) |
  | RPE.02 / 03 / 04 / 05 | 15 / 25 / 10 / 5 |
  | Doble partido, asignatura no comodín (A-17) | 1.000 c/u (no afecta la factibilidad) |

- **Detalle**: auditoría §9.3.
- **Código**: `nucleo/objetivo.py`, `nucleo/rpe.py`.

### A-16 — RPE.01 (huecos internos) sin término explícito

- **Modelo**: $Huec_{d,s,p}$ penalizado con $\lambda^{Huec}$.
- **Implementación**: no hay término propio. Con el contenido activo
  fijo, minimizar el Span (Perm^Fis) equivale a minimizar huecos. En la
  práctica, la compactación entre asignaturas distintas de un mismo
  docente no siempre se logra (ver §3, P-03).
- **Detalle**: auditoría RPE.01; `sugerencias_y_cambios.md` §2.7.

### A-17 — Regla de bloques dobles

- **Modelo**: RPE.04 (continuidad $[MinRun, MaxRun]$) y RPE.03
  (distribución en días) son preferencias blandas que solo se evalúan.
- **Implementación**: pasan a ser una regla **de construcción** para
  `colegio_real`. Parámetros nuevos en la instancia:
  `asignaturas_en_pares`, `asignaturas_comodin_pares` y `franjas_en_pares`.
  1. Una asignatura de la lista con $n$ bloques se construye como
     ⌊n/2⌋ dobles + 1 suelto si $n$ es impar, **cada unidad en un día
     distinto**. Ej.: Matemáticas 7 = 2+2+2+1 en 4 días.
  2. Un doble ocupa dos períodos de clase **seguidos, sin recreo entre
     medio** (`Instancia.pares_consecutivos`: B1-B2, B3-B4, B5-B6, B6-B7,
     B7-B8, B8-B9, B9-B10). Un doble en B7-B8 queda prohibido los días con
     colación por A-18.
  3. **Ninguna** asignatura tiene 2 bloques no seguidos, ni 3, el mismo
     día. Las que no están en la lista (hoy solo Consejo, de 1 bloque) van
     como sueltos en días distintos.
  4. En pares: todas las asignaturas regulares menos Consejo, más
     Optativa y Plan diferenciado (Minor ya venía fijo en pares).
     **Comodines**: Religión, Filosofía y Tecnología, que pueden partirse en
     dos sueltos cuando hace falta.
  5. Si un doble no cabe en ningún lado, se parte en dos sueltos en días
     distintos: permitido para los comodines y penalizado con 1.000 para el
     resto. No afecta la factibilidad.
  6. Al asignar docentes (Nivel 1) se descarta a quien tiene menos días
     con disponibilidad que unidades la carga (ej. Matemáticas 7 = 4 días),
     salvo que nadie los tenga. Agregado tras el experimento #2 (§1.26).
- **Por qué**: regla del colegio, acordada con el profesor guía, pensando
  en el bienestar de los estudiantes (grilla usable, no solo buen
  fitness). Los comodines son obligatorios por aritmética: de Lunes a
  Jueves cada curso tiene 9 bloques (impar), así que necesita ≥1 suelto
  por día (≥4 por semana), y con todo en pares tendría solo 2 (Consejo +
  Matemáticas 7, o Consejo + Inglés 3).
- **Diferencia con el horario real**: el colegio rompe la regla en 7
  casos (5 asignaturas partidas por la colación y 2 con 3 bloques el mismo
  día), así que el modelo es **más estricto que el horario real**.
- **Efecto medido** (20 semillas, vectores aleatorios): dobles 6,1% → 89,1%
  (el colegio tiene 83%); casos que rompen la regla 976 → 0; Perm^Fis
  33.328 → 28.344; bloques sin ubicar 1 → 76 (3,8 por semilla); el
  decodificador tarda 124 → 197 ms.
- **Detalle**: `sugerencias_y_cambios.md` §1.24.
- **Código**: `instancia.py`, `io/io_instancias.py`,
  `nucleo/construccion.py` (`plan_unidades`, `_candidatos_unidad`,
  `_sueltos_forzados`, `_ubicar_por_unidades`, `_clave_orden`,
  `_reparar_swap`), `nucleo/objetivo.py`, `Instances/colegio_real.json`.
  Tests: `tests/test_bloques_dobles.py`.

### A-18 — RJE.02 (colación estudiantil) dura en la construcción

- **Modelo**: RJE.02 es dura: cada curso tiene colación en $P^{Col\text{-}Est}$
  (Bloque 7 u 8) los días que la requiere.
- **Antes**: Dsatur solo *prefería* no ocupar Bloque 7/8. Fallaba en
  20/20 semillas (5,1 casos curso-día en promedio). Reforzar la preferencia
  ya se había probado y revertido dos veces (§1.13, §1.21).
- **Ahora**: nunca se ocupan **todos** los períodos de colación de un
  curso en un día que la requiere (`_sella_colacion_est`), también en las
  reparaciones por intercambio.
- **Por qué funciona**: con demanda = tope (42/42), de Lunes a Jueves cada
  curso tiene exactamente 1 bloque de clase libre por día; la regla obliga
  a que ese bloque sea el 7 o el 8.
- **Efecto medido** (20 semillas, antes de activar A-17): RJE.02 20/20 →
  **0/20**; factibles con vectores aleatorios 0/20 → 7/20; bloques sin
  ubicar 1 → 3.
- **Detalle**: `sugerencias_y_cambios.md` §1.24.
- **Código**: `nucleo/construccion.py` (`_sella_colacion_est`,
  `_clasificar_bloques`).

### A-19 — RLD.03: colación docente obligatoria solo si sigue trabajando después de Bloque 7/8

- **Modelo**: si el docente tiene una ventana continua de actividad
  $\ge \Theta$ (300 min), requiere colación en $P^{Col\text{-}Doc}$
  (Bloque 7/8).
- **Antes**: se exigía colación en Bloque 7/8 **dentro** de la jornada del
  docente siempre que hubiera una racha ≥ 300 min. Un docente que hace B1–B6
  seguidos (6×45 + recreos 20 + 15 = 305 min) y se va a las 13:00 quedaba
  marcado "sin colación posible", porque su jornada ya había terminado.
- **Ahora**:
  - La colación **le corresponde** a todo docente con racha ≥ Θ.
  - Es **obligatoria** (RLD.03 dura) solo si el docente sigue trabajando
    **después** de la ventana (después de Bloque 8,
    `max(periodos_colacion_doc)`).
  - Si su jornada termina antes o durante la ventana, la colación es
    **opcional**: se marca igual en el primer bloque libre de la ventana
    (ej. Bloque 7 para quien sale a las 13:00), como
    `GrupoB.colacion_docente_opcional`. Se muestra como "Colación (opcional)"
    en vistas y Excel, pero no penaliza ni suma a Perm^Fis, a la jornada ni a
    RPE.05, porque el docente ya no está en el colegio.
  - La prevención en la construcción deja de castigar los tramos que
    terminan antes de la ventana.
- **Por qué**: decisión del usuario, alineada con la regla que dio el
  profesor guía en la reunión del 25-ago ("si tienen clases antes y
  después de un bloque específico, se les asigna colación"). En ese momento
  se anotó como equivalente al código (§1.11), pero no lo era. El
  problema lo destapó A-17: los dobles dejan la mañana compacta y hacen
  que B1–B6 llegue justo a 305 min. El horario real del colegio caía en lo
  mismo: 4 de sus 9 casos sin colación eran viernes, día que termina en B6.
- **Efecto medido** (20 semillas, con A-17 + A-18): semillas con RLD.03
  incumplida 20 → **5**; casos 98 → **5**; 93 colaciones marcadas como
  opcionales; construcción y Perm^Fis sin cambios.
- **Detalle**: `sugerencias_y_cambios.md` §1.25.
- **Código**: `nucleo/completar.py` (`_estado_colacion_docente`),
  `nucleo/construccion.py` (`_sellaria_racha_sin_colacion`),
  `io/vistas.py`, `io/exportar_excel.py`, `nucleo/auditoria.py`. Tests:
  `tests/test_rld03_colacion_docente.py` (`TestColacionOpcionalSiTerminaAntes`, 7
  nuevos; 3 tests existentes pasaron a una ventana a mitad del día, porque
  con la ventana "todo el día" que usaban nadie puede seguir trabajando
  después de ella).

---

## 3. Propuestas pendientes que tocarían el modelo

| ID | Elemento | Propuesta | Estado |
|---|---|---|---|
| P-01 | RJE.02 | Filtro duro de colación estudiantil. | **Implementada → A-18** |
| P-02 | Jornada contractual | Hasta 4 h de extensión de la jornada contractual a criterio del colegio (§1.8). Falta el dato de a quién se aplica y cuánto. | Esperando dato |
| P-03 | RPE.01 | Compactación del docente entre asignaturas distintas: forzar el candidato más compacto en `_elegir_color` (§2.7). | Pospuesto por el usuario |
| P-04 | RCP.03 | ¿Fijar también Optativa como Minor? (pregunta 13 para el profesor guía). | Pregunta abierta |
| P-05 | RPE.03 / RPE.04 | Regla de bloques dobles. | **Implementada → A-17** |
| P-06 | RPE.02 | Bloques sueltos preferentemente en la tarde. Postergado por el usuario. Con A-17 ya ocurre en parte: el suelto obligatorio de cada día tiende a caer después del mediodía (B5–B10), porque en la mañana solo caben dobles sin desperdiciar sueltos. | Postergado |
| P-07 | RLD.03 | Colación docente cuando el docente sale antes de Bloque 7/8. | **Implementada → A-19** |
