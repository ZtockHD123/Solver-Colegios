# Auditoría exhaustiva: documento de restricciones vs. implementación

**Fecha**: 22 de agosto de 2026. **Alcance**: las 31 familias de restricciones
(`Documentacion_Proyecto.md` §5.5, Parte II) contra el código actual en
`src/problem/horarios_escolares/`, restricción por restricción y variable
por variable. **No reemplaza** a `sugerencias_y_cambios.md` (historial de
cambios con evidencia antes/después) ni a `mapa_restricciones.md` (vista
rápida visual) — este documento es el más detallado y exhaustivo de los
tres, pensado para verificar, símbolo a símbolo, qué tan fiel es el código
al modelo algebraico completo.

## 0. Metodología

Para cada restricción se registra:
1. **Formulación formal** — resumen de las variables y la(s) ecuación(es) que trae `Documentacion_Proyecto.md` §5.5.
2. **Mecanismo real** — qué archivo/función implementa esto hoy, y cómo.
3. **Veredicto**:
   - ✅ **Igual al documento** — la lógica que exige el documento se cumple, aunque el mecanismo concreto no use las mismas variables auxiliares (ver nota arquitectónica §2).
   - ⚠️ **Adaptada** — se cumple el efecto pretendido, pero con una decisión de diseño distinta a la formulación MILP original, o extendiendo el alcance del documento con una decisión de equipo documentada.
   - 🔴 **No implementada / con brecha real** — falta código, o el mecanismo actual no logra el efecto que exige el documento.

Este documento fue armado releyendo completo `Documentacion_Proyecto.md`
§5.1-5.5 (conjuntos, parámetros, variables, función objetivo y las 31
restricciones formales) y cruzándolo con el código tal como está hoy
(22-ago-2026, después de la corrección de RLD.03 §1.9 y RLD.06 §1.6 de
`sugerencias_y_cambios.md`). 299 tests pasan sobre este estado.

---

## 1. Resumen ejecutivo

| Código | Tipo (documento) | Veredicto | En una frase |
|---|:---:|:---:|---|
| RLE.01 | Dura | ✅ | Garantizado por construcción (grafo de conflictos) |
| RLE.02 | Dura | ✅ | Igual mecanismo que RLE.01, generalizado a franjas |
| RLE.03 | Dura | ✅* | La grilla ES $v$/$Y$ — no hay variable separada que pueda desincronizarse |
| RLE.04 | Dura | ✅* | La grilla ES $u$ — mismo argumento que RLE.03 |
| RLE.05 | Dura | ✅* | El documento mismo la declara redundante si los dominios ya son válidos — y lo son |
| RLE.06 | Dura | ⚠️ | Se aplica a clases; NO a recreo/colación docente (sin dato real que verificar) |
| RLE.07 | Dura | ✅ | Validada en regulares (construcción) y en franjas (chequeo pre-vuelo) |
| RLE.08 | Dura | ⚠️ | El mecanismo real ("Jefatura"/Bloque 0) es una extensión del equipo, no está en el extracto del documento |
| RLE.09 | Dura | ✅* | $Y$ = "algo activo en `ocupacion_docente`" por construcción, no por restricción aparte |
| RLE.10 | Dura | ✅* | Una grilla por (docente,día,orden) — no puede haber 2 actividades a la vez |
| RLE.11 | Dura | ✅ | `asignar_docentes` fija UN docente por carga antes de construir el horario |
| RCP.01 | Dura | ✅ | `bloques_sin_ubicar` bloquea `factible` si falta algo |
| RCP.02 | Dura | 🔴 | No hay concepto de $L_{c,r}^{Tot}$ ni de libre disposición explícita — dejado aparte a pedido del usuario |
| RCP.03 | Dura | ✅ | `construir_nodos_franja` agrupa por `grupo_simultaneidad` |
| RCP.04 | Dura | ✅ | Mismo mecanismo, filtrado por modalidad + validado contra el alcance de nivel que exige RCP.04 |
| RCP.05 | Dura | ✅ | Mismo mecanismo, separa G1/G2/G3 correctamente |
| RJE.01 | Dura | ✅ | `max_bloques_dia` (ahora ligado a la capacidad física real) tope duro en construcción |
| RJE.02 | Dura | ✅ | Corregido 22-ago (bug de numeración Bloque N vs. orden real) |
| RJE.03 | Dura | ✅* | El documento la declara redundante con RLE.05 — cumple por diseño (nunca se coloca clase en recreo) |
| RLD.01 | Dura | ✅ | `J_FxDoc ≤ min(contractual, legal)` |
| RLD.02 | Dura | ✅ | Corregida a dura (agosto 2026): compara contra el techo contractual, no lo agendado |
| RLD.03 | Dura | ✅ | Corregida 22-ago: rachas genuinamente continuas (no el span completo del día) |
| RLD.04 | Dura | ✅ | `es_intermedio()` — garantizado por construcción |
| RLD.05 | Dura | ✅ | `Span` diario contra `max_permanencia_diaria_min` |
| RLD.06 | Dura | ✅** | Resuelta 22-ago por decisión de equipo: la gobierna el horario fijo del colegio (mismo mecanismo que RLD.04), no la fórmula proporcional — la fórmula se conserva solo informativa |
| RLD.07 | Dura | ✅* | `Span`/huecos se derivan directo de `bloques_asignados`, sin variables $f,\ell,Pre,Post$ separadas |
| RPE.01 | Blanda | ⚠️ | Teóricamente "gratis" (argumento válido), pero sin término explícito — y hay evidencia real de que la compactación entre asignaturas distintas de un mismo docente no siempre se logra en la práctica |
| RPE.02 | Blanda | ✅ | `_penalizacion_rpe02` |
| RPE.03 | Blanda | ✅ | `_penalizacion_rpe03` |
| RPE.04 | Blanda | ✅ | `_penalizacion_rpe04` (opera por nodo/asignatura, tal como exige el documento) |
| RPE.05 | Blanda | ✅ | `_penalizacion_rpe05` |

