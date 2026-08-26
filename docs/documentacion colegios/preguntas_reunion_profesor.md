# Preguntas para el profesor guía — reunión sobre restricciones pendientes

**Fecha de preparación**: 22 de agosto de 2026. Armado tras la auditoría
exhaustiva de las 31 restricciones ([`auditoria_exhaustiva_restricciones.md`](./auditoria_exhaustiva_restricciones.md))
y el mapeo función por función ([`mapa_funciones_a_modelo.md`](./mapa_funciones_a_modelo.md)),
más una revisión final enfocada específicamente en qué puede romper la
factibilidad de una solución (`Diagnostico.factible`). Todos los números
citados salen de correr `decodificar()` con vectores aleatorios sobre
`Instances/colegio_real.json` — no de una corrida real de SBOA (ver
pregunta 5).

Ordenadas por impacto en si el solver puede o no llegar a una solución
factible.

**Actualización 25-ago-2026**: la reunión con el profesor guía ya se
realizó. Los ítems que quedaron resueltos por la transcripción de esa
reunión (más un archivo nuevo, `00 - Programación Cursos + Remuneracion -
2026 - v21.xlsm`, que el profesor compartió después) están marcados
✅ **RESUELTO**, con el detalle completo en `sugerencias_y_cambios.md`
§1.11. Los demás ítems no se tocaron en esa reunión y siguen abiertos tal
cual. Se agregaron 2 preguntas nuevas (13, 14) que surgieron al revisar el
archivo nuevo. Se deja todo el documento tal cual (incluyendo lo ya
resuelto) como registro histórico de qué se preguntó y cuándo se cerró.

---

## Bloque A — Riesgos reales de factibilidad (prioridad alta)

### 1. ✅ Aclarada por el usuario, pero revela algo más grande — Colación estudiantil (RJE.02)

**Contexto original**: solo hay 2 bloques en todo el día (Bloque 7 y
Bloque 8) donde cualquiera de los 8 cursos puede tomar colación — con 18
de 20 simulaciones fallando, se preguntaba si había que ampliar esos
bloques, forzar la reserva, o aceptar el fallo ocasional.

