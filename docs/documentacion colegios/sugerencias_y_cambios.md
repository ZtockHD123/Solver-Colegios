# Cambios y sugerencias — fidelidad al documento de restricciones

Origen: revisión restricción-por-restricción del solver contra el documento
crudo de Notion **"Restricciones a detalle"** (26 duras + 5 blandas = 31
familias, formulación algebraica completa, extraído del trabajo de Henry
Segovia Embry). Este archivo registra qué se corrigió, qué se investigó y
se decidió NO tocar (con la razón), y qué queda como sugerencia para el
equipo — tal como se acordó: la meta es cumplir el documento tal cual está,
y cuando eso no es posible sin una decisión de diseño, se deja anotado acá
en vez de forzarlo.

Fecha: agosto 2026. Ver también `solverImplementacion.md` §1 (notas de
revisión) para el historial de hallazgos previos a este documento.

**Registro resumido de adaptaciones**: toda diferencia entre el código y el
modelo original queda listada, una entrada por decisión, en
`adaptaciones_al_modelo.md`. Este archivo guarda el detalle y los números.

---

## 1. Cambios implementados

### 1.1 RLD.03 (colación docente) — bug real corregido

**Qué estaba mal**: `completar.py` buscaba el período libre de colación
*dentro* de la "ventana continua ya construida" — pero una ventana
continua, por definición, no tiene períodos libres (un período libre la
corta en dos). La búsqueda era lógicamente imposible de satisfacer.
Confirmado empíricamente antes del fix: **0 colaciones docentes asignadas,
nunca**, en ninguna corrida, incluyendo `colegio_real.json` con datos
reales — el mecanismo de "éxito" era código muerto.

**Corrección**: `completar._colacion_requerida_y_candidato` ahora mide el
tramo completo `[primer período activo, último período activo]` del día
(el mismo rango que define `Span_{d,s}` en `objetivo.py`) y busca ahí un
período libre — que es donde sí puede vivir un hueco real sin dejar de
estar contenido en la jornada activa del docente.

**Resultado verificado** (mismo experimento real, mismo vector, antes/después):

| | Antes | Después |
|---|---|---|
| Colaciones docente asignadas exitosamente | 0 | **40** |
| Docentes sin colación posible | 3 | 3 (mismos 3 — confirmado que son estructuralmente imposibles) |

Los 3 casos que siguen fallando (Andrés Hernández Lunes/Martes, Camilo
Aguilera Miércoles) **no son un bug**: su disponibilidad declarada para
esos días ya es, en sí misma, una racha empaquetada ≥300 min sin ningún
bloque libre — no hay ninguna reorganización del horario que lo evite sin
tocar los datos de disponibilidad de esos 2 docentes puntuales.

**Archivos**: `src/problem/horarios_escolares/completar.py`. Tests nuevos
en `tests/test_rld03_colacion_docente.py` (clase
`TestBusquedaDeCandidatoEncuentraElHueco`, 4 tests) que prueban
directamente que la búsqueda encuentra el hueco cuando existe, y que sigue
reportando correctamente cuando no existe.

---

### 1.2 RLE.07 (habilitación docente) — ahora se valida también para Optativa/Electiva/Plan Diferenciado

**Qué estaba mal**: `asignar_docentes` sí valida habilitación (`Q_{d,a,c}`)
para asignaturas regulares, pero para las 3 modalidades no regulares el
docente viene fijo desde el Excel y **nada validaba** que estuviera
habilitado — ni en la conversión ni en el chequeo pre-vuelo. El documento
crudo exige explícitamente `x^{Opt/Elect/Dif} ≤ Q_{d,a,c}`.

**Investigación en el dato original** (como se pidió): se confirmó que la
hoja "Habilitaciones (docente × asignatura × nivel)" del Excel real **sí
cubre las 3 modalidades no regulares** — de las 34 asignaturas distintas
en esa hoja, 21 son Optativa/Electiva/Plan Diferenciado. El dato existía,
simplemente no se estaba usando para esto.

**Corrección**:
- `instancia.OfertaNoRegular` tiene un campo nuevo `habilitados: Tuple[str,...] = ()`
  (vacío por defecto — no rompe instancias existentes ni armadas a mano).
- `convertir_excel_fases.py` lo pobla cruzando `(asignatura, nivel)` contra
  `Habilitaciones` para cada nivel que participa del agrupamiento, y avisa
  si el docente asignado no está en esa lista, o si no hay fila de
  Habilitaciones para validar.
- `decoder.chequeo_factibilidad_necesaria` valida esto como condición
  necesaria (si `habilitados` no está vacío y el docente asignado no está
  en la lista, lo reporta como problema).

**Resultado sobre `colegio_real.json`**: 0 inconsistencias reales (ningún
docente asignado contradice su Habilitación declarada) — pero sí se
detectaron 3 ofertas sin fila de Habilitaciones para validar (avisadas, no
bloqueantes): "Minor - G3 - América siglo XIX", "Minor - G2 - Cultura,
poder y sociedad", "Plan diferenciado G3 - Física". Vale la pena que el
colegio complete esas 3 filas si quiere la validación completa.

**Archivos**: `instancia.py`, `io_instancias.py`, `decoder.py`,
`convertir_excel_fases.py`.

---

### 1.3 RLD.02 (proporción lectiva ≤ 65%) — ahora es dura, en dos pasos

El documento crudo la lista explícitamente **"Tipo: Dura"**. El código la
tenía marcada blanda a propósito, porque el modelo dejaba `n_{d,s,p}` (no
lectivo programado) en 0 siempre — sin eso, cualquier docente de carga
liviana que no cruzara un recreo violaba RLD.02 **siempre**, sin que
ningún vector de prioridades lo pudiera evitar.