\* Estas 8 (✅\*) son casos donde el documento mismo advierte que la restricción es una "redundancia de implementación" si las variables se crean solo sobre dominios válidos (nota técnica final de §5.5.5) — acá se cumplen exactamente así, por eso ✅ y no ⚠️: no falta nada, el documento anticipa este camino como válido.

\*\* RLD.06 no es igual a la fórmula original del documento — es una decisión de equipo posterior que reemplaza esa fórmula por un criterio distinto (ver §7.6). Se marca ✅ porque cumple el objetivo normativo de fondo (recreo real garantizado), no porque reproduzca la ecuación exacta del documento.

**Conteo**: 27 ✅ (16 fieles a la ecuación + 8 redundancias-de-implementación válidas + RLD.06 con criterio reemplazado), 3 ⚠️ (RLE.06, RLE.08, RPE.01), 1 🔴 (RCP.02, dejada aparte).

---

## 2. Nota arquitectónica: por qué no existen $x^{Opt}$, $x^{Elect}$, $x^{Dif}$, $U^{Opt}$, $U^{Elect}$, $U^{Dif}$, $\Pi^{Opt}$, $\Pi^{Elect}$, $\Pi^{Dif}$, $K^{Elect}$, $K^{Dif}$, $\chi$, $\zeta$, $\xi$ por separado

El documento formal define **tres familias paralelas completas** de
variables/conjuntos para Optativa, Electiva y Plan Diferenciado —
`Pi^{Opt}`/`Pi^{Elect}`/`Pi^{Dif}`, `x^{Opt}`/`x^{Elect}`/`x^{Dif}`,
`U^{Opt}`/`U_k^{Elect}`/`U_k^{Dif}`, `chi`, `zeta`, `xi`, etc. — porque en
un MILP genérico cada modalidad puede tener reglas de agrupamiento
distintas.

El código las **unifica en una sola estructura**: `OfertaNoRegular`
(`instancia.py`) + `grupo_simultaneidad` (calculado en
`convertir_excel_fases._grupo_simultaneidad`) + `construir_nodos_franja`
(`construccion.py`). Un `Nodo` tipo `"franja"` agrupa TODAS las secciones
que deben dictarse simultáneamente (equivalente exacto de "si $U_{k,s,p}=1$
entonces todas las secciones de la oferta se dictan simultáneamente",
RCP.03/04/05), sin importar si la modalidad es Optativa, Electiva o
Diferenciado — el campo `modalidad` es solo una etiqueta.

**Por qué esto es válido y no una brecha**: el documento mismo trata
Optativa/Electiva/Diferenciado con la MISMA lógica de fondo
(simultaneidad + bloqueo de curso vía agrupamiento) — la triplicación de
variables ($\Pi^{Opt}$/$\Pi^{Elect}$/$\Pi^{Dif}$, etc.) es una
consecuencia de que MINEDUC exige aplicarlas a niveles distintos (1°/2°
medio vs. 3°/4° medio), no de que la mecánica interna sea diferente. La
unificación en código no pierde ninguna restricción — la separación por
nivel se sigue verificando (ahora explícitamente, ver RCP.04/05 más abajo
y `sugerencias_y_cambios.md` §1.5), solo que como una validación de datos
en vez de como conjuntos separados en el modelo.

**Consecuencia práctica para este documento**: en vez de repetir cada
restricción 3 veces (una por modalidad, como hace el documento formal),
las secciones de RCP.03/04/05 y RLE.01/02/04/07/11 más abajo describen el
mecanismo UNA vez y anotan explícitamente qué verificación de nivel
reemplaza a los conjuntos $\Pi^{Opt}$/$\Pi^{Elect}$/$\Pi^{Dif}$.

---

## 3. Variables y parámetros clave — mapeo formal → código

