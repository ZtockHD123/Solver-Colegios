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

## 2. Investigado y dejado tal como está (con razón concreta)

### 2.1 RLD.06 (recreo mínimo semanal) — sigue blanda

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

### 2.2 RCP.02 (carga semanal total + horas de libre disposición) — no implementada, pero hay dato real sin usar

Confirmado: sigue sin implementarse (coincide con lo ya documentado en
`solverImplementacion.md` §5.3).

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

---

## 3. Cómo verificar todo esto

```bash
cd src
python -m pytest ../tests/ -q                                    # 289 tests, todos deberían pasar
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