**Paso 1 (insuficiente por sí solo)**: se encontró que el Excel real trae,
sin usar, la columna **"Total horas equivalentes"** ("Jornada contractual
docente" → "Horas equiv. Prof. Jefe" + "Horas equiv. Jefe Depto.") — son
minutos no lectivos que el colegio YA reconoce contractualmente por rol
administrativo. Se agregó `Docente.horas_no_lectivas_semanales_min`,
poblado desde ese dato. **Probado contra `colegio_real.json` completo:
insuficiente** — 29 de 30 docentes seguían violando RLD.02, porque la
mayoría de las cargas lectivas reales (450-1080 min/semana) son demasiado
grandes para que 30-75 min de crédito administrativo alcancen a
compensarlas.

**Paso 2 (la corrección real)**: el modelo original deja `n_{d,s,p}` como
variable **libre** del solver, acotada solo por `J_FxDoc ≤ J_Contr`
(RLD.01) y por disponibilidad (RLE.06) — un solver exacto la rellena sin
costo hasta el techo contractual para satisfacer RLD.02, porque nada en la
función objetivo penaliza usar "n". Es decir: el `J_FxDoc` correcto para
**este chequeo específico** no es la suma de lo efectivamente agendado —
es el techo contractual completo, porque eso es lo que un solver exacto
lograría. Se cambió el chequeo de RLD.02 para comparar `T_L` contra
`ψ × min(jornada_contractual_min, jornada_max_legal_min)` en vez de contra
`T_L+T_recreo+T_colación+n`. **RLD.01 no cambió** — sigue usando el
agregado real, porque su propósito (detectar sobre-agendamiento) sí
depende de lo efectivamente asignado.

**Resultado verificado** (mismo experimento real, mismo vector):

| | Antes de cualquier cambio | Con Paso 1 solo | Con Paso 2 |
|---|---|---|---|
| Docentes violando RLD.02 | 30/30 (n=0 siempre) | 29/30 | **2/30** |

Los 2 que siguen violándola (Andrés Hernández, Camilo Aguilera — **los
mismos 2 de RLD.03**) tienen una carga lectiva asignada que excede el 65%
de su jornada contractual **completa**, no solo de lo agendado — ej.
Andrés Hernández: 900 min lectivos sobre un contrato de 1020 min (88%).
Esto ya no es un artefacto del modelo: es una sobrecarga real que ni un
solver exacto podría resolver sin bajarle horas lectivas a esos 2 docentes
específicos.

**Archivos**: `instancia.py` (`Docente.horas_no_lectivas_semanales_min`),
`io_instancias.py`, `convertir_excel_fases.py`, `jornada_laboral.py`.
`instancia_ejemplo()` (toy) también se actualizó con datos consistentes
(los 2 profesores jefe declaran horas administrativas, igual que en los
datos reales) para que la instancia de referencia siga pasando limpia.

---

### 1.4 RJE.02 (colación estudiantil) — bug real de numeración corregido

**Qué estaba mal**: el conversor tomaba el valor crudo de "Bloques
permitidos para colación" (ej. "7,8", mal leído por Excel como el decimal
7.8) y usaba esos números **directo como `orden` interno**. Pero "7" y "8"
ahí se refieren a "Bloque 7" y "Bloque 8" — la numeración PROPIA del
colegio, que solo cuenta períodos de clase — no al `orden` interno, que
también numera Jefatura y los 2 recreos y por eso queda corrido. El
resultado real: `periodos_colacion_est = (7, 8)` apuntaba a **Recreo 2**
(orden=7, 11:15-11:30) y **Bloque 5** (orden=8, 11:30-12:15) — ninguno de
los dos es el horario de almuerzo real ("Bloque 7"/"Bloque 8" = 13:00-14:30,
confirmado en la propia Observación del Excel: *"Posible colación de lunes
a jueves"*).

**Consecuencia**: como un recreo nunca tiene clase asignada, ese bloque
salía "libre" siempre — RJE.02 nunca fallaba, pero no porque estuviera
bien resuelto: estaba pegando la colación estudiantil sobre un recreo de
15 minutos a las 11:15, en vez del almuerzo real a las 13:00. Confirmado
visualmente en las grillas exportadas antes del fix (fila "Recreo 2"
marcada "Colación" Lunes-Jueves).

**Corrección**: `convertir_excel_fases.py` ahora arma un mapa
`orden_por_nombre_bloque` (nombre "Bloque N" → orden real) a partir de la
lista de períodos ya construida, y traduce por ese nombre en vez de usar
el número crudo. Verificado: `periodos_colacion_est` pasó de `(7, 8)` a
**`(10, 11)`** ("Bloque 7"/"Bloque 8" reales), y la grilla exportada ahora
muestra "Colación" en el bloque correcto (13:00-14:30) y "Recreo" en
Recreo 2, los 5 días.

**Efecto colateral esperado (no una regresión)**: con el bloque correcto,
que SÍ compite por espacio con clases reales, aparecieron fallas genuinas
de RJE.02 que antes el bug ocultaba (el recreo "gratis" nunca competía por
nada). Es la misma dinámica que ya vimos con el fix de RLD.03: arreglar la
búsqueda revela dificultad real que estaba tapada, no la crea.

**Archivos**: `src/problem/horarios_escolares/convertir_excel_fases.py`,
`Instances/colegio_real.json` (regenerado).

---

### 1.5 RCP.04 (Electivas) — se excluyen las ofertas fuera del alcance que fija el documento (1°/2° medio)

**Qué estaba mal**: el conversor cargaba **toda** fila de "Carga curricular
— Optativa / Electiva / Plan diferenciado" sin verificar que la modalidad
correspondiera al nivel que el propio documento le fija. El documento crudo
es explícito: RCP.03 (Optativas) es "1°/2° medio", RCP.04 (Electivas) es
"3°/4° medio", RCP.05 (Plan Diferenciado) es "3°/4° medio". El Excel real,
sin embargo, trae 6 ofertas modalidad **"Electiva"** ("Minor - G1/G2/G3 -
...") aplicadas a los agrupamientos **1MA-1MB y 2MA-2MB** — es decir, a
1°/2° medio, un nivel que ninguna restricción documentada contempla para
esa modalidad. No existe ninguna fila "Electiva" en 3°/4° medio en absoluto
(3°/4° medio se cubre entero con "Plan diferenciado").

**Investigación**: se cruzó "Agrupamientos" contra "Cursos" (normalizando
'º'/'°') para confirmar el nivel real de cada agrupamiento no regular:

| Modalidad | Agrupamiento | Nivel real | ¿Alcance documentado? |
|---|---|---|---|
| Optativa | 1MA, 1MB, 2MA, 2MB | 1°/2° medio | ✅ RCP.03 |
| **Electiva** | **1MA-1MB, 2MA-2MB** | **1°/2° medio** | ❌ RCP.04 exige 3°/4° |
| Plan diferenciado | 3M-4M | 3°/4° medio | ✅ RCP.05 |

**Decisión** (explícita del equipo, no una inferencia mía): si un "Minor"
no está mencionado en el documento de restricciones para ese nivel, no se
incluye — punto. Nos regimos solo por lo que el documento define, no se
inventa una regla nueva para acomodar un dato del Excel que quedó fuera de
alcance.

**Corrección**: `convertir_excel_fases.py` ahora valida, para cada oferta no
regular, que el/los nivel(es) de sus cursos participantes calcen con el
rango que el documento fija para esa modalidad (`Optativa`→1°/2°,
`Electiva`→3°/4°, `Plan diferenciado`→3°/4°). Si no calzan, la oferta se
omite (con aviso explicando por qué), en vez de colarse como demanda que
ninguna restricción valida.

**Resultado verificado — esto resuelve por completo el sobrecupo de RCP.02
en 1°/2° medio** (ver §2.2, ahora actualizado): con las 6 ofertas "Minor"
excluidas, la demanda semanal de 1°/2° medio pasa de 46 a **exactamente
42**, calzando al bloque con `max_bloques_dia` (9+9+9+9+6=42) — sin
necesidad de inventar ningún concepto de "libre disposición" para este
nivel:

| Curso | Regular | Franjas (Optativa) | Total | Tope semanal |
|---|---|---|---|---|
| 1MA / 1MB / 2MA / 2MB | 38 | 4 (2 Optativas × 2 bloques) | **42** | **42** |

289 tests siguen pasando; `chequeo_factibilidad_necesaria` sobre
`colegio_real.json` regenerado: OK.

**Archivos**: `src/problem/horarios_escolares/convertir_excel_fases.py`,
`Instances/colegio_real.json` (regenerado).

---

### 1.6 RLD.06 (recreo mínimo semanal) — resuelta por decisión de equipo (22-ago-2026)

La investigación de agosto 2026 (§2.1 más abajo) había concluido que
forzar dura la fórmula proporcional (`r/t × T_L`) era inviable — depende
de la topología del horario construido (que el docente quede "intermedio"
a un recreo), no de ningún dato de entrada. Eso sigue siendo cierto; lo
que se decidió distinto es **qué pregunta hay que responder**.

**Decisión**: el colegio se rige exclusivamente por su propio horario de
recreos, fijo (20 y 15 minutos) — la pregunta relevante deja de ser "¿el
recreo real alcanza el mínimo que exige la fórmula legal?" y pasa a ser
"¿el docente recibió el recreo real que el horario del colegio ya
define?", que es exactamente lo que RLD.04 garantiza por construcción. Con
eso, RLD.06 pasa a `RESTRICCIONES_DURAS` (nunca falla, mismo mecanismo que
RLD.04).

**La fórmula legal no se eliminó** — a pedido explícito del equipo, se
sigue calculando porque tiene valor informativo real: poder mostrar, por
docente, cuántos minutos exigiría la ley (Ley 20.903, art. 129 D.S. 453
MINEDUC) contra los minutos reales que el horario del colegio
efectivamente entrega, sin que esa comparación bloquee ni penalice nada.

**Implementación**: `jornada_laboral.detalle_recreo_legal()` — función
nueva, separada de `verificar_jornada_laboral()`, que no participa del
fitness ni de `factible`. Retorna `{docente: (recreo_real_min,
recreo_minimo_legal_min)}` para cada docente con jornada contractual
definida. `auditoria.py` construye un Hallazgo `RLD.06` aparte (ya no sale
del loop genérico de `detalle_jornada`, porque ya no genera
`ViolacionJornada`), con `estado=OK` siempre y el detalle de cuántos/qué
docentes quedan bajo el mínimo legal (informativo).

**Resultado verificado sobre `colegio_real.json`** (semilla de ejemplo):
28 de 30 docentes reciben menos recreo real que el mínimo que la fórmula
legal calcularía — y los 30 igual cumplen RLD.06, porque el criterio real
es el horario del colegio, no la fórmula. Ej.: Andrés Hernández real=50
min, mínimo legal=68 min; Camilo Aguilera real=55 min, mínimo legal=48
min (este sí supera la fórmula).

**Archivos**: `nucleo/jornada_laboral.py` (función nueva
`detalle_recreo_legal`, `RESTRICCIONES_DURAS`/`BLANDAS` actualizados),
`nucleo/objetivo.py` (`Diagnostico.detalle_recreo_legal`), `nucleo/auditoria.py`
(Hallazgo RLD.06 reconstruido aparte del loop genérico).

---

### 1.7 Colación docente — ventana real (Bloque 7/8), preferida pero no exclusiva

**Qué estaba mal**: `periodos_colacion_doc` se poblaba con **todos** los
bloques de clase (`ordenes_clase`), porque el conversor no encontraba un
dato explícito de qué bloques admiten colación docente. Pero sí existe:
la hoja "Periodos" trae la Observación **"Posible colación de lunes a
jueves"** exactamente en Bloque 7 y Bloque 8 (13:00-14:30, orden 10/11) —
la misma ventana que ya se usaba correctamente para colación
**estudiantil** (`periodos_colacion_est`), solo que nunca se leyó para la
versión docente.

**Primer intento (regresión real, detectada antes de aplicarla)**:
restringir `periodos_colacion_doc` a exactamente `(10, 11)` — nada más —
hizo saltar `docentes_sin_colacion_posible` de 3 (línea base ya
documentada en §1.1) a **18**. Antes de aceptar esto, se cruzó contra la
hoja real "Colación docente" (84 filas, `Docente`/`Día`/`Duración`) para
los 18 casos:

- **12 de 18** eran días en que el colegio **no espera colación** para ese
  docente (no hay fila en la hoja para ese `(docente, día)`) — sugiere que
  el disparador de RLD.03 (cualquier racha ≥300 min) puede estar exigiendo
  colación en días donde el colegio, en la práctica, no la necesita. Sigue
  abierto (ver §2.5 más abajo, sin cambios).
- **6 de 18** (Andrés Hernández Martes, Joaquín Araya Martes/Miércoles,
  Sebastián Valencia Miércoles/Jueves) eran días donde el colegio **sí**
  tiene una colación real de 45 min declarada — estos sí eran una
  regresión genuina: el docente tenía clase en Bloque 7 Y Bloque 8 ese
  día, así que la ventana estricta no le dejaba ningún candidato, aunque
  tuviera otros bloques libres reales.

**Corrección final**: Bloque 7/8 es el bloque **preferido**, no el único
permitido — `completar._colacion_requerida_y_candidato` intenta primero
`periodos_colacion_doc` (ahora `(10, 11)`); si el docente está ocupado en
ambos ese día, cae a cualquier otro período de clase libre del mismo
tramo (el criterio que ya existía antes de este cambio).

**Resultado verificado** (misma semilla de ejemplo):

| | Ventana original ("cualquier bloque") | Solo 7/8 (regresión) | 7/8 preferido + fallback |
|---|---|---|---|
| Colaciones asignadas | — | — | 63 (47 en 7/8, 16 en otro bloque) |
| Docentes sin colación posible | 3 | **18** | **2** |

299 tests pasando (`chequeo_factibilidad_necesaria`: OK).

**Archivos**: `convertir_excel_fases.py` (captura la Observación
"colación" de Periodos → `ordenes_colacion_docente`),
`nucleo/completar.py` (`_colacion_requerida_y_candidato` con fallback),
`Instances/colegio_real.json` (regenerado). Tests nuevos en
`tests/test_rld03_colacion_docente.py`
(`TestPeriodosColacionDocEsPreferidoNoExclusivo`, 3 tests).

### 1.8 Nota: 4 horas de "libre disposición institucional" para extender jornada contractual (sin implementar)

El usuario confirmó (22-ago-2026) que este colegio específico permite
extender la jornada contractual de un docente en hasta **4 horas**
adicionales, a discreción del colegio, cuando es necesario — un concepto
distinto de la libre disposición por curso (RCP.02). **No se implementó**:
no hay dato en el Excel (la hoja "Jornada contractual docente" no tiene
ninguna columna ni Observación que indique a qué docentes aplica ni
cuánto), así que no hay forma de saber a quién aplicarlo sin adivinar. Se
deja anotado porque es relevante para los casos de sobrecarga real ya
documentados en §1.3 (Andrés Hernández, Camilo Aguilera): si el colegio
confirma que a ellos específicamente se les puede ampliar el contrato en
esas 4 horas, esos casos dejarían de ser "infactibles reales" — pero
requiere el dato exacto (a quién, cuánto), no una regla general aplicada
a todos los docentes por igual.

### 1.9 RLD.03 — bug real en la definición de "racha continua" (corregido 22-ago-2026)

**Qué estaba mal**: `_colacion_requerida_y_candidato` medía el SPAN
completo del día `[primer activo, último activo]` como si fuera una única
racha continua — pero el documento define explícitamente $I_{p,q}$ como
"no opera sobre el total diario acumulado" (RLD.03 mide ventanas
GENUINAMENTE continuas, cortadas por cualquier ausencia real de actividad
laboral). Confirmado con datos reales: Alonso Tapia Lunes tenía huecos
reales en Bloque 9 y Bloque 11 dentro de su span `[5,12]` — dos rachas
separadas, ninguna por sí sola llegando a Θ=300 min — pero el código
exigía colación de todas formas, tratando el span entero como una racha.

La versión CORRECTA de esta detección ya existía en el código, sin usarse
para esto: `construccion._tramo_si_se_agrega` (la prevención de Nivel 2)
sí camina bloque por bloque desde el nuevo período hacia afuera,
deteniéndose en el primer período genuinamente inactivo — exactamente el
criterio que pide el documento. La corrección original de RLD.03 (§1.1)
copió el rango equivocado (`[min,max]`) en vez de reusar esa lógica.

**Corrección**: `_colacion_requerida_y_candidato` ahora arma rachas
genuinamente continuas (mismo criterio "activo" que
`_tramo_si_se_agrega`: clase ocupada, o recreo con clase antes Y después),
y `necesita_colacion` se activa si ALGUNA de esas rachas llega a Θ. La
búsqueda del candidato sigue sin acotarse a la racha específica que
disparó la exigencia — el documento define `P^{Col-Doc}` (Bloque 7/8)
como elegible para todo el día, no por ventana — así que sigue buscando
en el tramo completo `[primer activo, último activo]`.

**Resultado verificado, y por qué es tan grande** (misma semilla de
ejemplo, y confirmado estable en 8 semillas):

| | Antes (span completo) | Después (rachas genuinas) |
|---|---|---|
| Colaciones docente exigidas y asignadas | 63 | **0-2**, según semilla |
| Docentes sin colación posible | 2 | 1-4, según semilla |

La caída no es un bug nuevo — **conecta directo con el hallazgo de
compactación de §2.7**: una racha genuinamente continua de 300+ min
requiere que el docente quede empaquetado sin ningún hueco en 6-7 bloques
seguidos. Como la heurística de construcción no compacta de forma
confiable a un docente a través de sus distintas asignaturas/cursos (ver
§2.7), la mayoría de los docentes terminan con huecos reales en su día —
exactamente lo que hace que, correctamente medido, casi nunca exista una
racha ≥300 min sin interrupción. RLD.03 casi nunca se dispara HOY, no
porque esté mal la restricción, sino porque las jornadas construidas
raramente quedan lo bastante compactas para necesitarla.

299 tests pasando (4 tests existentes actualizados a escenarios de racha
genuinamente continua, ver `tests/test_rld03_colacion_docente.py`).

**Archivos**: `nucleo/completar.py`
(`_colacion_requerida_y_candidato` reescrita), `tests/test_rld03_colacion_docente.py`.

---

### 1.10 "Minor" pasa de excluido a asignación EXÓGENA y FIJA (decisión del profesor guía, 23-ago-2026)

**Contexto**: §1.5 documentó la exclusión de las 6 ofertas "Minor"
(modalidad "Electiva" aplicada a 1°/2° medio, fuera del alcance formal de
RCP.04) porque el documento de restricciones no las contempla en ese nivel.
El profesor guía revisó esa decisión y corrigió el enfoque: *"Para los
minor, por favor considérala como asignación exógena y fija a los
profesores de la solución inicial. No sé si esto es exactamente lo mismo
que excluir los minor, ya que si lo haces no se cumplen las horas
mínimas."* — es decir, excluirlas deja al curso por debajo de sus horas
curriculares mínimas; la solución es fijarlas tal cual ya están en el
horario real del colegio, sin dejar que Dsatur decida su ubicación.

**Dato fuente**: la hoja "Horario actual — Enseñanza Media" del Excel de
Fases (el horario real que el colegio ya opera, no un dato de entrada para
que el solver decida) trae exactamente las 12 filas necesarias (6 ofertas
× 2 bloques semanales cada una): 1MA-1MB Jueves Bloque 12/13 (G1/G2/G3), y
2MA-2MB Viernes Bloque 8/9 (G1/G2/G3), cada una con su docente ya fijo.

**Implementación** — mismo patrón arquitectónico que 'Jefatura' (Bloque 0,
RLE.08, ver `test_jefatura_bloque0.py`), con una diferencia clave: Jefatura
vive en su propio tipo de período ('jefatura'), nunca puede chocar con un
Nodo regular; 'Minor' vive en un período tipo 'clase' REAL, así que si
puede chocar — en el curso Y en el docente — y hace falta excluirlo
explícitamente de Dsatur, no basta con sembrar la ocupación:

- `instancia.AsignacionFija` (nueva dataclass) + `Instancia.asignaciones_fijas`
  — no consume dimensión del vector de prioridades ni pasa por Dsatur.
- `convertir_excel_fases.py` parsea la hoja "Horario actual", filtra filas
  con "Minor" en la columna Asignatura/actividad, y las traduce a
  `AsignacionFija` (traduciendo el número de Bloque de esa hoja al `orden`
  interno del período, igual que el fix de numeración de RJE.02 en §1.4).
- `colorear_dsatur` siembra `ocupacion_docente`/`ocupacion_curso_dia` con
  las asignaciones fijas ANTES de empezar Dsatur (igual que Jefatura), y
  además precomputa dos sets de exclusión — `bloques_fijos` (curso, día,
  orden) y `docentes_fijos` (docente, día, orden) — que `_candidatos_validos`
  y `_reparar_swap` consultan para nunca ofrecer esos (día, orden) a un
  Nodo regular/franja. Al final, se reinyectan en `grilla` con
  `nodo_id=-2` (sentinel, distinto de Jefatura=-1 y de nodos regulares
  ≥0).
- `chequeo_factibilidad_necesaria` (RCP.01, pre-vuelo) suma la demanda de
  las asignaciones fijas al tope semanal del curso, contando por (curso,
  día, orden) DISTINTO — no por fila — porque varias ofertas "Minor"
  (G1/G2/G3) son secciones PARALELAS simultáneas en el mismo bloque para
  el mismo par de cursos, no bloques adicionales.
- `io_instancias.py` serializa/deserializa `asignaciones_fijas`.

**Bug real encontrado y corregido durante la implementación** (regresión
detectada por `tests/test_convertir_excel_fases.py` al regenerar
`colegio_real.json`): el docente de un "Minor" también dicta clases
regulares a OTROS cursos (ej. Vicente García dicta "Minor - G2" a
1MA-1MB Jueves y también Historia regular a otro curso). La primera
versión de la exclusión solo cubría el CURSO (`bloques_fijos`); sin la
exclusión explícita por DOCENTE (`docentes_fijos`), Dsatur podía
doble-reservarlo en el mismo (día, orden) para un curso distinto —
detectado porque `RLE.01 violada en ('Viernes', 8)` en 14/15 semillas.
Corregido agregando `docentes_fijos` como segunda exclusión.

**Segundo bug propio, encontrado antes de commitear** (no llegó a romper
tests porque no había test que lo cubriera aún): la primera versión de la
suma de demanda en `chequeo_factibilidad_necesaria` sumaba +1 por CADA fila
de `asignaciones_fijas`, contando las 3 secciones paralelas de un mismo
Minor (G1/G2/G3, mismo día/orden/cursos) como 3 bloques en vez de 1.
Corregido deduplicando por (curso, día, orden) antes de sumar — mismo
criterio que ya usa `bloques_fijos` en `construccion.py`.

**Resultado verificado sobre `colegio_real.json` regenerado**: la demanda
semanal de 1MA/1MB/2MA/2MB queda en exactamente **42** (38 regular + 2
Optativa + 2 Minor), calzando al bloque con el tope físico de 42 — **no
hizo falta ningún cambio a `max_bloques_dia`** para 1°/2° medio (la
subida a 46 mencionada como pendiente en revisiones previas de este
documento resultó innecesaria una vez hecho el cálculo real). 367 tests
pasando (299 + 68 nuevos en `tests/test_asignacion_fija_minor.py`);
`chequeo_factibilidad_necesaria` sobre `colegio_real.json`: OK.

**Pendiente**: esta interpretación de "asignación exógena y fija" se dejó
anotada en `preguntas_reunion_profesor.md` para que el profesor confirme
que la implementación calza con lo que pidió.

**Archivos**: `instancia.py` (`AsignacionFija`), `convertir_excel_fases.py`,
`nucleo/construccion.py` (`_candidatos_validos`, `_reparar_swap`,
`colorear_dsatur`), `nucleo/decoder.py` (`chequeo_factibilidad_necesaria`),
`io/io_instancias.py`, `Instances/colegio_real.json` (regenerado),
`tests/test_asignacion_fija_minor.py` (nuevo).

---

### 1.11 Reunión con el profesor guía (25-ago-2026) — nueva fuente de datos y cierre de RCP.02

Hery compartió la transcripción de la reunión de coordinación y un nuevo
archivo, mucho más completo que los que ya usábamos: `docs/documentacion
colegios/00 - Programación Cursos + Remuneracion - 2026 - v21.xlsm` (26
hojas — remuneración/previsión del colegio junto con la programación de
cursos; las hojas relevantes para el solver son `BASES Curriculares`,
`Anál CargaCol vs BasesCurr`, `Minor`, `Optativos`, `Electivos`,
`PARRILLA SEMANAL POR CURSO`, `HORARIO_POR_DOCENTE`).

**1) Validación cruzada de "Minor" (§1.10) — coincide exacto**: el archivo
trae una hoja `Minor` dedicada (columnas Grupo/Nombre Electivo/Sección/
Docente/Día/Clave/Curso), independiente de la hoja "Horario actual" de
`03 - Datos de Entrada por Fases.xlsx` que usa `convertir_excel_fases.py`.
Las 12 filas para 1MA-1MB (Jueves, Bloque 9-10) y 2MA-2MB (Viernes, Bloque
5-6) coinciden **exactamente** — mismo día, mismo bloque, mismo docente por
sección — con lo que ya extrajimos e implementamos como `AsignacionFija`.
De paso, esta hoja confirma que el alcance de "Minor" es completo: existen
otras ofertas "Minor" para 7°/8° básico, fuera de nuestros 8 cursos de
Enseñanza Media, así que no falta nada por incorporar.

**2) RCP.02 ("libre disposición") — cerrada, sin necesidad de mecanismo
nuevo**. La reunión explicó la regla de negocio real: *"Para primer y
segundo medio, los minors consumen 2 horas de las horas de libre
disposición del curso (no las 6 totales); las demás horas de libre
disposición se consideran ya distribuidas por el colegio según el plan
curricular."* La hoja `BASES Curriculares` (bases MINEDUC oficiales, con
JEC) confirma los números exactos para 1°/2° medio: Subtotal obligatorio
= **36** horas/semana + Libre Disposición = **6** horas/semana = Total
mínimo **42** — igual al tope físico que ya usa `max_bloques_dia`.