| Símbolo formal | Qué representa | Dónde vive en el código | Nota |
|---|---|---|---|
| $x_{d,c,r,a,s,p}$ (regular) | Asignación de clase | `ResultadoConstruccion.ocupacion_docente[(d,dia,orden)]` + `grilla` | Un solo diccionario, no una variable binaria por combinación — el dominio ya excluye combinaciones inválidas |
| $x^{Opt}/x^{Elect}/x^{Dif}$ | Asignación de clase no regular | Igual, vía `Nodo.tipo="franja"` | Ver nota arquitectónica §2 |
| $z_{d,c,r,a}^{Reg}$ (selección docente) | Qué docente dicta la asignatura toda la semana | `asignar_docentes()` decide esto UNA vez, antes de construir el horario — no hay variable $z$ separada, la decisión ya está tomada | RLE.11 |
| $v_{d,s,p}$ (docente en clase) | — | Claves de `ocupacion_docente` con etiqueta ≠ "Jefatura" | Desde el 21-ago, Jefatura se excluye de $v$/$T_L$ (ver RLD.02) |
| $n_{d,s,p}$ (no lectivo programado, por bloque) | Variable libre del solver en el documento original | **No implementada como variable por bloque** — existe `Docente.horas_no_lectivas_semanales_min`, un AGREGADO semanal fijo (dato real, "Total horas equivalentes"), no una decisión del solver por período | Ver §7.2 y §7.6 — tensión real documentada |
| $B_{d,s,p}$ (recreo docente) | — | `GrupoB.recreo_docente`, vía `Instancia.es_intermedio()` | RLD.04 |
| $Col_{d,s,p}^{Doc}$ | Colación docente | `GrupoB.colacion_docente`, vía `completar._colacion_requerida_y_candidato` | RLD.03 |
| $Col_{c,r,s,p}^{Est}$ | Colación estudiantil | `GrupoB.colacion_estudiantil` | RJE.02 |
| $Y_{d,s,p}$ (presencia) | — | Implícito: "aparece en `ocupacion_docente`, `recreo_docente` o `colacion_docente`" | RLE.09 |
| $u_{c,r,s,p}$ (curso ocupado) | — | `ResultadoConstruccion.ocupacion_curso` | RLE.04 |
| $Span_{d,s}$ | Permanencia física diaria | `objetivo.spans_por_docente_dia()` | RLD.07 |
| $Perm_d^{Fis}$ | Permanencia física semanal | `objetivo.calcular_perm_fis()` — término principal del fitness | FO |
| $Huec_{d,s,p}$ | Hueco interno | No existe como variable explícita — ver RPE.01 (⚠️) | |
| $J_d^{FxDoc}$ | Jornada total semanal | Calculado inline en `jornada_laboral.py`: `tl+tr+tc+n` | RLD.01 |
| $T_d^L$ | Tiempo lectivo semanal | Variable `tl` en `jornada_laboral.py` | RLD.02/06 |
| $T_d^{NL}$ | Tiempo no lectivo semanal | `n = docente.horas_no_lectivas_semanales_min` | Ver tensión en §7.2 |
| $T_d^R$ | Tiempo de recreo semanal | Variable `tr` en `jornada_laboral.py` | RLD.06 |
| $ReqCol_{d,s}^{Doc}$ | ¿Necesita colación este día? | `necesita` (booleano de retorno) en `_colacion_requerida_y_candidato` | Corregido 22-ago |
| $\psi$ (0.65) | Proporción lectiva máxima | `Instancia.psi_proporcion_lectiva` | RLD.02 |
| $\Theta$ (300 min) | Umbral de racha continua | `Instancia.theta_colacion_doc_min` | RLD.03 |
| $\mathcal{r}$ (4 min), $\mathcal{t}$ (45 min) | Fórmula legal de recreo | `Instancia.recreo_min_por_hora_pedagogica`, `minutos_hora_pedagogica` | Sin uso en el chequeo desde RLD.06 (22-ago); se sigue calculando en `detalle_recreo_legal()`, informativo |
| $Disp_{d,s,p}$ | Disponibilidad docente | `Docente.disponible(dia, orden)` | RLE.06 |
| $Q_{d,a,c}$ | Habilitación docente-asignatura | `CargaCurricular.habilitados` / `OfertaNoRegular.habilitados` | RLE.07 |
| $Pjef_{d,c,r}$ | Habilitación Profesor Jefe | `Instancia.jefatura[curso]` (determinístico, no habilitación general) | RLE.08 |
| $L_{c,r,a}^{Reg}$ | Carga semanal exacta por asignatura | `CargaCurricular.bloques_semanales` | RCP.01 |
| $L_{c,r}^{Tot}$ | Carga semanal total del curso | **No existe** | RCP.02 (🔴) |
| $MaxDay_c^{\rho_c}$ | Tope diario de bloques | `Curso.max_bloques_dia[dia]` | RJE.01 |
| $MaxLabDay_d$ (600 min) | Tope diario de permanencia | `Instancia.max_permanencia_diaria_min` | RLD.05 |
| $JMax_d^{Contr}$ (2640 min) | Tope legal absoluto | `Instancia.jornada_max_legal_min` | RLD.01 |
| $MinRun/MaxRun$ | Continuidad de bloques | `Instancia.min_run_preferido`, `max_run_preferido` | RPE.04 — nota: el documento permite estos parámetros por asignatura/nivel/oferta; el código los aplica como constantes únicas para toda la instancia (ver §7.9) |
| $ReqDays$ | Distribución mínima en días | `Instancia.dias_min_por_bloques[demanda]` | RPE.03 |
| $LM_a$, $PM_p$ | Máscaras de carga cognitiva / tarde | `Instancia.asignaturas_alta_carga`, `Instancia.periodos_manana` | RPE.02 |
| $MinNL$ (90 min) | Mínimo de no-lectivo agrupado | `Instancia.no_lectivo_min_preferido` | RPE.05 |
| $\lambda^{Huec}, \lambda^{LM,PM}, \lambda_{days}, \lambda_{run}, \lambda_{NL90}$ | Pesos de penalización | `PESO_RPE02_MANANA=15`, `PESO_RPE03_DISTRIBUCION=25`, `PESO_RPE04_CONTINUIDAD=10`, `PESO_RPE05_NO_LECTIVO=5` (`rpe.py`); `PENALIZACION_BLOQUE_SIN_UBICAR=10000`, `PENALIZACION_COLACION_INCUMPLIDA=2000`, `PENALIZACION_JORNADA_LABORAL=3000` (`objetivo.py`) | No calibrados contra las fórmulas sugeridas en §5.2.3 del documento (ver §7.9) |