**Respuesta directa recibida (25-ago-2026)**: *"con respecto a la
colación esa sí o sí va entre los bloques 7/8"* — se descarta la opción
(a) (ampliar los bloques). Además: *"el excel que te pasé es una salida,
una posible salida con los horarios estipulados, es imposible que haya
cuello de botella"* — verificado con el horario real completo (`00 -
Programación Cursos...xlsm`, hoja `PARRILLA SEMANAL POR CURSO`): en las 32
combinaciones reales (8 cursos × 4 días), la colación SIEMPRE cae en
Bloque 7 o Bloque 8, sin una sola excepción. Confirmado: la restricción
como está definida es alcanzable siempre — el dato no es el problema.

**Lo que se intentó y el hallazgo que salió de eso (ver
sugerencias_y_cambios.md §1.13-§1.14)**: se probó reforzar la heurística
de Nivel 2 (opción (b)) para reservar Bloque 7/8 con más fuerza —
empeoró (18/20 → 20/20). Al investigar por qué, se encontró que fijar
"Minor" (pregunta 3b) dejó a 1°/2° medio con demanda EXACTAMENTE igual al
tope físico (42=42, sin holgura) — con cero margen, un heurístico de un
solo intento sin optimización real casi no puede acertar la asignación
perfecta, y las cifras "18/20"/"9/20" ya no miden qué tan buena es la
heurística, sino que miden la ausencia de holgura.

**Pregunta concreta, revisada**: dado que el dato prueba que SIEMPRE es
alcanzable, y que reforzar la heurística a mano ya demostró que empeora,
¿confirmas que el camino correcto es correr SBOA de verdad (300
iteraciones × 40 individuos, ya configurado en `experiments_config.json`,
ver hallazgo en sugerencias_y_cambios.md §1.14) antes de decidir si hace
falta cualquier otro cambio? Nos falta que alguien ejecute ese experimento
real — no es algo que se resuelva con más ajustes de código a ciegas.

### 2. Reencuadrada por el mismo hallazgo — Cuello de botella real de docentes por asignatura (Filosofía, y ahora otras)

**Contexto original**: solo 2 docentes están habilitados para dictar
Filosofía en los 8 cursos — 9 de 20 simulaciones con currícula sin ubicar
(RCP.01).

**Actualización (25-ago-2026)**: el horario real (`PARRILLA SEMANAL POR
CURSO`) muestra que esos mismos 2 docentes (Daisy Aguirre, Camilo
Aguilera) SÍ logran cubrir las 16 horas/semana de Filosofía en los 8
cursos sin chocar entre sí — usando un patrón bien pensado (varios cursos
distintos el mismo día, en bloques que no se superponen). Es alcanzable,
solo que requiere una asignación cuidadosa, no aleatoria.

Además, tras fijar "Minor" (pregunta 3b), el mismo chequeo de 20 semillas
ahora muestra HASTA 11 asignaturas distintas sin ubicar por semilla (no
solo Filosofía: Religión, Tecnología, Educación Física, Biología, Inglés,
Consejo, Química, Física, Lenguaje, Matemáticas) — por la misma razón de
holgura cero explicada en la pregunta 1, no porque haya más cuellos de
botella reales de dotación docente.

**Pregunta concreta, revisada**: ¿es un problema de dotación del colegio
en el caso específico de Filosofía (aceptamos que a veces no dé factible
con solo 2 docentes), o esperas que una corrida real de SBOA (no vectores
aleatorios) sea capaz de encontrar la misma clase de asignación cuidadosa
que ya usa el colegio? Recomendamos confirmar esto DESPUÉS de tener el
resultado de una corrida real (pregunta 5), no antes.

### 3. ✅ RESUELTO — Libre disposición (RCP.02)

**Contexto original**: el documento exige que la carga semanal total del
curso incluya explícitamente horas de libre disposición reservadas,
verificado como igualdad exacta. No existía ese chequeo, y no estaba claro
si hacía falta implementarlo.

**Resolución (reunión 25-ago-2026)**: la reunión explicó la regla real —
"para primer y segundo medio, los minors consumen 2 horas de las horas de
libre disposición del curso (no las 6 totales); las demás horas de libre
disposición se consideran ya distribuidas por el colegio según el plan
curricular" — y recomendó explícitamente NO construir un chequeo formal
nuevo, sino asumir la planilla del colegio como dato de entrada. Se
verificó con las bases curriculares oficiales (hoja `BASES Curriculares`
del archivo nuevo) y con la propia reconciliación del colegio
(`Anál CargaCol vs BasesCurr`, Delta=0 en los 8 cursos de Enseñanza Media)
que las 6 horas de libre disposición de 1°/2° medio ya están 100% cubiertas
sin ningún hueco: 2h Minor + 2h Filosofía (asignatura extra que agrega el
colegio) + 2h Educación Física extra (4 reales vs 2 de base). Detalle
completo, número por número, en `sugerencias_y_cambios.md` §1.11. No se
implementa ningún mecanismo nuevo de RCP.02.

### 3b. ✅ RESUELTO — "Minor" como asignación exógena y fija

**Contexto original**: nos dijiste, sobre los "Minor" (antes excluidos por
estar fuera del alcance formal de RCP.04, ver auditoría): *"considérala
como asignación exógena y fija a los profesores de la solución inicial.
No sé si esto es exactamente lo mismo que excluir los minor, ya que si lo
haces no se cumplen las horas mínimas."* Quedaba por confirmar si fijar
también el día/bloque exacto (no solo el docente) calzaba con lo pedido.

**Resolución**: implementamos exactamente eso — en vez de excluir las 6
ofertas "Minor", las leemos de la hoja "Horario actual — Enseñanza Media"
del Excel de Fases y las fijamos tal cual (mismo día, bloque, curso y
docente reales), sin que Dsatur decida su ubicación, con el mismo
mecanismo que ya existía para 'Jefatura' (Bloque 0). El archivo nuevo que
Hery compartió después de la reunión trae una hoja `Minor` dedicada,
independiente de la que ya usábamos, y coincide **exacto** — mismo día,
bloque y docente para las 6 ofertas — lo que confirma de forma
independiente que la interpretación implementada (fijar día+bloque+
docente, no solo el docente) es la correcta.

**Efecto secundario descubierto después (25-ago-2026, ver
sugerencias_y_cambios.md §1.14)**: fijar "Minor" deja a 1°/2° medio con
demanda EXACTAMENTE igual al tope físico (42=42) — sin holgura. Es
matemáticamente correcto (así funciona el colegio real), pero significa
que un heurístico de un solo intento sin optimización real necesita una
asignación casi perfecta para lograrlo, lo cual conecta directo con las
preguntas 1 y 2 (releídas arriba).

### 4. Franjas (Optativa/Electiva/Plan Diferenciado) — nunca se verificaron empíricamente

**Contexto**: existe un chequeo agregado de disponibilidad combinada para
las franjas en `chequeo_factibilidad_necesaria`, pero nunca lo sometimos a
la misma prueba empírica que hicimos con las cargas regulares. Encontramos
al pasar que un mismo docente (Daisy Aguirre) aparece en más de un grupo
de simultaneidad de Plan Diferenciado — podría haber un cuello de botella
tipo "Filosofía" escondido ahí que todavía no medimos.

**Pregunta concreta**: ¿priorizamos hacer ese barrido empírico (correr
muchas semillas y medir fallas específicas de franjas) antes de la próxima
entrega, o lo dejamos para después?

**Actualización 25-ago-2026**: el archivo nuevo trae una hoja `Electivos`
con el detalle real de 3°/4° medio — cada opción (G1/G2/G3) se dicta 3
veces por semana en bloques de 2 (Lunes, Jueves, Viernes), 6 bloques/semana
en total por grupo. Coincide exacto con `bloques_semanales=6` que ya
usamos para "Plan diferenciado" en `colegio_real.json` — no hay
discrepancia, pero sigue sin haber una prueba empírica de factibilidad
específica para estas franjas (la pregunta sigue abierta).

---

## Bloque B — Metodología (cómo estamos verificando esto)

### 5. AHORA CRÍTICA (no solo metodológica) — Vectores aleatorios vs. una corrida real de SBOA

**Contexto original**: todos los números de este documento (18/20, 9/20,
etc.) salen de vectores aleatorios crudos sin optimizar — nunca de una
corrida real de la metaheurística con iteraciones de verdad.

**Por qué esto subió de prioridad (25-ago-2026, ver
sugerencias_y_cambios.md §1.14)**: tras fijar "Minor" (pregunta 3b),
1°/2° medio quedó con demanda EXACTAMENTE igual al tope físico (sin
holgura) — confirmado con el horario real que esa demanda exacta SÍ es
alcanzable, pero un vector aleatorio de un solo intento prácticamente
nunca la logra (RJE.02 y RCP.01 ahora fallan en 20/20 semillas, no porque
el problema sea infactible, sino porque no queda margen de error para un
heurístico sin optimización). Ya no es "sería más prolijo verificarlo con
SBOA" — es la ÚNICA forma de saber si el solver puede llegar a una
solución real, porque los vectores aleatorios dejaron de ser una señal
útil.

**Buena noticia**: no hace falta escribir código nuevo. Se revisó
`src/metaheuristics/Codes/SBOA.py` (algoritmo completo),
`solver/domain_managers/horarios_escolares.py`
(`HorariosEscolaresDomainManager.fo()` ya expone el contrato exacto que
usa SBOA) y `experiments_config.json` — todo ya está configurado
(`horarios_escolares: true`, `mhs: ["SBOA"]`,
`instancias.H_E: ["colegio_real"]`,
`experimentos.H_E: {iteraciones: 300, poblacion: 40, num_experimentos: 1}`).
Solo falta que alguien del equipo ejecute `main.py` (con
`Scripts/crearBD.py` + `Scripts/poblarDB.py` primero si es la primera vez)
— no puedo ejecutarlo yo mismo (Claude), así que esta corrida real queda
como tarea pendiente del equipo.

**Pregunta concreta**: ¿alguien puede correr esta configuración
(300 iteraciones × 40 individuos sobre `colegio_real`, ya lista) esta
semana? El resultado nos dice, con evidencia real, si el solver actual
logra lo que el colegio ya logra a mano — y destraba todas las preguntas
1, 2, 3b y 6 de este documento, que hoy dependen de esa respuesta.

**Actualización 26-ago-2026 — ya se corrió una primera vez**: con
`iter:100,pop:20` (fila vieja en la BD, no la config de 300×40 —
pendiente correrla de nuevo con eso), `factible=False`, fitness=83.505.
El 48% del fitness es RCP.01 (4 asignaturas de 1°/2° medio sin ubicar
completas) — confirma exactamente lo que predecía §1.14, ahora con SBOA
real, no vectores aleatorios. Detalle completo en
`sugerencias_y_cambios.md` §1.15, con 3 opciones concretas de qué probar
después (más población/corridas, backtracking real en el decodificador
si eso no alcanza, o resolver la sobrecarga de Camilo Aguilera con el
profesor — pregunta 9).

### 6. Compactación entre asignaturas de un mismo docente — conecta con que RLD.03 casi no se dispara

**Contexto**: encontramos un caso real (docente con clases en bloques 1, 5
y 9, con huecos genuinos entre medio) donde la compactación no se logra.
Al corregir RLD.03 a su definición exacta (racha genuinamente continua),
la restricción casi nunca se activa hoy — porque casi nunca hay un
docente empaquetado sin huecos en 300+ minutos seguidos.

**Pregunta concreta**: ¿es aceptable que RLD.03 rara vez se dispare porque
la heurística no compacta agresivamente, o se justifica cambiar
`_elegir_color` para que fuerce la opción más compacta en vez de dejarlo a
la prioridad del vector? Afectaría a RPE.01 y RLD.03 a la vez.

---

## Bloque C — Trazabilidad con el documento (decisiones de diseño, no urgentes)

### 7. Probablemente resuelta — RLE.06, disponibilidad no verificada para recreo ni colación docente

**Contexto**: el documento exige que la disponibilidad acote CUALQUIER
actividad, pero el Excel real solo declara disponibilidad para clases.

**Pregunta concreta**: ¿pedimos ese dato al colegio, o queda documentado
como "no verificable, sin dato real contra el cual fallar"?

**Actualización 25-ago-2026**: la reunión apunta a no pedirlo — la
recomendación fue que la colación "en la planilla se puede dejar en blanco
y no computarla como restricción fuerte". Se deja la pregunta igual por si
el profesor quiere confirmarlo explícitamente para RLE.06 en particular
(la reunión habló de colación en general, no de este punto exacto).

### 8. ✅ RESUELTO (verbalmente) — RLE.08, "Jefatura" (Bloque 0) no aparece en el extracto de restricciones

**Contexto original**: el mecanismo que hace funcionar RLE.08 en los datos
reales (Jefatura, no "Orientación") es una extensión nuestra, no una
traducción literal del documento — quedaba pendiente confirmar si el
documento fuente completo lo define en alguna otra sección.

**Resolución (reunión 25-ago-2026)**: el profesor guía confirmó
verbalmente el mismo mecanismo — "Jefatura u otras funciones
administrativas se recomendó tratarlas como 'bloque 0' y considerarlas
dentro de la jornada no lectiva/permanencia del profesor" — exactamente lo
que ya implementamos. No es la cita textual del documento formal que se
pedía originalmente, pero es la confirmación del autor del modelo; si en
algún momento aparece la referencia escrita, se puede citar además.

### 9. Las "4 horas de libre disposición institucional" para extender jornada contractual

**Contexto**: nos dijiste que el colegio puede, a su discreción, ampliar
la jornada de un docente usando hasta 4 horas de margen — pero no tenemos
el dato de a qué docentes específicamente ni cuánto exactamente. Relevante
para los 2 casos de sobrecarga real ya detectados (Andrés Hernández,
Camilo Aguilera).

**Pregunta concreta**: ¿el colegio puede confirmar si esos 2 docentes
específicos son candidatos a esa ampliación?

### 10. $n_{d,s,p}$ (no lectivo) nunca se modeló como variable por bloque

**Contexto**: el modelo original lo deja como decisión libre del solver,
bloque por bloque. Acá se reemplazó por un número agregado semanal fijo, y
tuvimos que comparar RLD.02 contra el techo contractual en vez de lo
agendado para compensar. Funciona, pero es un rodeo.

**Pregunta concreta**: ¿el rodeo actual es suficiente para la memoria
(documentado como decisión de implementación), o en algún momento esperas
que "no lectivo" se modele de verdad como una decisión por bloque? Sería
un cambio grande de arquitectura, no algo para ahora.

### 11. Continuidad de bloques y preferencia matinal — constantes únicas, no por asignatura

**Contexto**: el documento permite $MinRun$/$MaxRun$ y qué asignaturas van
en la mañana por asignatura/nivel; el código usa un solo valor para toda
la instancia.

**Pregunta concreta**: ¿el colegio real necesita reglas distintas por
asignatura (ej. Matemáticas en bloques dobles obligatorio, Religión sin
preferencia), o el valor único que tenemos hoy es suficiente?

**Actualización 25-ago-2026**: la reunión sugiere que sí hace falta algo
por asignatura — "algunas asignaturas (ej. Lenguaje y Matemáticas) deben
distribuirse en varios días y preferentemente en bloques contiguos de 2
horas... incluir restricciones de 'máximo número de repeticiones' o
'mínimo número de días' para materias con muchas horas semanales". Todavía
no tenemos la lista exacta de qué asignaturas y qué valores — la pregunta
sigue abierta, pero ahora inclinada hacia "sí, hace falta", no hacia "el
valor único basta".

### 12. Barrido sistemático de escasez de docentes por asignatura

**Contexto**: solo encontramos el cuello de botella de Filosofía por
casualidad — no revisamos sistemáticamente si otras asignaturas tienen muy
pocos docentes habilitados en los 8 cursos.

**Pregunta concreta**: ¿vale la pena hacer ese barrido completo antes de
la próxima entrega, o priorizamos otras cosas primero?

### 13. NUEVA (25-ago-2026) — ¿"Optativa" también debería ser asignación fija, como "Minor"?

**Contexto**: al revisar el archivo nuevo (`00 - Programación Cursos +
Remuneracion...`), la hoja `Optativos` muestra que la Optativa de 1°/2°
medio, en el horario real actual, **también** viene con día, bloque y
docente ya fijos por curso — misma forma de dato que "Minor" antes de
fijarlo (§3b). La reunión solo habló explícitamente de "Minor" como dato
exógeno fijo; Optativa no se mencionó. Hoy seguimos modelando Optativa
como una franja que Dsatur decide dónde ubicar (consistente con que el
documento define RCP.03 como una decisión del solver, a diferencia de
RCP.04/Minor).

**Pregunta concreta**: ¿Optativa debe seguir siendo una decisión del
solver (estado actual), o el mismo criterio de "usar la solución inicial
como dato fijo" debería extenderse también a ella?

### 14. NUEVA (25-ago-2026) — Aclarar nombre: nuestro "Plan diferenciado" es el "Electivos" del colegio

**Contexto**: la modalidad que en `ofertas_no_regulares` llamamos
`"Plan diferenciado"` (3°/4° medio, `grupo_simultaneidad` tipo
`3M-4M-G1/G2/G3`) en realidad corresponde a lo que el colegio llama
**"Electivos"** (`Elect-G1/G2/G3` en la hoja `Electivos` del archivo
nuevo) — no a la categoría curricular MINEDUC formal "Formación
Diferenciada" (18 horas obligatorias, parte del Subtotal de 3°/4° medio,
según `BASES Curriculares`). Los números ya calzan
(`bloques_semanales=6` por grupo coincide exacto con el patrón real de 3
sesiones/semana × 2 bloques), así que no es un bug — es una diferencia de
nombres que puede confundir al comparar contra el documento formal.

**Pregunta concreta**: ¿confirmas que lo que el documento llama RCP.05
("Plan Diferenciado") corresponde a lo que el colegio llama "Electivos"
en su planilla? Si no, hay que revisar si son dos cosas distintas que
estamos mezclando.

---

## Seguimiento pendiente tras la reunión del 25-ago-2026

De los 14 ítems de este documento, quedaron **✅ resueltos** el 3, 3b y 8
(y el 7 con una inclinación fuerte hacia "no hace falta el dato").

**Actualización 25-ago-2026 (segunda pasada, tras revisar el horario real
completo)**: la pregunta **5 pasó a ser la más urgente de todas** — no es
un tema metodológico, es el único paso que falta para saber si el solver
funciona en la práctica (ver detalle en la pregunta 5 y en
sugerencias_y_cambios.md §1.14). Las preguntas 1 y 2 ya NO necesitan una
decisión de diseño nueva por ahora: el dato real prueba que son
alcanzables, y lo único pendiente es correr SBOA de verdad para
confirmarlo — quedan "en espera de la respuesta a la pregunta 5", no
abiertas de forma independiente.

Orden actualizado: **5 primero** (ejecutar la corrida real — 5 minutos de
alguien con acceso al servidor, ya todo configurado), y con ese resultado
en mano, revisar **1 y 2** (probablemente se cierren solas si SBOA sí
encuentra factibilidad). En paralelo, sin depender de nada: **13 y 14**
(rápidas de confirmar, solo necesitan un sí/no), y el resto (4, 6, 9, 10,
11, 12) para una siguiente conversación o por correo.