Se hizo la reconciliación completa, asignatura por asignatura, contra las
`cargas` reales de `colegio_real.json` (curso 1MA, ejemplo representativo
de los 4 cursos 1°/2° medio):

| Categoría MINEDUC (base) | Horas base | Cómo se cumple en los datos reales |
|---|---|---|
| Lengua y Literatura (6), Matemática (7), Historia (4), Orientación (1), Tecnología (2), Religión (2), Idioma extranjero (4) | 26 | `cargas` regulares, 1:1, sin diferencia |
| Ciencias Naturales (6) | 6 | `cargas` regulares: Biología+Física+Química, 2h c/u |
| Artes visuales o música (2) | 2 | Optativa (`ofertas_no_regulares`, ya modelada como franja) |
| Educación física y salud (2 de las 4 reales) | 2 | `cargas` regulares (las otras 2h son "extra", ver abajo) |
| **Subtotal obligatorio** | **36** | — |
| Filosofía (extra, no exigida en 1°/2° medio) | 2 | `cargas` regulares |
| Educación física extra (4 reales − 2 base) | 2 | `cargas` regulares |
| Minor | 2 | `AsignacionFija` (§1.10) |
| **Libre Disposición** | **6** | 2+2+2, sin resto sin explicar |
| **Total** | **42** | = `max_bloques_dia` exacto |

Cero horas sin explicar, cero doble conteo. Y el colegio ya hizo este
mismo ejercicio en su propia hoja `Anál CargaCol vs BasesCurr`: compara
"Carga colegio" contra "Bases Curriculares" para los 8 cursos y da
**Delta = 0 en los 8** (1MA a 4MB) — solo hay diferencias en cursos de
básica, fuera de nuestro alcance. Con esto, la pregunta 3 del documento de
preguntas al profesor queda **resuelta**: no hace falta implementar un
mecanismo formal de RCP.02 — cada hora de libre disposición ya tiene un
mecanismo real que la cubre (regular, Optativa o `AsignacionFija`), tal
como recomendó la reunión ("asumir lo definido en la planilla del colegio
como dato de entrada para evitar restricciones innecesarias").

Esto también deja obsoleta la hipótesis de §2.2 sobre la columna "Bloques
habilitados para clases" — no hizo falta ese campo para cerrar RCP.02, así
que no se implementó.

**3) Confirmaciones directas de la reunión** (sin cambio de código, cierran
preguntas abiertas):
- Jefatura como "Bloque 0", contando en la jornada no lectiva/permanencia
  del docente — exactamente el mecanismo ya implementado (§2.3, RLE.08).
- Colación docente con la misma regla que estudiantil ("si tienen clases
  antes y después de un bloque específico, se les asigna colación") — el
  mismo criterio de racha/hueco que ya usa `completar._colacion_requerida_y_candidato`
  (§1.9).
- Colación no cuenta como jornada laboral/lectiva según la ley vigente,
  se puede dejar sin restricción fuerte — ya resuelto como RLD.06 (§1.6).

**4) Preguntas nuevas que quedaron anotadas** en
`preguntas_reunion_profesor.md` para una próxima conversación (no
implementadas todavía, deliberadamente):
- La hoja `Optativos` muestra que, en el horario real actual, la Optativa
  de 1°/2° medio **también** viene con día/bloque/docente ya fijos por
  curso — misma forma que "Minor" antes de fijarlo. Hoy seguimos
  modelándola como franja que decide Dsatur (consistente con RCP.03). No
  se tocó sin confirmar con el profesor si debe pasar al mismo mecanismo
  de `AsignacionFija`.
- Nuestra modalidad `ofertas_no_regulares` llamada `"Plan diferenciado"`
  en realidad corresponde a lo que el colegio llama **"Electivos"**
  (`Elect-G1/G2/G3` en la hoja `Electivos`) — no a la categoría curricular
  MINEDUC formal "Formación Diferenciada" (18h obligatorias dentro del
  Subtotal de 3°/4° medio). Es una diferencia de nombres, no un bug — los
  números ya calzan (`bloques_semanales=6` por grupo coincide exacto con
  el patrón real de 3 sesiones/semana × 2 bloques que muestra la hoja
  `Electivos`) — pero vale la pena aclarar la nomenclatura con el profesor
  para no confundirla al comparar contra el documento formal.

**Archivos**: `docs/documentacion colegios/00 - Programación Cursos +
Remuneracion - 2026 - v21.xlsm` (nuevo, de referencia/validación — no lo
lee el conversor), `preguntas_reunion_profesor.md` (preguntas 3 y 3b
cerradas, 2 preguntas nuevas agregadas), esta sección.

---

### 1.12 Colación docente (RLD.03) — estricta a Bloque 7/8, sin fallback (corrige la decisión de §1.7, 25-ago-2026)

**Instrucción explícita**: *"con respecto a la colación esa sí o sí va
entre los bloques 7/8 y para [que] docentes cumplan con la cantidad de
tiempo req[uerido] que son 300 min pueden optar por colación entre los
bloques 7/8"* — sin excepción, ni para colación estudiantil (RJE.02, ya
era así) ni para colación docente (RLD.03, que sí tenía un fallback desde
§1.7).