---

## 4. RLE — Restricciones Lógicas Esenciales (11)

### RLE.01 — No solapamiento docente ✅

*Documento*: $\sum(\text{todas las modalidades de clase}) \le 1$ por $(d,s,p)$.

*Código*: `construccion._construir_adyacencias` marca dos `Nodo` como
adyacentes si comparten cualquier docente; `colorear_dsatur` nunca coloca
dos nodos adyacentes en el mismo bloque (es la definición misma del
coloreo de grafos). **Garantizado por construcción**, no por un chequeo
posterior — no puede violarse. Verificado con test de regresión
(`test_convertir_excel_fases.py::test_sin_solapamiento_docente_ni_curso`,
15 semillas) y auditado en `auditoria._auditar_regulares`.

### RLE.02 — No solapamiento de curso-paralelo ✅

Mismo mecanismo que RLE.01 (`_construir_adyacencias` también revisa
cursos compartidos) — un solo grafo de conflictos cubre ambas
restricciones a la vez, en vez de dos estructuras separadas. El
documento define esto vía $\chi^{Elect}/\chi^{Dif}$ y variables de franja
$U$; el código lo resuelve tratando una franja completa como UN nodo con
múltiples cursos, así que "cursos que comparten una franja" nunca se
tratan como solapamiento entre sí (test
`test_no_confunde_secciones_simultaneas_de_una_franja_con_un_choque`).

### RLE.03 — Clase → presencia docente ($v$, $Y$) ✅\*

El documento pide $v_{d,s,p} \le \sum(\text{clases})$ y $Y \ge v$. En el
código, $v$ **es** literalmente la existencia de la clave
`(docente,dia,orden)` en `ocupacion_docente` — no hay una variable
booleana separada que pudiera desincronizarse de la asignación real. El
propio documento (nota técnica final de §5.5.5) dice que estas
restricciones son "redundancia de implementación" cuando las variables se
construyen ya sobre sus dominios válidos — es exactamente lo que pasa
acá.

### RLE.04 — Clase → ocupación de curso ($u$) ✅\*

Mismo argumento que RLE.03: `ocupacion_curso` ES $u_{c,r,s,p}$, generado
directamente al colorear, no derivado de una restricción $\ge$/$\le$
aparte.

### RLE.05 — Uso permitido por tipo de bloque ✅\*

El documento es explícito: si las variables se crean solo sobre sus
dominios válidos ($x$ solo en $P^{Clases}$, $B$ solo en $P^{Recr}$, etc.),
RLE.05 es redundante. En el código, `Instancia.periodos_clase()`,
`periodos_recreo()`, `periodos_colacion_doc`, `periodos_colacion_est` son
exactamente esos dominios — Nivel 2 (`colorear_dsatur`) NUNCA considera
colocar una clase en un período `tipo="recreo"` porque ni siquiera itera
sobre esos órdenes. Nada que verificar aparte.

### RLE.06 — Disponibilidad del docente ⚠️

*Documento*: $Y_{d,s,p} \le Disp_{d,s,p}$ — la disponibilidad debe acotar
CUALQUIER actividad (clase, no lectivo, recreo, colación), no solo
clases.

*Código*: `_candidatos_validos` (`construccion.py`) sí exige
`docente.disponible()` para colocar una clase. **Pero**: la búsqueda de
colación docente (`completar._colacion_requerida_y_candidato`) y el
cálculo de recreo intermedio (`Instancia.es_intermedio`) **no** consultan
`disponible()`.

*Por qué sigue ⚠️ y no se corrigió*: investigado en agosto 2026
(`sugerencias_y_cambios.md` §2.4) — el dato real de disponibilidad
declarado por los docentes describe únicamente bloques de clase; no existe
en el Excel ningún concepto de "disponible para recreo" o "disponible para
colación". Agregar el chequeo sería una validación permanentemente vacía
(nunca podría fallar contra un dato real), no una restricción funcional.
Queda como pregunta abierta para el profesor guía (ver listado de
preguntas ya entregado).

### RLE.07 — Habilitación y elegibilidad docente ✅

*Documento*: $x_{\ldots} \le Q_{d,a,c}$, para las 4 modalidades.

*Código*: para regulares, `asignar_docentes` solo elige entre
`carga.habilitados` (que ya viene filtrado por habilitación real desde
`convertir_excel_fases.py`, cruzando la hoja "Habilitaciones"). Para las 3
modalidades no regulares, el docente viene fijo desde el Excel, pero desde
la corrección de agosto 2026 (`sugerencias_y_cambios.md` §1.2) se valida
en `decoder.chequeo_factibilidad_necesaria` que ese docente fijo SÍ esté
en la lista de habilitados — antes no se verificaba nada para esas 3
modalidades.

### RLE.08 — Profesor Jefe dicta "Orientación" ⚠️

*Documento*: $x_{d,c,r,a=Orientación,s,p} \le Pjef_{d,c,r}$ — literal y
únicamente sobre la asignatura "Orientación".