**Verificado contra el horario real completo** (`00 - Programación
Cursos...xlsm`, hoja `PARRILLA SEMANAL POR CURSO`, con el detalle bloque a
bloque de los 8 cursos, los 5 días): en absolutamente TODOS los casos —
32 combinaciones (8 cursos × 4 días que aplica, viernes es un día corto
sin colación) — la colación estudiantil cae en Bloque 7 O Bloque 8, nunca
en otro período, nunca en ambos a la vez. Confirma que §1.7 tenía razón en
la ventana (Bloque 7/8), pero la relajación ("cae a cualquier otro bloque
si ambos preferidos están ocupados") nunca debió existir — el colegio real
NUNCA lo necesita.

**Corrección**: `completar._colacion_requerida_y_candidato` ya no cae a
"cualquier otro período de clase libre" si Bloque 7 y Bloque 8 están
ambos ocupados — busca únicamente dentro de `periodos_colacion_doc`. Si
ninguno está libre, `candidato=None` (honesto: "sin colación posible" en
vez de una colación en un bloque que el colegio real nunca usaría para
eso).

**Archivos**: `nucleo/completar.py`
(`_colacion_requerida_y_candidato`), `tests/test_rld03_colacion_docente.py`
(clase `TestPeriodosColacionDocEsPreferidoNoExclusivo` renombrada a
`TestPeriodosColacionDocEsEstricto`, tests actualizados).

---

### 1.13 Intento de reforzar la reserva de Bloque 7/8 en construcción — probado y revertido (25-ago-2026)

Con §1.12 ya estricto, quedaba la mitad más difícil: hacer que Nivel 2
(`construccion._candidatos_validos`) reserve Bloque 7/8 con más fuerza,
para que la colación fuera alcanzable en la PRÁCTICA (no solo permitida
por definición) — la opción (b) de la pregunta 1 original.

**Lo que se probó**: subir el peso de `reservado_colacion_est` y
`riesgo_colacion_doc` de +1 a +10 en el cálculo de nivel, más una tercera
señal nueva (`agota_colacion_est`, ×10): "colocar este bloque dejaría a
algún curso en CERO periodos de colación estudiantil libres ese día" —
computada recorriendo los nodos ya colocados que comparten el curso
(precisión por curso, no la unión conservadora de vecinos por conflicto).

**Resultado medido, sobre `colegio_real.json`, 20 semillas** (antes/después,
mismo método que preguntas_reunion_profesor.md):

| Métrica | Antes (§1.7, sin este cambio) | Con el refuerzo ×10 |
|---|---|---|
| RJE.02 (colación estudiantil) falla | 18/20 | **20/20** |
| RCP.01 (currícula sin ubicar), cualquiera | 9/20 (solo Filosofía) | **20/20**, con 7-11 asignaturas distintas sin ubicar por semilla |

Empeoró, no mejoró — y no por un bug de implementación (se verificó con
el peso en 1, en vez de 10, y el problema seguía): la razón de fondo es
que 1°/2° medio quedó con demanda EXACTAMENTE igual al tope físico tras
fijar "Minor" (42=42, ver §1.11) — **sin ninguna holgura real**. En un
sistema sin holgura, reforzar una preferencia en un lado (evitar Bloque
7/8) no tiene dónde "ceder" sin empujar el problema a otro lado (otra
asignatura, en el mismo bloque que ahora no puede usar). Ver §1.14 — esto
es el mismo fenómeno, no dos problemas distintos.

**Se revirtió por completo**: `_candidatos_validos` quedó exactamente
como antes de este intento (nivel = `reservado_colacion_est` +
`riesgo_colacion_doc`, ambos peso 1, sin la señal `agota_colacion_est`).
Se deja documentado para no repetir el intento sin resolver primero
§1.14 — la heurística de construcción no es el lugar para arreglar esto;
hace falta presión de optimización real.

**Archivos**: `nucleo/construccion.py` (revertido a estado previo a este
intento; sin diff neto).

---

### 1.14 HALLAZGO MAYOR: fijar "Minor" dejó 1°/2° medio sin holgura — invalida las cifras de 18/20 y 9/20 anteriores como medida de calidad del heurístico

**Contexto**: al investigar §1.13, se corrió el mismo chequeo empírico de
20 semillas que originó las preguntas 1 y 2 de `preguntas_reunion_profesor.md`
— pero esta vez SOBRE `colegio_real.json` ya con "Minor" fijo (§1.10), no
sobre la versión con "Minor" excluido que se usó para esas cifras
originales. El resultado, incluso SIN tocar nada de colación (revirtiendo
completamente §1.12/§1.13, solo con el efecto de tener "Minor" fijo):

| Métrica | Con "Minor" excluido (cifra original, §1.5) | Con "Minor" fijo (§1.10, estado actual) |
|---|---|---|
| RJE.02 (colación estudiantil) falla | 18/20 | **20/20** |
| RCP.01 (currícula sin ubicar), cualquiera | 9/20 (solo Filosofía) | **20/20**, con hasta 11 asignaturas distintas sin ubicar por semilla (Religión, Tecnología, Educ. Física, Biología, Inglés, Consejo, Química, Física, Lenguaje, Matemáticas, Filosofía) |

**Por qué pasa esto — no es un bug de "Minor", es la consecuencia
aritmética directa y ya documentada de §1.11**: antes de fijar "Minor",
1°/2° medio tenía demanda regular+Optativa ≈ 40 contra un tope físico de
42 — 2 bloques de holgura real por curso. Al fijar "Minor" (2 bloques más
por curso), la demanda pasa a ser EXACTAMENTE 42 = tope físico, sin
ningún margen. Con cero holgura, un heurístico voraz sin backtracking
(Dsatur + vector de prioridades aleatorio, sin ninguna optimización real)
tiene que acertar la asignación PERFECTA — un solo bloque mal puesto en
cualquier curso/asignatura dejà a OTRA asignatura sin dónde caer ese día.
Eso explica por qué ahora fallan asignaturas completamente ajenas a
"Minor" o a Filosofía (Religión, Tecnología, etc.) — no es que estén "más
escasas" de docentes, es que ya no hay ningún margen de error en la
construcción.

**Esto NO significa que fijar "Minor" fue un error** — al contrario, §1.10
y §1.11 probaron con evidencia dura (la hoja `Minor` real, la
reconciliación `Anál CargaCol vs BasesCurr` con Delta=0) que el colegio
real SÍ logra un horario factible con esta misma demanda exacta, todos los
días. La conclusión correcta es la inversa: **las cifras "18/20" y "9/20"
de las preguntas 1 y 2 ya no sirven como diagnóstico de qué tan buena es
la heurística** — con demanda=tope exacto, CUALQUIER construcción de un
solo intento sin presión de optimización real va a fallar casi siempre,
sin importar qué tan bien esté escrita. La única forma real de saber si
el problema es alcanzable en la práctica es correr la metaheurística de
verdad (SBOA, con iteraciones reales) en vez de vectores aleatorios
crudos — exactamente la pregunta 5 original, que pasa de "sería
metodológicamente más prolijo" a "es la única forma de obtener una
respuesta real" con este hallazgo.

**Estado de SBOA — ya implementada, no hace falta escribir código
nuevo**: se revisó `src/metaheuristics/Codes/SBOA.py` (algoritmo
completo, interfaz estándar `iterarSBOA(maxIter, iter, dim, population,
fitness, best, fo)`), `solver/domain_managers/horarios_escolares.py`
(`HorariosEscolaresDomainManager.fo()` ya expone el contrato exacto que
pide SBOA, `mh_name` por defecto es `"SBOA"`), y
`src/util/json/experiments_config.json` (`horarios_escolares: true`,
`mhs: ["SBOA"]`, `instancias.H_E: ["colegio_real"]`,
`experimentos.H_E: {iteraciones: 300, poblacion: 40, num_experimentos: 1}`)
— todo el cableado ya existe y está configurado para correr 300
iteraciones × 40 individuos sobre `colegio_real`. Lo único que falta es
que alguien del equipo ejecute `main.py` (o el flujo de
`Scripts/crearBD.py` + `Scripts/poblarDB.py` + `main.py` si es la primera
vez) — no es una tarea de código pendiente, es una corrida real pendiente.

**Archivos**: ninguno modificado (hallazgo de investigación, sin cambio de
código); actualiza el contexto de `preguntas_reunion_profesor.md`
preguntas 1, 2 y 5.

---

### 1.15 Primera corrida real de SBOA sobre `colegio_real` (26-ago-2026) — confirma §1.14 con datos reales, no simulados

El equipo corrió el experimento (`main.py`, `id_experimento=1`,
`iter:100,pop:20`, terminó en ~12 min). Se recuperó el vector solución
guardado en `resultados.db` y se recodificó con `decodificar()` +
`auditar()` (código actual) para diagnosticar exactamente qué falló.

**Resultado**: `factible=False`, fitness final = **83.505** (convergió
del todo — `std_fitness=0` desde la iteración ~96/100, la población
colapsó a un único punto antes de agotar las iteraciones). Descomposición
exacta del fitness:

| Componente | Valor | % del total |
|---|---|---|
| `Perm^Fis` (permanencia física real, no es violación) | 30.105 min | 36% |
| RCP.01 — 4 asignaturas sin ubicar completas (10.000 c/u) | 40.000 | **48%** |
| RLD.03 — 1 colación docente incumplida (2.000) | 2.000 | 2% |
| RLD.02 — 1 violación de jornada laboral dura (3.000) | 3.000 | 4% |
| Penalización blanda (RPE.02-05) | 8.400 | 10% |

**RCP.01 (el 48% del fitness) — confirma §1.14 con una corrida real, no
con vectores aleatorios**: las 4 asignaturas que quedaron sin ubicar son
`Matemáticas@1MA` (3/7), `Educ. Física@1MB` (0/4), `Inglés@2MA` (0/4) y
`Matemáticas@2MB` (3/7) — **las 4 en cursos de 1°/2° medio**, exactamente
donde fijar "Minor" dejó la demanda en 42=42 (cero holgura). Que Educ.
Física e Inglés hayan quedado en 0/4 (ni un solo bloque ubicado) es
consistente con el mecanismo ya descrito: `construccion.colorear_dsatur`
corta el intento para un nodo en cuanto no encuentra NINGÚN candidato y
sigue con el resto — un nodo puede quedar completamente vacío si su turno
en el orden de saturación llegó demasiado tarde, cuando ya no quedaba
ningún bloque libre compatible con la disponibilidad de su docente. Con
100 iteraciones × 20 individuos, SBOA converge por completo pero a un
óptimo local que sigue arrastrando este problema — la metaheurística no
tiene forma de "reparar" un bloque que el decodificador nunca pudo
ubicar, solo puede intentar otro vector que decodifique distinto.

**RLD.02 + RLD.03 sobre Camilo Aguilera — NO es un hallazgo nuevo,
conecta con la pregunta 9 ya documentada**: el mismo docente aparece con
`lectivo 540 min > 65% de 720 min contractual` (RLD.02, se excede por 72
min) Y sin colación posible el Miércoles (RLD.03) — ambos son síntoma de
la MISMA sobrecarga real de este docente, ya identificada antes de esta
corrida (`preguntas_reunion_profesor.md` pregunta 9: "2 casos de
sobrecarga real ya detectados: Andrés Hernández, Camilo Aguilera"). Esta
corrida da un ejemplo concreto y reproducible para llevarle al profesor.

**Qué hacer al respecto — opciones, no una sola respuesta correcta**:

1. **Volver a correr con más presupuesto** (`experiments_config.json`
   quedó en `iteraciones:100, poblacion:20` — se había subido a 300×40
   antes, pero al momento de esta corrida el archivo ya tenía 100×20 de
   nuevo). Con `std_fitness=0` ya en la iteración 96/100, más
   iteraciones con la MISMA población de 20 probablemente no ayuden solas
   (ya convergió) — subir la población (más diversidad) tiene más
   posibilidades de escapar este óptimo local. También conviene subir
   `num_experimentos` (hoy en 1) a varias corridas independientes: SBOA es
   estocástico, y una sola corrida no dice si esto falla siempre o solo a
   veces.
2. **Si con más población/corridas sigue fallando siempre en RCP.01**: es
   evidencia de que el decodificador (Dsatur, Nivel 2) necesita una
   mejora real — no una heurística de prioridad más (§1.13 ya mostró que
   eso empeora), sino backtracking genuino (deshacer una asignación
   anterior cuando un nodo posterior queda sin ningún candidato), un
   cambio de arquitectura más grande que no se intentó todavía.
3. **Camilo Aguilera (RLD.02/RLD.03)**: llevarle la pregunta 9 al profesor
   con este ejemplo concreto — si confirma que puede ampliarse su jornada
   contractual (las "4 horas de libre disposición institucional"
   mencionadas en la reunión), este par de violaciones específicas
   debería desaparecer sin tocar código.

**Archivos**: ninguno modificado (análisis de un resultado ya corrido).

---

### 1.16 Camilo Aguilera en el horario REAL — bien distribuido; el bug estaba en Nivel 1, no en los datos (26-ago-2026)

Se buscó a "Camilo Aguilera" en toda la hoja `PARRILLA SEMANAL POR CURSO`
y en `Electivos` del Excel nuevo, para responder: ¿el colegio real lo
sobrecarga, o es nuestro solver el que lo hace mal?

**Su carga REAL completa** (Filosofía regular + su sección de la franja):

| Actividad | Cursos/sección | Bloques/semana | Minutos |
|---|---|---|---|
| Filosofía regular | 3MB (Miércoles B5-6), 4MA (Miércoles B1-2) | 4 | 180 |
| "Plan diferenciado G3 - Filosofía Política" (su sección — hay OTRA sección paralela con Daisy Aguirre, mismo horario, para el resto de los estudiantes) | 3MA/3MB/4MA/4MB combinados | 6 | 270 |
| **Total real** | | **10** | **450** |

Su `jornada_contractual_min = 720` (dedicación parcial, solo disponible
Martes/Miércoles/Jueves) → tope RLD.02 = 65% × 720 = **468 min**. El
horario real lo deja en **450 ≤ 468** — cumple, con solo 18 min de
margen, pero cumple. **El colegio SÍ lo distribuye bien.**

**Por qué nuestra corrida de SBOA (§1.15) lo dejó en 540 min (violando
RLD.02)**: revisando `construccion.asignar_docentes` (Nivel 1, GAP
greedy que decide qué docente dicta cada asignatura regular), el balance
de carga (`carga_actual`) es puramente por CANTIDAD DE BLOQUES, nunca por
jornada contractual — y ni siquiera sabe que un docente ya tiene bloques
comprometidos por una franja fija (`ofertas_no_regulares`). Camilo
Aguilera es habilitado, junto con Daisy Aguirre
(`jornada_contractual_min=1920`, jornada completa), para dictar Filosofía
regular en LOS 8 cursos — nada en el algoritmo le impide terminar con más
de sus 2 cursos reales si el vector de prioridades lo favorece, aunque
eso le exceda su 65%.

**Corrección**: antes de elegir el mejor candidato para cada carga
regular, se descartan los habilitados para quienes esta carga superaría
`psi_proporcion_lectiva × jornada_contractual_min` (sumando lo que ya
tienen comprometido por franjas/`AsignacionFija` + cargas regulares ya
asignadas) — salvo que ESO deje la lista vacía (ahí se usa la lista
completa: limitación real de dotación, no algo que Nivel 1 pueda
resolver solo). El balance por cantidad de bloques (para desempatar entre
los que sí caben) se deja sin tocar.

**Resultado verificado** (20 semillas, `colegio_real.json`, antes/después):

| Métrica | Antes | Después |
|---|---|---|
| RLD.02 (cualquier docente) | 20/20 | **0/20** |
| RLD.02 específico Camilo Aguilera | 20/20 | **0/20** |
| RLD.03 (colación docente) | 20/20 | **12/20** (mejoró de rebote) |
| RJE.02 (colación estudiantil) | 18/20 | 20/20 |
| RCP.01 (currícula sin ubicar) | 19/20 | 20/20 |
| fitness promedio | 83.561 | 125.088 |

**Lectura honesta**: RLD.02 queda resuelto de verdad (era el objetivo) y
RLD.03 mejora de rebote (docentes menos sobrecargados en general dejan
más margen para colación). Pero RJE.02/RCP.01 — ya en 18-19/20 ANTES de
este cambio, por la holgura cero de §1.14 — empeoran levemente: al
descartar candidatos por RLD.02, quedan menos opciones disponibles para
otras asignaturas, y sin ninguna holgura real eso a veces empuja el
problema a otro lado. No es motivo para revertir (RLD.02 es una
restricción dura real, y arreglarla bien vale más que el fitness
agregado bajo vectores aleatorios) — pero sí es la misma conclusión de
§1.14: sin una corrida real de SBOA con presión de optimización de
verdad, cualquier ganancia en una restricción dura puede aparecer como
pérdida en otra bajo un solo intento sin optimizar.

**Archivos**: `nucleo/construccion.py` (`asignar_docentes`).

---

### 1.17 HALLAZGO MAYOR: bug real explica por qué 1°/2° medio SIEMPRE tenía exactamente 4 bloques sin ubicar (26-ago-2026)

**Contexto**: el usuario, tras varias corridas propias, notó un patrón raro:
1°/2° medio quedaba siempre con bloques libres/sin ubicar, 3°/4° medio
nunca. Se verificó con datos reales (no solo con el vector guardado en
BD): sobre 15 semillas aleatorias, **1MA/1MB/2MA/2MB quedaban con
EXACTAMENTE 4 bloques sin ubicar cada uno, en las 15/15 semillas, sin una
sola excepción** — 3MA/3MB/4MA/4MB, en cambio, quedaban en 0 (14/15) o 1
(1/15). Ese nivel de consistencia (ni una vez varía, pase lo que pase con
el vector de prioridades) es la señal de que no es mala suerte del
heurístico — es un límite estructural real, y efectivamente lo era: un
bug.

**El bug**: en `colorear_dsatur`, al sembrar `ocupacion_curso_dia` (el
contador que usa RJE.01/`max_bloques_dia` para saber cuánto le queda
disponible a un curso ese día) con las `asignaciones_fijas` de "Minor",
el código sumaba **+1 por cada FILA** de `asignaciones_fijas`, no por
(curso,día,orden) DISTINTO. "Minor" en 1°/2° medio siempre tiene 3
secciones paralelas (G1/G2/G3, ver §1.10) en el MISMO (día,orden) — así
que 1MA/1MB, con Minor los jueves en 2 bloques × 3 secciones = 6 filas,
veían su contador de Jueves arrancar en **6** en vez de **2** (el número
real de bloques distintos que Minor ocupa). Esas 4 unidades de sobra
(6-2=4) le restaban 4 bloques de capacidad real a Jueves para 1MA/1MB —
exactamente el mismo mecanismo para 2MA/2MB con Minor los viernes (6 en
vez de 2), agravado ahí porque Viernes solo tiene 6 bloques de tope en
total. 3°/4° medio no tiene Minor (solo Optativa/Electivo, que no pasa
por `asignaciones_fijas`), así que nunca activaba este bug — de ahí la
asimetría exacta que notó el usuario.

**Corrección**: se cuenta por (curso,día,orden) DISTINCTO — mismo
criterio que ya usaba correctamente el set `bloques_fijos` (y que
`chequeo_factibilidad_necesaria` ya usaba bien desde §1.10; el bug estaba
únicamente en esta siembra de `colorear_dsatur`, no en el chequeo de
pre-vuelo, que por eso nunca lo detectó).

**Resultado verificado** (mismas 15/20 semillas, `colegio_real.json`,
antes/después — sin tocar nada de colación ni de RLD.02, cambio aislado):

| Métrica | Antes | Después |
|---|---|---|
| Bloques libres 1MA/1MB/2MA/2MB (de 15 semillas) | **4 en 15/15** | **0 en 14/15**, 1 en la restante |
| RCP.01 (currícula sin ubicar) | 20/20 | **1/20** |
| RLD.02 (ya resuelto en §1.16) | 0/20 | 0/20 (sin cambio, ya estaba bien) |
| RLD.03 (colación docente) | 12/20 | 12/20 (sin cambio, no relacionado) |
| RJE.02 (colación estudiantil) | 20/20 | 20/20 (sin cambio — problema aparte, ver §1.13) |
| fitness promedio | 125.088 | **57.310** (-54%) |

RCP.01 (currícula sin ubicar) prácticamente desaparece: de fallar en
TODAS las semillas a fallar en 1 de 20. Este era, con mucha diferencia, el
problema más grave de todos los identificados hoy — más que la holgura
cero en sí (que sigue existiendo matemáticamente, 42=42), lo que la hacía
imposible de navegar en la práctica era este bug, que le restaba margen
real que sí existía.

**Test de regresión**: se armó un caso mínimo (1 curso, 3 secciones
paralelas de Minor en el mismo bloque, 1 carga regular que debe usar los
3 bloques restantes del día) y se confirmó que falla con el código viejo
(1/3 bloques ubicados en 10/10 semillas) y pasa con la corrección (3/3).

**Lo que queda pendiente** (sin relación con este bug): RJE.02 (colación
estudiantil) sigue fallando en 20/20 — es el problema que ya se investigó
y revirtió en §1.13 (reforzar la reserva de Bloque 7/8 empeoraba las
cosas). Con la holgura real restaurada por este fix, vale la pena
reconsiderar si un refuerzo similar ahora se comporta distinto — no se
volvió a intentar todavía.

**Archivos**: `nucleo/construccion.py` (`colorear_dsatur`),
`tests/test_asignacion_fija_minor.py` (clase
`TestSeccionesParalelasNoAgotanElTopeDiario`, nueva).

---

### 1.18 Primera solución 100% FACTIBLE de `colegio_real` (26-ago-2026)

Con los fixes de §1.16 (RLD.02) y §1.17 (bug de holgura) ya aplicados, y
`experiments_config.json` en `iteraciones:150, poblacion:40` (subido
desde 100×20), el equipo corrió SBOA de nuevo (`id_experimento=1`,
terminó en 2151 s ≈ 35.8 min). Se recuperó el vector y se recodificó con
el código actual:

- **`factible = True`.** Los 19 hallazgos de auditoría: 17 OK, 2
  informativos (RPE.01-05, RCP.04), **0 VIOLADA**.
- `bloques_sin_ubicar = 0`, `colaciones_incumplidas = 0`,
  `colaciones_est_incumplidas = 0`, `violaciones_jornada_laboral = 0`.
- Los 8 cursos quedan en **42/42 bloques usados, 0 libres** — utilización
  perfecta, sin excepción.
- `fitness = 33.740` = 26.830 (Perm^Fis, costo real) + 0 (penalización
  dura) + 6.910 (blanda, preferencias RPE, no afecta factibilidad).

Es la primera solución completamente factible de `colegio_real.json` en
toda la sesión — confirma que, con los bugs corregidos y presión de
optimización real (no vectores aleatorios crudos), el solver SÍ llega a
lo que el colegio ya logra a mano. Buen candidato para usar como
referencia/línea base de aquí en adelante; se puede exportar a Excel
legible por curso/docente con `io/exportar_excel.py`
(`exportar_curso_excel`/`exportar_docente_excel`) si hace falta
inspeccionarlo visualmente o compararlo celda a celda contra el horario
real.

**Archivos**: ninguno modificado (análisis de un resultado ya corrido).

---

### 1.19 FO de la solución real del colegio, por ingeniería inversa (26-ago-2026)

Se reconstruyó el horario real del colegio (Excel) como una salida del
decodificador (mismos `Nodo`/`ResultadoConstruccion`/`GrupoB`) y se le
aplicó `objetivo.evaluar()` tal cual, para tener un valor de FO de
referencia. Resultado: `fitness=50.235`, `factible=False` (el propio
horario real no cumple RLD.03/RJE.02/RLE.06 tan estricto como los define
el modelo formal — 8 docentes sin colación posible, 1 curso sin colación
estudiantil, 2 choques de disponibilidad ya conocidos). Comparado contra
la mejor corrida de SBOA de §1.18 (`fitness=33.740`, `factible=True`): el
Perm^Fis (costo físico real) es casi idéntico entre ambas (27.360 vs
26.830), toda la diferencia de fitness viene de que la solución real no
es "factible" bajo nuestras reglas exactas. Conclusión: **33.000-34.000
con factible=True es mejor referencia de "buena solución" que los
50.235 de la solución real** para comparar corridas futuras. Detalle
completo, metodología y tabla comparativa en
[`fo_solucion_real_ingenieria_inversa.md`](./fo_solucion_real_ingenieria_inversa.md)
(archivo nuevo, dedicado).

**Archivos**: `docs/documentacion colegios/fo_solucion_real_ingenieria_inversa.md` (nuevo).

---

### 1.20 GWO y WOA (otro equipo, 1500 iter × 40 pob) — GWO 3/3 factible con el mejor Perm^Fis visto, WOA repite el problema de RJE.02 (27-ago-2026)

Otro equipo corrió GWO y WOA (3 corridas c/u) sobre `colegio_real` con
1500 iteraciones (10× la corrida de SBOA de §1.18). Se decodificaron los
6 vectores con nuestro código actual — fitness recalculado coincide
exacto con el de su BD en los 6 casos. **GWO: 3/3 factible**, mejor
Perm^Fis visto en toda la sesión (24.905, mejor que la solución real del
colegio y que SBOA). **WOA: 1/3 factible** — las otras 2 fallan por
RJE.02 (colación estudiantil), la MISMA restricción sin resolver de
§1.13/§1.17 — confirma que no es un problema exclusivo de SBOA ni de
presupuesto de iteraciones, sino de la heurística de construcción
(Nivel 2), que ninguna metaheurística puede reparar después. Ojo: no es
comparación en igualdad de presupuesto (1500 vs 150 iter) — falta correr
SBOA con el mismo presupuesto para saber si GWO realmente es mejor
algoritmo o solo tuvo más tiempo. Detalle completo en
[`fo_solucion_real_ingenieria_inversa.md`](./fo_solucion_real_ingenieria_inversa.md).

**Archivos**: ninguno modificado (análisis de resultados ya corridos en otro equipo).

---

### 1.21 Reintento del refuerzo de reserva de Bloque 7/8 (§1.13) tras el fix de holgura — probado, sigue sin resolver RJE.02, revertido a propósito (27-ago-2026)

Con la holgura real ya restaurada (§1.17) y RLD.02 ya resuelto (§1.16),
se volvió a probar EXACTAMENTE el mismo cambio de §1.13 (peso ×10 a
`reservado_colacion_est`/`riesgo_colacion_doc` + señal nueva
`agota_colacion_est`) para ver si esta vez sí ayudaba con RJE.02, ahora
que el motivo original del fracaso (cero holgura) ya no aplica. **Se
probó a propósito como experimento** — se aplicó, se midió, y se
revirtió por completo (no queda en el código; se restauró
`construccion.py` a su estado exacto anterior, verificado con `git diff`
en cero).

**Resultado (20 semillas, `colegio_real.json`, antes/después de aplicar
el refuerzo — ambos YA con los fixes de §1.16/§1.17)**:

| Métrica | Sin refuerzo (estado actual) | Con el refuerzo (probado y revertido) |
|---|---|---|
| RJE.02 (colación estudiantil) | 20/20 | 20/20 — **sin cambio** |
| Casos (curso,día) sin colación en 20 semillas | ~98 (mismo orden) | ~98 — prácticamente idéntico, semilla por semilla |
| RCP.01 (currícula sin ubicar) | 1/20 | 1/20 — **sin empeorar esta vez** |
| fitness promedio | 57.310 | 56.805 |

**Diferencia clave con el intento de §1.13**: esta vez el refuerzo NO
empeoró nada (antes había destrozado RCP.01, de 9/20 a 20/20) — confirma
que arreglar la holgura sí evitó el efecto secundario dañino. Pero
tampoco ayudó con RJE.02: semilla por semilla, casi los mismos casos
(curso,día) quedan sin colación posible, con o sin el refuerzo.

**Por qué no ayuda — conclusión de fondo**: reordenar preferencias ENTRE
candidatos disponibles no sirve cuando el problema real es que, para
cuando a un nodo le toca su turno, YA no queda ningún candidato en Bloque
7 NI en Bloque 8 sin son elegidos correctamente antes (otros nodos, sin
alternativa real ese día, ya los ocuparon). Dsatur no tiene manera de
"reservar" un bloque de antemano para un uso futuro — solo decide en el
momento, sin retroceder. Confirma lo que ya se sospechaba: hace falta o
(a) una reserva DURA explícita antes de empezar Dsatur (similar a cómo se
siembran Jefatura/Minor, pero reservando 1 de {Bloque7,Bloque8} por
curso/día que lo requiera antes de asignar cualquier cosa regular — con
el riesgo de que eso mismo vuelva a topar con docentes que solo pueden
dictar en ese bloque ese día), o (b) backtracking real en Nivel 2. No se
implementó ninguna de las dos — queda como el trabajo pendiente más claro
para seguir mejorando el solver.

**Archivos**: ninguno modificado (`construccion.py` restaurado a su
estado exacto anterior tras el experimento).

---

### 1.22 HALLAZGO MAYOR: RPE.04 (continuidad) estaba inerte y RPE.03 castigaba al horario real — recalibrados contra la parrilla del colegio (2-sep-2026)

**Origen**: observación del profesor guía — el solver compacta bien la
grilla del **docente** pero deja las clases del **curso** desparramadas.
No se refería a huecos genéricos sino a **continuidad**: Matemáticas o
Lenguaje en dos bloques seguidos, y los optativos / plan diferenciado
juntos y no repartidos ("4 horas que deberían haberse repartido 2 y 2").

La hipótesis inicial fue subirle el peso a RPE.04. **Era el palanca
equivocada**: el término al que se le iba a subir el peso valía siempre 0.

**Tres defectos, todos confirmados con datos**:

1. **`min_run_preferido` valía 1 → la mitad útil de RPE.04 era código
   muerto.** En `_penalizacion_rpe04` la condición es
   `if largo < instancia.min_run_preferido`. Con `min_run = 1` eso es
   **imposible**: toda corrida mide al menos 1. Solo quedaba viva la rama
   que castiga corridas demasiado LARGAS (`largo > max_run`). O sea RPE.04
   decía "no pongas más de 2 seguidos" y **nunca** "prefiero que estén
   juntos". Subir `PESO_RPE04_CONTINUIDAD` de 10 a 50 habría multiplicado
   un cero.

2. **Los nodos de franja quedaban fuera de la medición.** `_penalizacion_rpe04`
   filtraba `nodo.tipo != "regular"`, así que Optativa y Plan diferenciado
   nunca se revisaban — el solver podía desparramarlos sin costo alguno.
   (`_penalizacion_rpe02` y `_penalizacion_rpe03` tienen el mismo filtro;
   se dejaron como estaban, ver más abajo.)

3. **`dias_min_por_bloques` (RPE.03) prohibía justo lo que RPE.04 premia.**
   Exigía 2 días para asignaturas de 2 bloques y 3 días para las de 4.

**Evidencia — qué hace el colegio realmente** (parrilla real, hoja
`PARRILLA SEMANAL POR CURSO` del Excel v21):

| | corridas largo 1 | corridas largo 2 | bloques en corrida ≥2 |
|---|---|---|---|
| Regulares (88 asig., 248 bloques) | 42 | 103 | **83,1 %** |
| Franjas (20 asig., 88 bloques) | 2 | 43 | **97,7 %** |

Y por tamaño de carga:

| bloq/sem | días que exigía RPE.03 | días que usa el colegio | asignaturas reales que castigábamos |
|---|---|---|---|
| 2 | 2 | **44 de 48 en 1 día** (bloque doble) | 44/48 |
| 3 | 2 | 4 de 4 en 2 días | 0/4 |
| 4 | 3 | **19 de 20 en 2 días** (2+2) | 19/20 |
| 6 | 2 | 3 o 4 días | 0/4 |
| 7 | 2 | 4 días | 0/4 |

La fila de 4 bloques es literalmente el ejemplo del profesor. **Nuestra FO
castigaba 63 de las 88 asignaturas del horario real** — un horario hecho a
mano, aprobado y en uso — por hacer exactamente lo correcto.

**Validación decisiva** — puntaje que nuestra FO le da al horario real
(reconstruido con el método de §1.19):

| Configuración | RPE.03 | RPE.04 | asig. reales castigadas |
|---|---|---|---|
| **Antes** | **1575** | **0** | **63/88** |
| solo `dias` recalibrados | 0 | 0 | 0/88 |
| `min_run=2` + `dias` recalibrados | 0 | 420 | 0/88 |

El 420 residual es el piso irreducible correcto: las asignaturas de 1, 3 y
7 bloques obligan a dejar algún bloque suelto. Las franjas del colegio
suman 0 — están perfectamente apareadas.

**Cambios aplicados**:

- `instancia.py` (defaults) e `Instances/colegio_real.json`:
  `min_run_preferido: 1 → 2` y
  `dias_min_por_bloques: {2:2, 3:2, 4:3, 5:3} → {2:1, 3:2, 4:2, 5:3}`.
- `rpe.py`: `_penalizacion_rpe04` deja de filtrar `nodo.tipo != "regular"`.
- `io_instancias.py`: el ejemplo del docstring, para que no quede
  contradiciendo los defaults.
- **`PESO_RPE04_CONTINUIDAD` se dejó en 10 a propósito** — el problema no
  era el peso. Con el término ya vivo conviene medir una corrida real
  antes de tocarlo; si se sube ahora se estarían cambiando dos cosas a la
  vez y no se podría atribuir el efecto.

**Efecto medido** (20 semillas sobre `colegio_real.json`, decodificación
directa sin metaheurística):

| | Antes | Después |
|---|---|---|
| RPE.03 promedio | 502,5 | **10,0** |
| RPE.04 promedio | **8,0** (ruido) | **2422,5** (señal) |
| Continuidad regulares | 11,3 % | 11,3 % |
| Continuidad franjas | 17,7 % | 17,7 % |

**La continuidad no cambió, y tenía que ser así**: el decodificador
(Dsatur) no lee RPE en ningún momento — RPE solo *puntúa* soluciones, no
las construye. Sobre vectores aleatorios el resultado es idéntico por
definición. Lo que cambió es que ahora **existe un gradiente que la
metaheurística puede seguir**; antes RPE.04 era prácticamente constante y
la búsqueda no tenía cómo distinguir una solución continua de una
desparramada.

Que ese gradiente apunta a donde debe se verificó aparte: sobre 60
soluciones distintas, **correlación de −0,9928** entre el porcentaje real
de bloques en corrida ≥2 y la penalización RPE.04.

**Pendiente de comprobar con una corrida real de la MH**: cuánto de ese
gradiente se convierte efectivamente en mejor continuidad, y a qué costo
en Perm^Fis (es un trade-off genuino: aparear bloques puede alargar la
permanencia de algún docente). La referencia a alcanzar es 83,1 % /
97,7 %. RPE.05 sigue dominando la penalización blanda (≈11.172 vs ≈2.422),
así que si tras la corrida la continuidad sigue baja, **ahí sí** el paso
siguiente es subir `PESO_RPE04_CONTINUIDAD`.

**No se tocó** `_penalizacion_rpe02` ni `_penalizacion_rpe03` respecto a
las franjas. RPE.02 además está inerte por otra razón independiente:
`periodos_manana` está vacío en `colegio_real.json`, y la función retorna
0 en su primer guard. Queda anotado, no corregido — no formaba parte de la
observación del profesor.

**Archivos**: `instancia.py`, `nucleo/rpe.py`, `io/io_instancias.py`,
`Instances/colegio_real.json`, `tests/test_rpe04_continuidad.py` (nuevo,
11 tests; 3 de ellos fallan contra el código anterior — verificado).

---

### 1.23 PSO nunca actualizaba su memoria personal (`pBest`) — corregido (2-sep-2026)

**Contexto**: PSO, GWO y WOA se agregaron en el commit `a27135c` (Alan).
GWO y WOA no usan memoria personal; PSO sí.

**Bug**: `MetaheuristicAdapter._initialize_pso_state` inicializaba
`pBest = population.copy()`, pero `update_pbest` era un **stub** que
devolvía `mh_state` sin tocar nada — un resto de cuando SBOA era la única
MH registrada y ninguna necesitaba memoria personal (su docstring todavía
decía *"sin cambios: SBOA no usa pBest"*).

Consecuencia: el `pBest` de PSO quedaba **congelado en la población
inicial aleatoria durante toda la corrida**. Como el término cognitivo es
`c1 * r1 * (pBest - population)`, cada partícula terminaba siendo atraída
hacia su propio punto de partida al azar en vez de hacia su mejor posición
histórica. PSO quedaba degradado a "gBest + ruido" — habría rendido mal
por el bug, no por la dificultad del problema.

**Arreglo** (dos partes):

1. `metaheuristic_adapter.py`: `update_pbest` implementa la actualización
   real por minimización (`fitness < pBestScore`, partícula por partícula).
   Se mantiene como no-op para las MH sin memoria personal: para ellas
   `initialize_state` deja `pBest` en None y esa es la guarda.
2. `universal_solver.py`: se llama a `update_pbest` una vez tras evaluar
   la población inicial, para sembrar `pBestScore` (no puede sembrarse en
   `initialize_state`, ahí todavía no existe el fitness). Sin esa llamada
   la memoria personal recién tomaría valores después de la iteración 1 y
   se perdería lo mejor del arranque. La siembra copia también la posición,
   porque `evaluate_and_repair` pudo haberla modificado.

**Efecto medido** (esfera, dim=20, pob=30, 150 iter, 10 semillas — función
de prueba, no el dominio de horarios; el bug estaba en el adapter):

| | media del mejor fitness |
|---|---|
| Con el stub anterior | 2,03e+01 |
| Con `pBest` arreglado | **8,88e-05** |

10 de 10 semillas mejores. Con el bug PSO se estancaba cerca de 20 (no
convergía); arreglado llega a ~1e-4.

**Archivos**: `solver/metaheuristic_adapter.py`,
`solver/universal_solver.py`, `tests/test_pso_pbest.py` (nuevo, 7 tests;
5 fallan contra el stub anterior — verificado).

**Anotado, no corregido**: SBOA llama a `fo()` dos veces por individuo
dentro de su iteración, y GWO/WOA/PSO no la llaman nunca. Con población
40, SBOA gasta ~120 evaluaciones por iteración contra ~40 de las demás:
**a igualdad de iteraciones SBOA usa ~3x más presupuesto**. No es un bug
—que cada MH consuma evaluaciones distintas es normal— pero conviene
declararlo al comparar resultados, o usar `modo_terminacion: "fe"` con
`max_fe`, que el framework ya soporta. Nota menor: GWO indexa
`sorted_indices[0..2]` sin validar, así que falla de forma críptica si
`poblacion < 3`.


### 1.24 Regla de bloques dobles + colación estudiantil dura en construcción (24-sep-2026)

**Origen**: reunión con el profesor guía. Las asignaturas deben ir en
bloques dobles seguidos (regla del colegio), buscando una grilla viable
para los estudiantes, no solo un buen fitness. Registro resumido en
`adaptaciones_al_modelo.md` A-17 (pares) y A-18 (colación).

**Definiciones acordadas con el usuario**:

- En pares: todas las asignaturas regulares salvo Consejo, más Optativa y
  Plan diferenciado. Minor ya viene fijo en pares (Jueves B9-B10 en 1°
  medio, Viernes B5-B6 en 2° medio).
- $n$ bloques = ⌊n/2⌋ dobles + 1 suelto si $n$ es impar, cada unidad en un
  día distinto.
- Un doble no cruza un recreo ni la colación.
- Ninguna asignatura con 2 bloques no seguidos, ni 3, el mismo día.
- Comodines (pueden partirse en dos sueltos): Religión, Filosofía y
  Tecnología.

**Por qué hacen falta comodines** (conteo, antes de programar): los 8
cursos tienen demanda 42 = tope. De Lunes a Jueves son 9 bloques por día,
un número impar, así que cada día necesita al menos 1 suelto: ≥4 por
semana. Con todo en pares, cada curso tendría solo 2 (Consejo + el suelto
de Matemáticas 7 en 1°/2°, o Consejo + el de Inglés 3 en 3°/4°). El
colegio lo resuelve igual: parte Religión en 3 cursos, Filosofía en 1 e
Inglés/Lenguaje en 2°A y 2°B.

**Contraste con la parrilla real** (hoja `PARRILLA SEMANAL POR CURSO`,
8 cursos de Media): ningún doble cruza un recreo; las asignaturas
"importantes" cumplen el patrón en 35 de 40 casos; Optativa, Plan
diferenciado y Minor en el 100%. El colegio rompe la regla en 7 casos: 5
asignaturas partidas por la colación (bloques 7 y 9, o 6 y 8, el mismo día)
y 2 con 3 bloques el mismo día (Matemáticas 3°B y Lenguaje 4°B, lunes).

**Implementación** (`nucleo/construccion.py`):

1. `Nodo.unidades` (plan de dobles/sueltos) y `_ubicar_por_unidades`:
   Dsatur ubica una unidad completa a la vez, en un día que el nodo aún no
   usa. Los nodos sin `unidades` (instancias sin la regla) se ubican bloque
   a bloque, como antes.
2. `_candidatos_unidad`: un doble = un par de `pares_consecutivos()` con
   ambos bloques válidos, sin exceder el tope diario y sin sellar la
   colación.
3. `_sueltos_forzados` / `_sueltos_desperdiciados`: entre los candidatos
   válidos se prefieren los que no obligan a sueltos extra. Ej.: un suelto
   en Bloque 1 deja el Bloque 2 aislado, y ese día pasa a necesitar 2
   sueltos más en vez de 1.
4. `_clave_orden`: con la regla activa, Dsatur ubica primero las franjas,
   después las asignaturas con más unidades y al final los comodines.
5. `_reparar_swap`: mueve unidades completas de un vecino (nunca separa un
   doble), prueba hasta `MAX_ALTERNATIVAS_SWAP` = 8 ubicaciones
   alternativas entre **todas** las válidas y revierte las que no ayudan.
6. Respaldo: si un doble no cabe, se parte en dos sueltos en días
   distintos (`dobles_partidos`), con `PENALIZACION_PAR_PARTIDO` = 1.000
   solo para los no comodín (`objetivo.py`). No afecta la factibilidad.
7. RJE.02 dura (`_sella_colacion_est`): nunca se ocupan todos los
   períodos de colación de un curso en un día que la requiere. Aplica a
   todas las instancias (los 400 tests anteriores siguen pasando).

**Resultados** (20 semillas, vectores aleatorios sobre `colegio_real`,
sin metaheurística):

| | Antes | Solo A-18 | A-17 + A-18 |
|---|---|---|---|
| Factibles | 0/20 | 7/20 | 0/20 |
| RJE.02 (semillas con falla) | 20/20 | **0/20** | **0/20** |
| RLD.03 (semillas con falla) | 12/20 | 12/20 | 20/20 |
| Bloques sin ubicar (total) | 1 | 3 | 76 |
| Dobles partidos no comodín / comodín | — | — | 13 / 160 |
| Bloques en dobles | 6,1% | 5,3% | **89,1%** |
| Casos que rompen la regla (2 no seguidos o 3 el mismo día) | 976 | 982 | **0** |
| Perm^Fis medio | 33.328 | 33.676 | **28.344** |
| Tiempo por decodificación | 124 ms | 149 ms | 197 ms |

Lectura:

- **Continuidad resuelta**: de 6% a 89% de bloques en dobles, sin ningún
  caso que rompa la regla, y además con **menos** permanencia docente
  (Perm^Fis −15%), porque los dobles compactan también el día del
  profesor.
- **160 comodines partidos = 8 por semilla = 1 por curso**: exactamente el
  mínimo que exige el conteo de arriba.
- **Lo que empeoró**: ~3,8 bloques sin ubicar por semilla y RLD.03 en todas
  las semillas. Con vectores aleatorios no hay optimización; hay que ver
  qué logra la metaheurística. Sobre RLD.03, el horario real también la
  incumple con 8 docentes (ver P-07 en `adaptaciones_al_modelo.md`).
- El decodificador es ~60% más lento, así que una corrida de SBOA de
  150×40 que tomaba ~36 min tomaría ~1 h.

**Variantes descartadas** (10 semillas, bloques sin ubicar / dobles
partidos no comodín): ordenar solo por saturación, 48/63; más unidades
primero, 40/43; comodines al final, 48/9; comodines al final + unidades,
49/13. Priorizar el nivel de colación docente antes que los sueltos no
cambió RLD.03 (47 vs 50 casos).

**Nota**: `convertir_excel_fases.py` no escribe los parámetros nuevos (igual
que `min_run_preferido` en §1.22): se agregaron a mano en
`colegio_real.json`. Si se regenera la instancia desde el Excel, hay que
volver a ponerlos.

**Archivos**: `instancia.py`, `io/io_instancias.py`,
`nucleo/construccion.py`, `nucleo/objetivo.py`,
`Instances/colegio_real.json`, `tests/test_bloques_dobles.py` (nuevo, 25
tests). Suite: 425 pasan.


### 1.25 RLD.03 — colación docente obligatoria solo si sigue trabajando después de Bloque 7/8 (24-sep-2026)

**Hallazgo**: tras §1.24, RLD.03 pasó a fallar en 20/20 semillas. De las
98 fallas en 20 semillas:

| Caso | Fallas |
|---|---|
| Hace B1–B6 seguidos (305 min) y se va a las 13:00; B7/B8 libres pero fuera de su jornada | 90 (92%) |
| B7 y B8 con clase: falla real | 5 |
| Otros | 3 |

El código exigía la colación en Bloque 7/8 **dentro** de la jornada del
docente (entre su primer y su último bloque activo). A quien termina en B6
le exigía colación en una jornada que ya había terminado. 305 min supera
Θ = 300 por solo 5 minutos. Los dobles de §1.24 lo destaparon porque dejan
la mañana compacta; antes, los huecos cortaban la racha. El horario real
del colegio cae en lo mismo: 4 de sus 9 casos sin colación
(`fo_solucion_real_ingenieria_inversa.md`) son viernes, día que termina en
B6.

**Corrección de una lectura anterior**: en §1.11 se anotó que la regla del
profesor ("si tienen clases antes y después de un bloque específico, se
les asigna colación") era "el mismo criterio" que el código. No lo era: el
código no miraba si había clases **después**.

**Decisión del usuario**: la colación le corresponde igual, pero solo es
obligatoria si el docente sigue trabajando después de Bloque 7/8; si sale
antes, se marca como colación opcional.

**Implementación**:
- `completar._estado_colacion_docente` → "no" / "obligatoria" / "opcional".
  Obligatoria = racha ≥ Θ y último bloque activo después de
  `max(periodos_colacion_doc)`. Opcional = racha ≥ Θ, pero la jornada
  termina antes o durante la ventana; se marca en el primer bloque libre de
  la ventana, en `GrupoB.colacion_docente_opcional`.
- `_colacion_requerida_y_candidato` se mantiene como envoltorio (solo
  obligatoria).
- La colación opcional solo se muestra ("Colación (opcional)" en
  `vistas.py` y `exportar_excel.py`): no entra a Perm^Fis, jornada ni
  RPE.05.
- `construccion._sellaria_racha_sin_colacion`: un tramo que termina antes
  de la ventana ya no es riesgo.

**Resultado** (20 semillas, vectores aleatorios, con §1.24):

| | Antes | Después |
|---|---|---|
| Semillas con RLD.03 incumplida | 20/20 | **5/20** |
| Casos RLD.03 incumplida | 98 | **5** |
| Colaciones obligatorias asignadas | — | 28 |
| Colaciones opcionales marcadas | — | 93 |
| Fitness medio | 79.110 | 69.810 |
| Perm^Fis medio / bloques sin ubicar | 28.344 / 76 | 28.344 / 76 (sin cambio) |

Ahora el único obstáculo grande para la factibilidad son los bloques sin
ubicar de la regla de pares (~3,8 por semilla, en las 20 semillas).

**Archivos**: `nucleo/completar.py`, `nucleo/construccion.py`,
`io/vistas.py`, `io/exportar_excel.py`, `nucleo/auditoria.py`,
`tests/test_rld03_colacion_docente.py` (7 tests nuevos; 3 existentes
pasados a una ventana a mitad del día). Suite: 432 pasan.


### 1.26 Primera corrida de SBOA con la regla de pares (experimento #2) y filtro de días disponibles en Nivel 1 (24-sep-2026)

**Experimento #2** (SBOA, 150 iter × 40 pob, 52 min, 18.040 evaluaciones):
fitness 37.780 = Perm^Fis **26.195** (la mejor de SBOA hasta ahora; la
corrida previa tuvo 26.830 y el horario real 27.360) + 10.000 (1 bloque
sin ubicar) + 1.585 blando. Colaciones, jornada y dobles partidos no
comodín: todo en 0. **Faltó un solo bloque para ser factible.**

**Causa del bloque faltante**: Nivel 1 le asignó Matemáticas de 2°A
(7 bloques = 2+2+2+1, 4 días distintos) a Andrés Hernández, disponible solo
Lunes, Martes y Jueves. Con él es imposible ubicar el suelto en cualquier
vector. En el horario real la dicta Daniella Contreras (5 días).

**Estancamiento**: el mejor apareció en la iteración ~30 y no mejoró en
las 120 siguientes. Al final la población colapsó por completo
(desviación, diversidad y entropía = 0: los 40 individuos idénticos).
Causas probables: SBOA explota mucho alrededor del mejor, el decodificador
tiene mesetas (muchos vectores dan el mismo horario) y la trampa de arriba
(cambiar de docente exige mover bastante la parte del vector de Nivel 1).

**Corrección** (`construccion.asignar_docentes`): antes del filtro de
RLD.02 se descarta a los candidatos con menos días con disponibilidad que
unidades tiene la carga (las asignaturas fuera de la lista, como sueltos,
necesitan un día por bloque). Tiene salida de escape si nadie cumple.
Hoy solo afecta a Andrés Hernández en Matemáticas de 1°/2° medio.

**Efecto** (20 semillas, vectores aleatorios): bloques sin ubicar 76 → 69;
semillas con RLD.03 5 → 2; dobles partidos no comodín 13 → 23; fitness
medio 69.810 → 66.908. El vector del experimento #2, decodificado de
nuevo, empeora (3 bloques sin ubicar) porque estaba ajustado a la
asignación anterior: para medir el efecto real hace falta una corrida
nueva.

**Pendiente si vuelve a estancarse**: más de una semilla
(`num_experimentos`), probar GWO/PSO, o un reinicio parcial de la
población cuando la diversidad se acerque a 0.

**Archivos**: `nucleo/construccion.py`, `tests/test_bloques_dobles.py`
(`TestAsignacionRespetaDiasDisponibles`, 3 tests). Suite: 435 pasan.

---

## 2. Investigado y dejado tal como está (con razón concreta)

### 2.1 (resuelta — ver §1.6) RLD.06 (recreo mínimo semanal)

Ver §1.6 más abajo. El diagnóstico original en esta sección (que forzar
dura la fórmula proporcional era inviable — depende de la topología del
horario construido, no de un dato) sigue siendo correcto como análisis; lo
que cambió es la decisión de equipo sobre qué gobierna realmente el
cumplimiento de RLD.06.

<!-- Investigación original (agosto 2026), dejada para contexto histórico -->

#### Investigación original

El documento la lista "Tipo: Dura", pero a diferencia de RLD.02, **acá "n"
no ayuda en nada**: RLD.06 compara `T_R` (recreo REALMENTE acreditado —
ver RLD.04) contra un mínimo proporcional a lo lectivo, y `T_R` depende
exclusivamente de que el horario del docente quede pegado a un recreo
"intermedio" (activo antes Y después). Un docente de carga liviana cuyos
1-2 bloques no caigan junto a un recreo saca `T_R=0` sin importar cuántas
horas no lectivas administrativas tenga — no hay ningún dato de entrada
que arregle esto, es la **topología del horario construido**, no un dato
faltante.

Se probó forzarla dura: sobre `colegio_real.json`, la mayoría de los
docentes de carga liviana (las franjas Optativa/Electiva/Diferenciado
tienen 20 de esas) quedarían con `T_R=0` según cómo caiga su horario en
cada vector — volviendo la instancia prácticamente infactible siempre, sin
que la metaheurística pueda hacer nada al respecto (el requisito no
depende del vector de prioridades, depende de decisiones internas de
`colorear_dsatur` que hoy no consideran esto para nada).

**Sugerencia concreta**: la restricción se podría hacer dura de verdad si
`construccion.colorear_dsatur`/`_elegir_color` empezaran a **preferir**
activamente, entre candidatos empatados, el bloque que deja al docente
pegado a un recreo — igual que ya hace con la compactación
(`_elegir_color` ya ordena por distancia a bloques ocupados; agregar
"distancia a un recreo" como criterio secundario sería el mismo patrón).
Es un cambio de la heurística de construcción, no de datos — requiere
diseño y pruebas propias, por eso queda como sugerencia y no como cambio
directo.

### 2.2 (resuelta — ver §1.11) RCP.02 (carga semanal total + horas de libre disposición)

Ver §1.11 más arriba: la reunión con el profesor guía (25-ago-2026) trajo
las bases curriculares oficiales y la propia reconciliación del colegio
(`Anál CargaCol vs BasesCurr`, Delta=0 en los 8 cursos de Enseñanza Media),
que cierran esto sin necesidad de ningún mecanismo nuevo. La hipótesis de
la columna "Bloques habilitados para clases" (más abajo) quedó descartada
como innecesaria para este cierre — se deja el resto de esta sección para
contexto histórico de la investigación original.

<!-- Investigación original (agosto 2026), dejada para contexto histórico -->

Confirmado en su momento: seguía sin implementarse (coincide con lo ya
documentado en `solverImplementacion.md` §5.3).

**Actualización (post §1.5)**: parte de lo que motivó investigar esta
restricción era un sobrecupo aparente de 46 vs. 42 bloques/semana en
1°/2° medio. Ese sobrecupo **ya no existe** — era enteramente producto de
las 6 ofertas "Electiva"/"Minor" fuera de alcance descritas en §1.5, no de
un concepto de "libre disposición" no modelado. Con esas ofertas excluidas,
1°/2° medio calza **exacto** (42=42) sin necesidad de ningún campo nuevo.
El hallazgo de la columna "Bloques habilitados para clases" (más abajo)
sigue siendo real y sigue sin usarse, pero ya no es urgente para 1°/2°
medio — el candidato que queda para investigar es si 3°/4° medio (donde
`demanda_franjas` sí excede el tope, por la mecánica de
`grupo_simultaneidad` de Plan Diferenciado: el curso "pide" la suma de
todos los G1/G2/G3 aunque el estudiante solo cursa uno de cada grupo)
necesita esa columna para su propia versión de RCP.02.

**Hallazgo nuevo en el dato original**: la hoja "Organización del curso
por día" trae DOS columnas que hoy se leen como si fueran la misma cosa:

| Nivel | Día | Bloques habilitados para clases | Máximo de bloques de clases |
|---|---|---|---|
| 1° medio | Lunes | `1,2,3,4,5,6,7,8,9,10` (10 físicos) | **9** |
| 1° medio | Viernes | `1,2,3,4,5,6` (6 físicos) | 6 |

`convertir_excel_fases.py` solo usa "Máximo de bloques de clases" (el tope
real que ya se respeta, RJE.01). La columna "Bloques habilitados para
clases" — el total de bloques FÍSICAMENTE disponibles ese día — se lee y
se descarta. La diferencia (10-9=1 bloque/día, Lunes a Jueves; 0 el
Viernes) es, con altísima probabilidad, exactamente la "hora de libre
disposición" que RCP.02 necesita: 4 bloques/semana × 45 min = 180
min/semana por curso, reservados de antemano, que el solver nunca debería
intentar llenar con clase/franja.

**Por qué no se implementó ya**: RCP.02 exige una igualdad exacta contra
`L_{c,r}^{Tot}` (carga semanal total declarada), y no hay ningún campo en
el dato de origen que dé ese número de forma independiente y explícita —
se podría DERIVAR (`L_Tot = habilitados - libre_disposición` o similar),
pero eso es una decisión de modelado, no una lectura directa de dato.
Implementarlo mal (una equivalencia inventada) sería peor que no
implementarlo.

**Sugerencia concreta**:
1. Agregar un campo a `Curso` (ej. `bloques_habilitados_dia: Dict[str,int]`)
   y poblarlo desde "Bloques habilitados para clases" — dato real, barato,
   sin ambigüedad.
2. Definir con el equipo qué exactamente debe verificar RCP.02 con ese
   dato: ¿un chequeo de que `demanda_regular + demanda_franjas +
   libre_disposición == bloques_habilitados`? ¿Solo que no lo exceda? Eso
   requiere decidir semántica, no solo código.
3. Una vez definida, implementarla como condición en
   `chequeo_factibilidad_necesaria` (dato agregado, no depende de la
   construcción) y opcionalmente en `auditoria.py`.

### 2.3 RLE.08 — el mecanismo "Jefatura (Bloque 0)" no está en el documento de restricciones

El documento crudo de Notion define RLE.08 **únicamente** sobre la
asignatura literal "Orientación". El código implementa ESE mecanismo tal
cual (`ASIGNATURA_ORIENTACION` en `construccion.asignar_docentes`), pero
además agrega un segundo mecanismo completo (`_asignaciones_jefatura`,
determinístico, Bloque 0) inferido revisando el Excel real — no existe
"Orientación" en los datos reales, pero sí "Jefatura" con Observación "Hora
de curso con profesor(a) jefe(a)", que cumple el mismo rol normativo
(MINEDUC 2018/2021, Decretos 1264/2016 y 876/2019 — ya citados en el
propio RLE.08 del documento como fundamento legal).

**No se propone revertir esto** — sin él, `colegio_real.json` (que no
tiene "Orientación") quedaría sin ningún mecanismo de RLE.08 funcionando.
Queda anotado acá únicamente para que quede explícito: esta parte del
código es una **extensión razonada del equipo**, no una traducción directa
del texto de restricciones que se usó para esta revisión. Si el documento
fuente completo (fuera de este extracto) sí define "Jefatura"/Bloque 0 en
alguna otra sección (conjuntos/parámetros), valdría la pena confirmarlo
para cerrar la duda.

**Actualización (reunión 25-ago-2026)**: el profesor guía confirmó
verbalmente el mismo mecanismo — "Jefatura u otras funciones
administrativas se recomendó tratarlas como 'bloque 0' y considerarlas
dentro de la jornada no lectiva/permanencia del profesor" — exactamente lo
que ya implementamos. No es la cita del documento formal que se pedía acá,
pero es una confirmación directa del autor del modelo; se deja la duda
original igual, por si en algún momento vale la pena tener también la
referencia escrita.

### 2.4 RLE.06 no se aplica formalmente a recreo (B) ni a colación docente (Col^Doc)

El documento pide `B_{d,s,p} ≤ Disp` y `Col^Doc_{d,s,p} ≤ Disp` como
cortes redundantes. `es_intermedio()` y la búsqueda de colación no
consultan `docente.disponible()`. **No se tocó** porque, revisando el dato
real, la disponibilidad declarada solo describe bloques de clase — no
existe un concepto de "disponible para recreo" o "disponible para
colación" en ningún lado del Excel, así que agregar el chequeo no tendría
ningún dato real contra el cual fallar (sería una validación
permanentemente vacía). Se deja como nota de bajo riesgo, no como
sugerencia activa.

**Actualización (reunión 25-ago-2026)**: consistente con no perseguir este
dato — la recomendación explícita fue que la colación "en la planilla se
puede dejar en blanco y no computarla como restricción fuerte". Refuerza
la decisión de no pedir este dato al colegio.

### 2.5 Hoja "Colación docente" (84 filas) — dato real sin usar, decisión de diseño pendiente

Se encontró una hoja completa, no leída por el conversor:

```
Colación docente: ['Docente', 'Día', 'Duración colación (min)', 'Observaciones']
```

84 filas — ej. "Alonso Tapia, Lunes, 45 min". Es tentador usarla para
reemplazar la detección de RLD.03 (dejaría de depender de que el horario
construido efectivamente forme una racha ≥300 min). **No se usó** porque
el documento crudo define `ReqCol_{d,s}^{Doc}` como variable **endógena**
(derivada del horario que arma el solver, no un dato fijo de entrada) — 
usar esta hoja como entrada fija cambiaría la semántica del modelo, no
sería "tal cual el documento".

**Sugerencia concreta**: usarla como **validación cruzada**, no como
reemplazo — después de correr un experimento, comparar
`grupo_b.colacion_docente ∪ docentes_sin_colacion_posible` (lo que el
solver determinó que hace falta) contra esta hoja (lo que el colegio
declara que pasa hoy) y avisar si difieren mucho. Buen candidato para un
script de diagnóstico nuevo, no para tocar el pipeline central.

### 2.6 Código muerto en `construccion._sellaria_racha_sin_colacion` (cosmético, sin efecto en el comportamiento)

Al investigar el bug de 1.1 se encontró que el cálculo de `hay_hueco`
dentro de `_sellaria_racha_sin_colacion` (usado por la PREVENCIÓN en
Nivel 2) tiene la misma estructura lógica que el bug corregido — `tramo`
ahí también está restringido a períodos ya ocupados por construcción, así
que `hay_hueco` es matemáticamente siempre `False` cuando se llega a
evaluarlo. La función igual se comporta bien (se reduce, en la práctica, a
"riesgoso si la duración ≥ Θ", que es una heurística de prevención válida
por sí sola) — **no cambia ningún resultado**, solo hay código que calcula
algo que nunca importa. Se deja sin tocar por ahora (bajo riesgo de romper
la heurística de prevención, ya validada con 60 semillas) — cambiarlo es
una limpieza de código, no una corrección de comportamiento.

### 2.7 Compactación real de un docente a través de distintas asignaturas/cursos — PENDIENTE, sin implementar (22-ago-2026)

**Encontrado** (caso real: Juana Gómez con clases en Bloque 1, 5 y 9 el
mismo día, con "Libre" real entre medio): ni RPE.04 ni `_elegir_color`
garantizan que las clases de un MISMO docente en asignaturas/cursos
DISTINTOS queden compactas:

- `_penalizacion_rpe04` (`rpe.py`) opera por **nodo** (una carga = un
  curso+asignatura) — evalúa si "Matemáticas en 1MA" queda en bloques
  seguidos, pero no sabe nada de las otras cargas del mismo docente ese
  día.
- `_elegir_color` (`construccion.py`) sí calcula una puntuación de
  compactación (distancia a bloques ya ocupados del docente ese día), pero
  solo la usa para **ordenar** candidatos — la elección real depende del
  valor de prioridad del vector en esa posición, que puede seleccionar el
  candidato **menos** compacto de la lista ordenada.

Lo único que empuja hacia compactación real es `Perm_Fis` en el fitness —
una señal agregada y global, no dirigida. **Decisión del usuario: dejarlo
pendiente por ahora**, sin tocar código. Posible camino a futuro (no
decidido): que `_elegir_color` fuerce el candidato más compacto entre
empates, en vez de dejarlo a la prioridad — simétrico al mismo cambio que
ya se consideró para RLD.06 antes de decidir que ese caso se resolvía por
otra vía.

---

## 3. Cómo verificar todo esto

```bash
cd src
python -m pytest ../tests/ -q                                    # 299 tests, todos deberían pasar
python -m problem.horarios_escolares.convertir_excel_fases       # regenera colegio_real.json con los fixes
python -m problem.horarios_escolares.auditar_resultado --instancia colegio_real   # sobre un experimento ya corrido
```

## 4. Resumen de archivos tocados

| Archivo | Qué cambió |
|---|---|
| `src/problem/horarios_escolares/nucleo/completar.py` | Fix RLD.03 |
| `src/problem/horarios_escolares/instancia.py` | Campos nuevos: `OfertaNoRegular.habilitados`, `Docente.horas_no_lectivas_semanales_min`; datos de `instancia_ejemplo()` actualizados |
| `src/problem/horarios_escolares/io/io_instancias.py` | Serialización de los 2 campos nuevos |
| `src/problem/horarios_escolares/nucleo/decoder.py` | Chequeos pre-vuelo nuevos: RLE.07 sobre franjas, RLE.05 sobre `periodos_colacion_est/doc` |
| `src/problem/horarios_escolares/convertir_excel_fases.py` | Lee Habilitaciones para franjas + "Total horas equivalentes"; traduce "Bloque N" a `orden` real (RJE.02, §1.4); excluye ofertas no regulares fuera del alcance de nivel que fija RCP.03-05 (§1.5) |
| `src/problem/horarios_escolares/nucleo/jornada_laboral.py` | RLD.02 dura (techo contractual); RLD.06 sigue blanda |
| `src/problem/horarios_escolares/nucleo/auditoria.py` | Texto de descripción actualizado (RLD.02 ya no dice "preferencia") |
| `src/problem/horarios_escolares/Instances/colegio_real.json` | Regenerado con todos los fixes |
| `tests/test_rld03_colacion_docente.py` | Tests nuevos para el fix de RLD.03 |
| `tests/test_auditoria.py` | Test de RLD.02 actualizado (inyección directa en vez de depender de una semilla) |
| `tests/test_chequeo_periodos_colacion.py` | Tests nuevos para el chequeo RLE.05 (§1.4) |
| `src/problem/horarios_escolares/nucleo/jornada_laboral.py` | RLD.06 resuelta (§1.6): pasa a dura/garantizada, función nueva `detalle_recreo_legal()` informativa |
| `src/problem/horarios_escolares/nucleo/objetivo.py` | `Diagnostico.detalle_recreo_legal` nuevo |
| `src/problem/horarios_escolares/nucleo/auditoria.py` | Hallazgo RLD.06 reconstruido aparte del loop genérico (§1.6) |
| `tests/test_rld06_recreo_informativo.py` | Tests nuevos para RLD.06 (§1.6, archivo nuevo) |
| `src/problem/horarios_escolares/convertir_excel_fases.py` | Captura la Observación "colación" de Periodos → `periodos_colacion_doc` real (§1.7) |
| `src/problem/horarios_escolares/nucleo/completar.py` | `_colacion_requerida_y_candidato` con fallback (Bloque 7/8 preferido, no exclusivo) (§1.7) |
| `tests/test_rld03_colacion_docente.py` | 3 tests nuevos: `TestPeriodosColacionDocEsPreferidoNoExclusivo` (§1.7); 4 tests existentes reescritos con escenarios de racha genuinamente continua (§1.9) |