*Código*: existen **dos mecanismos**:
1. Fiel al documento: si una carga regular tiene `asignatura ==
   ASIGNATURA_ORIENTACION`, `asignar_docentes` fuerza al jefe del curso.
   Usado solo por `instancia_ejemplo()` (toy).
2. Extensión del equipo: `construccion._asignaciones_jefatura` — el dato
   real no tiene "Orientación", tiene "Jefatura" (Bloque 0, tipo de
   período aparte), asignación determinística e incondicional al jefe.

*Por qué sigue ⚠️*: el extracto de restricciones usado para esta revisión
define RLE.08 únicamente sobre "Orientación" — "Jefatura"/Bloque 0 no
aparece ahí. Es una extensión razonada (mismo fundamento legal que cita
el propio RLE.08: Decretos 1264/2016 y 876/2019), necesaria porque sin
ella `colegio_real.json` quedaría sin ningún mecanismo de RLE.08
funcionando — pero no es una traducción directa del texto. Pendiente:
confirmar con el documento fuente completo si "Jefatura" está definida en
alguna otra sección (ver listado de preguntas ya entregado).

### RLE.09 — Definición de presencia ($Y$) ✅\*

Mismo argumento que RLE.03/04: no existe una variable $Y$ separada — la
presencia se infiere directamente ("¿aparece en `ocupacion_docente`,
`recreo_docente` o `colacion_docente`?"), usada así por
`spans_por_docente_dia` y `activos_por_docente_dia` en `objetivo.py`. No
puede haber "presencia fantasma" porque no hay ningún lugar donde se
pudiera declarar presencia sin una de esas tres pertenencias.

### RLE.10 — Una sola actividad por período y docente ✅\*

`ocupacion_docente`, `recreo_docente` y `colacion_docente` son
estructuras separadas pero indexadas por la misma clave
`(docente,dia,orden)` — un docente no puede aparecer en dos de ellas para
la misma clave sin que el código que las construye (secuencial: primero
clases, luego recreo, luego colación, cada uno revisando lo que ya existe)
lo permita. Nunca se ha observado ni testeado un caso de doble asignación.

### RLE.11 — Unicidad del docente por asignatura ✅

*Documento*: $\sum_d z_{d,c,r,a}^{Reg} = 1$, con $x \le z$.

*Código*: `asignar_docentes` (Nivel 1) decide UN docente por carga ANTES
de construir el horario — no existe la posibilidad estructural de que dos
docentes distintos terminen dictando la misma carga en días distintos,
porque el `Nodo` de esa carga solo tiene un campo `docentes` fijo desde su
creación. Verificado en `auditoria._auditar_regulares`
(`docentes_por_carga`).

---

## 5. RCP — Currículum y Plan de Estudios (5)

### RCP.01 — Carga semanal exacta ✅

*Documento*: $\sum(x\cdot\delta_p) = L_{c,r,a}^{Reg}\cdot\mathcal{t}$
(regulares), análogo por sección para Opt/Elect/Dif.

*Código*: `colorear_dsatur` intenta colocar EXACTAMENTE `nodo.demanda`
bloques (que ya viene de `CargaCurricular.bloques_semanales` o
`OfertaNoRegular.bloques_semanales`). Si falta alguno,
`bloques_sin_ubicar` se incrementa, penaliza fuerte
(`PENALIZACION_BLOQUE_SIN_UBICAR=10_000`) y bloquea `factible`. No hay
manera de que sobren bloques (el nodo deja de pedir candidatos apenas
`len(bloques_asignados) == demanda`).

### RCP.02 — Carga semanal total + libre disposición 🔴

*Documento*: $\sum u_{c,r,s,p}\cdot\delta_p = L_{c,r}^{Tot}\cdot\mathcal{t}$
— una **igualdad exacta** contra la carga total declarada, incluyendo
horas de libre disposición ya distribuidas exógenamente.

*Código*: no existe ningún campo `L_Tot` ni concepto de "libre
disposición" en `Instancia`/`Curso`. Se investigó extensamente en esta
sesión (columna real "Bloques habilitados para clases" vs. "Máximo de
bloques de clases") y se confirmó que, con la exclusión de las ofertas
"Electiva" fuera de alcance (§1.5 de `sugerencias_y_cambios.md`), la
demanda de todos los cursos ya calza exacto con el tope de construcción —
por lo que no hay ninguna infactibilidad práctica generada por esta
ausencia. **Dejada aparte a pedido explícito del usuario** en esta
sesión — sigue siendo la única restricción dura genuinamente no
implementada de las 31.

### RCP.03 — Optativas: simultaneidad + bloqueo ✅

*Documento*: $u \ge \zeta\cdot U^{Opt}$; $\sum_d x^{Opt} = U^{Opt}$; carga
semanal de la franja.

*Código*: `construir_nodos_franja` agrupa todas las `OfertaNoRegular` con
igual `grupo_simultaneidad` (para Optativa, TODO el agrupamiento — RCP.03
punto 2 del documento) en un solo `Nodo` tipo `"franja"`; Dsatur lo
colorea como unidad indivisible: o se colocan TODAS las secciones en el
mismo bloque, o ninguna. Es exactamente la semántica de $U_{\pi,s,p}^{Opt}$
sin necesitar la variable explícita.

### RCP.04 — Electivas: simultaneidad por grupos + bloqueo de nivel ✅

Mismo mecanismo que RCP.03, filtrando `modalidad == "Electiva"`.
**Verificación de nivel añadida el 22-ago-2026** (antes no existía,
`sugerencias_y_cambios.md` §1.5): `convertir_excel_fases.py` ahora exige
que toda oferta "Electiva" tenga cursos participantes en 3°/4° medio (el
rango que RCP.04 fija explícitamente) — si una oferta real aparece en
1°/2° medio (como pasaba con los 6 "Minor"), se excluye con aviso, en vez
de colarse como demanda que ninguna restricción del documento contempla.

### RCP.05 — Plan Diferenciado ✅

Mismo mecanismo, filtrando `modalidad == "Plan diferenciado"`.
`_grupo_simultaneidad()` separa correctamente G1/G2/G3 (usando el sufijo
"G<n>" del nombre real de la asignatura) para no sobre-bloquear cursos que
en realidad son independientes entre sí dentro del mismo agrupamiento
crudo.

---

## 6. RJE — Jornada Escolar y organización diaria (3)

### RJE.01 — Topes diarios por curso ✅

*Documento*: $\sum u\cdot\delta_p \le MaxDay_c^{\rho_c}\cdot\mathcal{t}$.

*Código*: `_candidatos_validos` descarta cualquier bloque que haría
exceder `curso.max_bloques_dia[dia]` — verificado también post-hoc en
`auditoria._auditar_carga_diaria`. **Cambio relevante (22-ago-2026)**: el
valor de `max_bloques_dia` ahora se deriva de "Bloques habilitados para
clases" (capacidad física real) en vez de "Máximo de bloques de clases",
para los 8 cursos de `colegio_real.json` — confirmado empíricamente que
esto elimina violaciones reales de RCP.01 que existían con el tope viejo
(ver `sugerencias_y_cambios.md` §1.5, §1.8).

### RJE.02 — Colación estudiantil ✅

*Documento*: $Col^{Est} \le \mathbf{1}[p\in P^{Col-Est}]$; cardinalidad
$=ReqCol^{Est}$; no simultaneidad con $u$.

*Código*: `completar_grupo_b` reserva, para cada curso que la requiere
(`curso.requiere_colacion_est[dia]`), un bloque dentro de
`periodos_colacion_est` sin clase. **Bug real corregido el 22-ago-2026**
(`sugerencias_y_cambios.md` §1.4, encontrado por la otra sesión): el
conversor confundía la numeración "Bloque N" del colegio (solo cuenta
períodos de clase) con el `orden` interno (que también numera Jefatura y
recreos) — la colación terminaba apuntando a un recreo real en vez del
almuerzo real. Corregido traduciendo por nombre de bloque, y ahora hay un
chequeo defensivo en `chequeo_factibilidad_necesaria` (RLE.05) que
detecta esta clase de error de origen sin importar qué conversor lo
produzca.

### RJE.03 — Recreos: coherencia y bloqueo ✅\*

El documento mismo la declara "redundancia de implementación frente a
RLE.05" en su propio título — nunca se coloca una clase en un período
`tipo="recreo"` porque `colorear_dsatur` no itera sobre esos órdenes en
absoluto (ver RLE.05). Nada que verificar aparte.

---

## 7. RLD — Normativa Laboral Docente (7)

### RLD.01 — Jornada máxima semanal ✅

*Documento*: $J_d^{FxDoc} \le J_d^{Contr} \le JMax_d^{Contr}$ (2640 min).

*Código*: `jornada_laboral.py` calcula `j_fxdoc = tl+tr+tc+n` (donde `tl`
excluye Jefatura desde el 21-ago, `n` es el crédito administrativo
agregado) y compara contra `min(jornada_contractual_min,
jornada_max_legal_min)`. Bloquea `factible`.

### RLD.02 — Proporción lectiva máxima ✅

*Documento*: $T_d^L \le \psi\cdot J_d^{FxDoc}$ (65%).

*Código*: corregida a dura en dos pasos (agosto 2026,
`sugerencias_y_cambios.md` §1.3): compara `tl` contra `ψ × techo
contractual` (no contra lo efectivamente agendado) — porque el modelo
original deja $n_{d,s,p}$ libre para el solver, y un solver exacto lo
rellenaría sin costo hasta el techo. Con esto, `colegio_real.json` pasa de
30/30 violaciones a 2/30 (sobrecarga real de 2 docentes específicos, no
arreglable sin bajarles horas). **Nota de fidelidad**: el documento define
$T_d^L$ vía $v_{d,s,p}$ sin excluir ninguna actividad lectiva — la
exclusión de "Jefatura" de $T_d^L$ (decisión de equipo, 21-ago) es una
extensión razonada (Jefatura no es una asignatura del Plan de Estudios),
no algo que el documento contemple explícitamente.

### RLD.03 — Colación docente por continuidad ✅

*Documento*: $ReqCol_{d,s}^{Doc}=1$ si y solo si existe una ventana
GENUINAMENTE continua $(p,q)\in W^{Doc}$ con duración $\ge\Theta$ — "no
opera sobre el total diario acumulado" (línea 1494 del documento).

*Código*: **bug real corregido el 22-ago-2026** (`sugerencias_y_cambios.md`
§1.9): `_colacion_requerida_y_candidato` medía el span completo
`[primer activo, último activo]` del día, tratándolo como una sola racha
— contradiciendo directamente la definición formal. Corregido para
detectar rachas genuinamente continuas (mismo criterio ya usado, sin
reutilizar, en `construccion._tramo_si_se_agrega`). La búsqueda del
candidato de colación sigue sin acotarse a la racha específica (el
documento define $P^{Col-Doc}$ como elegible para todo el día, no por
ventana — confirmado releyendo la formulación algebraica completa,
restricción 5 de RLD.03). **Efecto medido**: con el criterio correcto,
RLD.03 casi nunca se dispara hoy (0-2 casos de 150 posibles por semilla)
porque la heurística de construcción rara vez deja a un docente
empaquetado sin huecos en 300+ min seguidos — ver la tensión con RPE.01 en
§7.9 y §2.7 de `sugerencias_y_cambios.md`.

### RLD.04 — Recreo docente intermedio ✅

*Documento*: $B_{d,s,p} \ge Y_{d,s,p^-}+Y_{d,s,p^+}-1$ para $p\in
P^{Recr-Int}$.

*Código*: `Instancia.es_intermedio()` implementa exactamente esta lógica
(activo antes Y después ⟹ recreo intermedio) — `completar_grupo_b` la usa
para poblar `GrupoB.recreo_docente` directamente, sin pasar por una
restricción de desigualdad.

### RLD.05 — Tope diario de permanencia ✅

*Documento*: $\sum(v+n+B)\cdot\delta_p \le MaxLabDay_d$ (600 min).

*Código*: reutiliza `spans_por_docente_dia` (el mismo `Span_{d,s}` de
RLD.07) contra `max_permanencia_diaria_min`. **Nota**: el documento define
esto sobre la SUMA de actividad ($v+n+B$), no sobre el span físico —
ambas coinciden en valor cuando no hay huecos internos, pero
conceptualmente son cosas distintas (el propio §5.3.1 del documento
advierte: "$Perm_d^{Fis}$ NO debe calcularse como $J_d^{FxDoc}+T_d^{Col}$").
Usar `Span` en vez de la suma de actividad es, en la práctica, MÁS
estricto (el span incluye huecos internos como tiempo de permanencia), lo
cual es coherente con el propósito de la restricción (limitar cuánto
tiempo FÍSICO pasa el docente en el colegio, no solo cuánto trabaja).

### RLD.06 — Tiempo mínimo semanal de recreo ✅\*\*

*Documento*: $T_d^R \ge \frac{\mathcal{r}}{\mathcal{t}}\cdot T_d^L$ (4 min
de recreo por cada 45 min lectivos).

*Código*: **resuelta por decisión de equipo el 22-ago-2026**
(`sugerencias_y_cambios.md` §1.6) — la fórmula proporcional se investigó
en agosto 2026 y se confirmó fiel al documento pero estructuralmente
inviable de forzar dura sin cambiar la heurística de construcción
(docentes de carga liviana sacan $T_R=0$ sin importar el dato). El equipo
decidió que el colegio se rige por su propio horario fijo de recreos
(20/15 min) — lo que RLD.04 ya garantiza por construcción — en vez de la
fórmula. **La fórmula NO se eliminó**: se sigue calculando en
`jornada_laboral.detalle_recreo_legal()`, expuesta como referencia
informativa (28/30 docentes quedan bajo el mínimo legal calculado, pero
los 30 cumplen igual porque el criterio real cambió). Este es el único
caso de las 31 restricciones donde el código NO reproduce la ecuación
exacta del documento — es una decisión de equipo posterior y documentada,
no un descuido.

### RLD.07 — Semántica de primer/último/huecos ✅\*

*Documento*: variables $f,\ell,Pre,Post,ActDay,Huec$ + $Span_{d,s} =
\sum\tau^{fin}\cdot\ell - \sum\tau^{ini}\cdot f$.

*Código*: `objetivo.spans_por_docente_dia` calcula `Span` DIRECTO como
`offsets[último][1] - offsets[primero][0]`, sin las variables auxiliares
$f/\ell/Pre/Post$ — matemáticamente equivalente porque `bloques_asignados`
es la fuente de verdad única (no hay riesgo de que un solver LP "haga
trampa" activando $f$/$\ell$ de forma inconsistente, como sí podría pasar
en un MILP real sin la restricción 2.1 de unicidad). $Huec_{d,s,p}$ como
variable explícita no existe — ver RPE.01.

---

## 8. RPE — Políticas del Establecimiento (5, blandas)

### RPE.01 — Compactación docente (huecos internos) ⚠️

*Documento*: término explícito $\lambda^{Huec}\cdot\sum Huec_{d,s,p}\cdot
\delta_p$ en la FO.

*Código*: no existe un término separado. El argumento (documentado desde
antes de esta sesión) es que minimizar $Perm_d^{Fis}$ (el término
PRINCIPAL de la FO, ya implementado) empuja matemáticamente en la misma
dirección que penalizar huecos — comprimir el span reduce automáticamente
los huecos internos también.

*Por qué sigue ⚠️, con un matiz nuevo esta sesión*: el argumento es
teóricamente válido, pero se encontró evidencia real de un caso (una
docente con clases en Bloque 1, 5 y 9 del mismo día, con "Libre" genuino
entre medio) donde la compactación NO se logró en la práctica. La causa
raíz identificada: `_elegir_color` calcula una puntuación de compactación
pero solo la usa para ORDENAR candidatos — la elección final depende del
valor de prioridad del vector en esa posición, que puede seleccionar el
candidato MENOS compacto de la lista ordenada. El argumento de
equivalencia matemática asume implícitamente que la búsqueda explora lo
suficiente para encontrar el óptimo compacto; con presupuesto de
iteraciones limitado, eso no está garantizado. Queda anotado como
pendiente en `sugerencias_y_cambios.md` §2.7, sin cambio de código
todavía (decisión explícita del usuario: revisarlo en otro momento).

### RPE.02 — Preferencia matinal ✅

*Documento*: $\lambda^{LM,PM}\sum x\cdot\delta_p\cdot(LM_a\cdot PM_p)$.

*Código*: `_penalizacion_rpe02` (`PESO_RPE02_MANANA=15`) penaliza bloques
de `instancia.asignaturas_alta_carga` fuera de `instancia.periodos_manana`
— mapeo directo de $LM_a$ y $PM_p$ a listas de datos.

### RPE.03 — Distribución semanal mínima ✅

*Documento*: variables $\Gamma$ + holguras $\varsigma$ por día faltante
contra $ReqDays$.

*Código*: `_penalizacion_rpe03` (`PESO_RPE03_DISTRIBUCION=25`) penaliza
cuando los días efectivamente usados por un nodo caen por debajo de
`instancia.dias_min_por_bloques[demanda]` — mismo efecto que la holgura
$\varsigma^{Reg}$ del documento, calculado directo en vez de con variables
auxiliares $\Gamma$.

### RPE.04 — Bloques continuos (min/max run) ✅

*Documento*: $Start$ + ventanas deslizantes para $MinRun$/$MaxRun$, por
asignatura/curso/nivel/oferta.

*Código*: `_penalizacion_rpe04` (`PESO_RPE04_CONTINUIDAD=10`) usa `_runs()`
(largos de corridas consecutivas) sobre `nodo.bloques_asignados` por día —
opera por NODO (= por asignatura/sección/oferta, exactamente el nivel de
detalle que exige el documento), penalizando tanto rachas cortas
($<MinRun$) como largas ($>MaxRun$). **Diferencia de fidelidad**: el
documento permite $MinRun/MaxRun$ distintos por asignatura, nivel u
oferta; el código usa `min_run_preferido`/`max_run_preferido` como dos
constantes ÚNICAS para toda la instancia — funciona, pero es menos
granular que lo que el documento permite (ver §9).

### RPE.05 — No lectivo ≥ 90 min ✅

*Documento*: $StartNL$ + holgura $\varsigma^{NL90}$ contra $MinNL=90$.

*Código*: `_penalizacion_rpe05` (`PESO_RPE05_NO_LECTIVO=5`) recorre huecos
entre bloques activos de un docente en un día y penaliza los que quedan
por debajo de `instancia.no_lectivo_min_preferido` — mismo efecto,
calculado directo sobre los huecos reales en vez de con la maquinaria de
ventanas $H_p^{NL90}$ del documento.

---

## 9. Hallazgos consolidados (no cubiertos en el resumen de arriba)

1. **$n_{d,s,p}$ nunca fue implementado como variable de decisión por
   bloque.** El modelo original lo deja libre para el solver; esta
   implementación lo reemplaza por un agregado semanal fijo
   (`horas_no_lectivas_semanales_min`, dato real de "Total horas
   equivalentes"). Esto es lo que obligó a cambiar RLD.02 para comparar
   contra el TECHO contractual en vez de contra lo agendado (§7.2) — es
   la brecha estructural más profunda entre el documento y el código,
   aunque ya está mitigada y documentada.
2. **$MinRun/MaxRun$ y `asignaturas_alta_carga`/`periodos_manana` son
   constantes globales**, no parametrizadas por asignatura/nivel/oferta
   como permite el documento (RPE.02, RPE.04). Funciona para
   `colegio_real.json` porque no se ha pedido diferenciar por asignatura,
   pero es una simplificación real frente al modelo.
3. **Los pesos de penalización** (`PESO_RPE0X_*`,
   `PENALIZACION_BLOQUE_SIN_UBICAR`, etc.) no se calibraron siguiendo las
   fórmulas de referencia que sugiere el documento (§5.2.3, ej. la regla
   $\lambda^{Huec}\approx m^*/\delta_p$) — se fijaron por criterio directo.
   No es un error, pero vale la pena que quede explícito si se necesita
   justificar la calibración en la memoria.
4. **RCP.02 es la única restricción dura sin ningún mecanismo**,
   dejada aparte a pedido explícito en esta sesión.
5. **RLE.06 y RLE.08 quedan como preguntas abiertas para el profesor
   guía** (listado ya entregado en esta conversación) — ninguna de las
   dos tiene una brecha de código que resolver por sí sola, dependen de
   una decisión externa (dato nuevo del colegio, o confirmación de que
   "Jefatura" está en el documento fuente completo).
6. **RLD.06 es la única restricción donde el código conscientemente NO
   reproduce la ecuación del documento**, reemplazada por una decisión de
   equipo — todo lo demás marcado ✅\* son casos donde el documento mismo
   permite el atajo tomado (redundancia de implementación sobre dominios
   válidos).
