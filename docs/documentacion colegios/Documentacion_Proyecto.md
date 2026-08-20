# Documentación del Proyecto — Horarios Escolares

> **Documento consolidado** (agosto 2026): concentra en un solo archivo toda la
> documentación de **diseño y planteamiento teórico** del problema —
> literatura relacionada, el modelo matemático completo (conjuntos,
> parámetros, variables, función objetivo y las 31 restricciones formales),
> el razonamiento de solución que llevó a la arquitectura implementada, y una
> explicación en lenguaje simple de cada restricción. Reemplaza a los
> archivos que existían por separado (`Estado_del_Arte.md`,
> `Modelo.md`, `Restricciones.md`, `Restricciones_Explicadas_Simple.md`,
> `Planteamiento_Solucion.md`) — se conservaron íntegros, solo unidos en un
> solo lugar (`Restricciones.md` no se incluyó aparte porque su contenido
> era, literalmente, un extracto idéntico de la sección 5.5 de `Modelo.md`).
>
> **Este documento es DISEÑO, no implementación.** Para saber qué está
> realmente implementado en código hoy, cómo se mapea cada restricción a un
> módulo/función concreto, qué limitaciones existen en la implementación
> actual y cómo correr/verificar el solver, ver
> [`solverImplementacion.md`](./solverImplementacion.md) — ese documento se
> mantiene aparte a propósito porque se actualiza junto con el código, cada
> vez que cambia algo del solver.

## Índice general

1. [Parte I — Estado del arte](#parte-i--estado-del-arte) — literatura relacionada, dónde se ubica este problema en el campo de *timetabling*, qué se investigó en Chile y qué no.
2. [Parte II — Modelo matemático completo](#parte-ii--modelo-matemático-completo) — el modelamiento formal: contexto regulatorio chileno, conjuntos, parámetros, variables, función objetivo y las 31 restricciones (26 duras + 5 blandas) con su formulación algebraica completa.
3. [Parte III — Planteamiento de la solución](#parte-iii--planteamiento-de-la-solución) — clasificación teórica del problema, qué significa factible/infactible, la descomposición en niveles (Grupo A/B/C) y la codificación por prioridades que terminó siendo la arquitectura real del decodificador.
4. [Parte IV — Restricciones explicadas de forma simple](#parte-iv--restricciones-explicadas-de-forma-simple) — cada una de las 31 restricciones de la Parte II, en palabras simples + pseudocódigo + ejemplo concreto, para quien no necesite la notación formal completa.

---


# Parte I — Estado del arte

> **Nota metodológica**: todo lo que aparece aquí fue verificado con búsquedas reales (no inventado desde memoria de entrenamiento). Cuando no pude confirmar autores/año exactos desde el snippet de búsqueda, lo dejo explícito y te dejo el link para que lo confirmes tú mismo al leerlo — mejor eso que arriesgar una cita mal atribuida en una tesis. Fecha de esta revisión: agosto 2026.
>
> Referencias cruzadas: [Parte II — Modelo matemático completo](#parte-ii--modelo-matemático-completo), [Parte II, §5.5 — Restricciones](#55-restricciones), [Parte III — Planteamiento de la solución](#parte-iii--planteamiento-de-la-solución).

## Contenido

1. [Cómo se llama este problema en la literatura](#1-cómo-se-llama-este-problema-en-la-literatura)
2. [Taxonomía de problemas de horarios: tipos, similitudes y diferencias](#2-taxonomía-de-problemas-de-horarios-tipos-similitudes-y-diferencias)
3. [Palabras clave para seguir buscando](#3-palabras-clave-para-seguir-buscando)
4. [Surveys y revisiones — para entender la naturaleza del problema](#4-surveys-y-revisiones--para-entender-la-naturaleza-del-problema)
5. [Formatos y bancos de instancias de referencia](#5-formatos-y-bancos-de-instancias-de-referencia)
6. [Técnicas de solución en la literatura](#6-técnicas-de-solución-en-la-literatura)
7. [Lo más cercano a nuestro objetivo: compactación y minimización de huecos docentes](#7-lo-más-cercano-a-nuestro-objetivo-compactación-y-minimización-de-huecos-docentes)
8. [Asignación docente–asignatura (Nivel 1 de nuestro planteamiento)](#8-asignación-docenteasignatura-nivel-1-de-nuestro-planteamiento)
9. [Software y solvers ya desarrollados con acceso real](#9-software-y-solvers-ya-desarrollados-con-acceso-real)
10. [Trabajos realizados con horarios chilenos — profundización](#10-trabajos-realizados-con-horarios-chilenos--profundización)
11. [Lo que NO encontramos — y por qué eso importa para la tesis](#11-lo-que-no-encontramos--y-por-qué-eso-importa-para-la-tesis)
12. [Tabla resumen](#12-tabla-resumen)
13. [Por dónde empezar a leer](#13-por-dónde-empezar-a-leer)

---

## 1. Cómo se llama este problema en la literatura

Nuestro modelo no tiene un único nombre en la literatura — es una mezcla de varias líneas de investigación que conviene distinguir para buscar bien:

- **School Timetabling Problem (STP)** / **High School Timetabling Problem (HSTP)**: el nombre general para "armar la grilla horaria de un colegio". Es donde vive casi todo lo que necesitamos.
- **Class-Teacher Timetabling / Teacher Timetabling Problem**: la subfamilia enfocada específicamente en el lado del profesor (jornada, huecos, carga), más cercana a nuestra función objetivo (minimizar permanencia física).
- **Curriculum-Based Course Timetabling (CB-CTT)**: nace de universidades, pero comparte la lógica de "currículum exacto por programar" (nuestras RCP.01/RCP.02).
- **Educational Timetabling**: el paraguas que junta school + university + exam timetabling — útil para búsquedas amplias.
- Términos que **no** aplican aquí pero aparecen mezclados en buscadores: *Examination Timetabling* (horarios de exámenes, otra familia) y *Nurse Rostering* (turnos de enfermería — comparte técnicas pero no el dominio).

## 2. Taxonomía de problemas de horarios: tipos, similitudes y diferencias

Para ubicar bien nuestro problema conviene dar un paso atrás y ver **todo el mapa de problemas de "horarios"** que existe en la literatura de investigación de operaciones — no todos se llaman "timetabling", y no todos comparten la misma estructura, aunque a menudo se estudian juntos.

### 2.1 La definición unificadora

El trabajo de referencia que junta todo esto bajo un mismo paraguas conceptual es:

> **Wren, A. (1996). "Scheduling, Timetabling and Rostering — A Special Relationship?"** En *Practice and Theory of Automated Timetabling*, Lecture Notes in Computer Science, Vol. 1153, pp. 46–75.
> [Semantic Scholar](https://www.semanticscholar.org/paper/Scheduling,-Timetabling-and-Rostering-A-Special-Wren/c37c3e63ad47119900cf6ccea517aa1784c3c430) · [Springer](https://link.springer.com/chapter/10.1007/3-540-61794-9_51)

Wren define *timetabling* así: *"the allocation, subject to constraints, of given resources to objects being placed in space time, in such a way as to satisfy as nearly as possible a set of desirable objectives"* — la asignación, sujeta a restricciones, de recursos dados a objetos ubicados en el espacio-tiempo, de forma de satisfacer lo mejor posible un conjunto de objetivos deseables. Esta única frase describe por igual un horario de colegio, un turno de enfermería o un calendario de torneo deportivo — por eso se estudian como una misma familia de problemas.

### 2.2 Los grandes dominios (según PATAT)

**PATAT** (*Practice and Theory of Automated Timetabling*) es la conferencia internacional de referencia del campo — bienal, con ediciones que llegan a 2026. Reconoce oficialmente estos grandes dominios de aplicación bajo el mismo paraguas metodológico:

| Dominio | Qué se asigna | Ejemplo típico |
|---|---|---|
| **Educational Timetabling** | Clases/exámenes a bloques horarios | Nuestro problema vive aquí |
| **Employee Rostering** | Turnos de personal a empleados | Enfermería, call centers |
| **Sports Timetabling** | Partidos a fechas/jornadas | Ligas deportivas, torneos |
| **Transport Timetabling** | Servicios a horarios/tripulaciones | Buses, trenes, tripulación aérea |
| **Healthcare Timetabling** | Turnos/pabellones a personal médico | Quirófanos, guardias |

[PATAT — Working Group on Automated Timetabling](https://patat.cs.kuleuven.be/node?page=1)

Dentro de **Educational Timetabling** hay 3 sub-familias clásicas, y es importante no confundirlas entre sí:

- **School / High School Timetabling** — el nuestro. Un mismo profesor y un mismo curso deben coincidir en el tiempo, y el patrón se repite idéntico semana a semana.
- **(University) Course Timetabling** — similar, pero típicamente sin el acoplamiento rígido "un profesor de planta por asignatura durante todo el año"; suele enfocarse en minimizar conflictos de estudiantes y uso de salas.
- **Examination Timetabling** — asignar exámenes a bloques y salas de forma que ningún estudiante tenga dos exámenes a la vez, y que queden lo más espaciados posible en el tiempo. Es un evento único por periodo de evaluación, no cíclico semanal.

> *"Course timetabling usually schedules each course into precisely one room, while exam timetabling can allocate multiple exams in the same room... [en exámenes] the task is to assign examinations to a limited number of timeslots and rooms such that no student has more than one exam at a time, and each student's exams should be spread out in time as much as possible."*

### 2.3 Comparación entre familias: similitudes y diferencias

| Dimensión | School/HS Timetabling (el nuestro) | University Course TT | Examination TT | Nurse/Personnel Rostering | Sports Timetabling | Job Shop Scheduling* |
|---|---|---|---|---|---|---|
| **Recurso "doble"** que debe coincidir | Profesor **y** curso a la vez | Profesor, sala y grupo de estudiantes | Sala y estudiante (no necesariamente profesor) | Personal con una habilidad/skill específica | Dos equipos entre sí | Máquina y tarea |
| **Granularidad temporal** | Bloques fijos de ~45 min, repetidos toda la semana | Bloques semanales, menos rígidos en repetición | Bloques de examen, sin repetición (evento único) | Turnos de 8-12h, horizonte de varias semanas | Fechas/jornadas completas, toda una temporada | Tiempo continuo, sin grilla fija |
| **Patrón cíclico** | Sí — la misma semana se repite todo el año | Sí, por semestre | No — es un evento puntual por periodo de evaluación | No necesariamente — horizonte rodante | Sí, pero a escala de temporada (rondas) | No — cada lote de trabajos es distinto |
| **Objetivo típico dominante** | Cobertura curricular exacta (y en nuestro caso: compactación docente) | Minimizar conflictos de estudiantes / uso de salas | Espaciar exámenes / evitar choques | Equidad + preferencias + cobertura de turnos | Balance local/visitante, distancia de viaje | Minimizar el *makespan* (tiempo total) |
| **Restricciones características** | Habilitación docente, jornada laboral, simultaneidad de electivas | Capacidad de sala, disponibilidad docente | No dos exámenes del mismo alumno en paralelo | Horas de descanso mínimas, habilidades, contrato | No repetir rival en fechas consecutivas, equilibrio de partidos | Precedencia entre tareas, exclusividad de máquina |

<small>* Job Shop Scheduling no es estrictamente un problema de *timetabling* en el sentido de PATAT/Wren (no involucra personas ni instituciones educativas/laborales), pero se incluye porque comparte la estructura matemática de "asignar recursos a slots de tiempo" y es el antecedente clásico de investigación de operaciones del que el propio *timetabling* tomó prestadas muchas técnicas (CP, MIP, reglas de despacho).</small>

**Lo que comparten todas estas familias** (por qué se estudian juntas en PATAT y con el mismo arsenal de técnicas):
- Estructura común: recursos × slots de tiempo, sujeta a restricciones **duras** (inquebrantables) y **blandas** (preferencias) — la misma distinción que usamos en nuestras 26+5 restricciones.
- Complejidad NP-Hard en casi todas sus variantes no triviales.
- El mismo arsenal de técnicas de solución se reutiliza entre familias con adaptaciones: programación por restricciones, programación entera mixta, metaheurísticas (GA, SA, TS, PSO), hiper-heurísticas.
- Cultura de *benchmarks* y competencias compartida: el ITC (International Timetabling Competition) ha tenido ediciones para exámenes, cursos universitarios y colegios; existen competencias equivalentes específicas para *nurse rostering* (INRC) y para *sports timetabling* (ITC2021).

**Lo que las distingue realmente** (más allá de la superficie): el **acoplamiento de recursos**. En horarios escolares, dos recursos (docente y curso) deben estar libres *simultáneamente* — eso es lo que hace que RLE.01 y RLE.02 sean, en el fondo, la misma restricción aplicada a dos "lados" distintos del mismo evento. Muchas otras familias no tienen este acoplamiento doble tan rígido (un examen no necesita que un profesor específico esté libre; un turno de enfermería no necesita que un "curso" esté libre). Esa es la característica estructural que hace a los horarios escolares particularmente restrictivos.

### 2.4 Dónde se ubica exactamente nuestro problema

Nuestro modelo cae dentro de **School / High School Timetabling**, específicamente en la sub-variante **Class-Teacher Timetabling orientada a compactación docente**, con una capa adicional que ninguna instancia internacional (XHSTT/ITC) modela tal cual: el marco normativo laboral y curricular **chileno específico** (Estatuto Docente, proporción 65% lectivo, Jornada Escolar Completa, Plan Diferenciado de 27 asignaturas). Esa combinación —familia de problema bien estudiada + objetivo poco común dentro de ella (compactación como objetivo *principal*, no secundario) + marco regulatorio específico no modelado antes— es la posición exacta de esta tesis dentro del mapa general (ver también sección 11).

## 3. Palabras clave para seguir buscando

**En inglés (la mayoría de la literatura está aquí):**
- `school timetabling problem`, `high school timetabling`, `class-teacher timetabling`
- `curriculum-based course timetabling`, `CB-CTT`
- `teacher gaps minimization`, `schedule compactness`, `idle time minimization timetabling`
- `teacher workload assignment`, `generalized assignment problem timetabling`
- `XHSTT`, `ITC2011`, `ITC2007`, `Udine benchmark`
- `metaheuristics timetabling`, `hyper-heuristics timetabling`
- `constraint programming school timetabling`, `mixed integer programming timetabling`
- `graph colouring timetabling`, `Dsatur exam timetabling`
- `particle swarm optimization timetabling`, `genetic algorithm timetabling`, `simulated annealing timetabling`, `tabu search timetabling`, `variable neighborhood search timetabling`
- `nurse rostering problem`, `sports timetabling`, `personnel rostering` (para entender familias vecinas, no para nuestro problema directamente)

**En español (más escaso, pero existe — sobre todo en Chile/Latinoamérica):**
- `programación de horarios escolares`, `asignación de horarios docentes`
- `optimización de horarios universitarios`, `algoritmo genético horarios`
- `Estatuto Docente jornada laboral`, `Jornada Escolar Completa`, `carga horaria docente Chile`
- `generación de horarios académicos`, `asignación de salas horarios`

## 4. Surveys y revisiones — para entender la naturaleza del problema

Estos son los que conviene leer **primero**, antes que cualquier paper técnico específico, porque mapean todo el campo:

- **Pillay, N. (2014). "A survey of school timetabling research."** *Annals of Operations Research*, 218(1), 261–293. — El survey clásico de referencia específicamente sobre *school* timetabling (no universitario). Repasa formulaciones, técnicas de solución y datasets públicos, y propone líneas de investigación futura.
  [Springer](https://link.springer.com/article/10.1007/s10479-013-1321-8) · [ResearchGate](https://www.researchgate.net/publication/257516297_A_survey_of_school_timetabling_research)

- **Ceschia, S., Di Gaspero, L., & Schaerf, A. (2023). "Educational timetabling: Problems, benchmarks, and state-of-the-art results."** *European Journal of Operational Research*, 308(1), 1–18. DOI: [10.1016/j.ejor.2022.07.011](https://doi.org/10.1016/j.ejor.2022.07.011) — El survey más reciente y completo que encontramos. Identifica 6 "formulaciones estándar" del problema, revisa los datasets de referencia disponibles, y reporta el estado del arte de resultados (calidad de soluciones, técnicas, tiempos de cómputo) en cada uno. Muy útil para saber **contra qué comparar** si algún día armamos una instancia benchmark propia.
  [REPEC / abstract](https://ideas.repec.org/a/eee/ejores/v308y2023i1p1-18.html)

- **"Systematic Literature Review of Metaheuristic Methodologies for High School Timetabling Problem"** — revisión sistemática reciente centrada específicamente en metaheurísticas para HSTP. *(No pude confirmar autores/año exactos desde el snippet — revisar en la fuente antes de citarlo formalmente.)*
  [ResearchGate](https://www.researchgate.net/publication/364582707_Systematic_Literature_Review_of_Metaheuristic_Methodologies_for_High_School_Timetabling_Problem)

- **"A Systematic Literature Review of Metaheuristic Algorithms for Course, Exam and School Timetabling"** — revisión sistemática aún más reciente (aparece indexada con un número de publicación muy alto, sugiriendo 2024-2025), cubre las 3 familias de timetabling educativo. *(Mismo caveat: confirmar autores/año en la fuente.)*
  [ResearchGate](https://www.researchgate.net/publication/400866154_A_Systematic_Literature_Review_of_Metaheuristic_Algorithms_for_Course_Exam_and_School_Timetabling)

## 5. Formatos y bancos de instancias de referencia

Esto es clave para la pregunta que quedó abierta en la Parte III (Planteamiento de la solución) de este documento (§8, pregunta 5: "¿tienes una instancia de referencia?") — **sí existen instancias reales, de colegios reales, ya publicadas y en formato estándar**:

- **XHSTT** — formato XML común para instancias de *high school timetabling*, creado en 2009 por un grupo liderado por **Gerhard Post**, con datasets de colegios reales de al menos 8-10 países. Es el formato "de facto" del campo — si eventualmente queremos comparar nuestro modelo con instancias reales de otros países (aunque tengan restricciones distintas a las chilenas), es por acá.
  [HSTT Project — Universidad de Twente](https://www.utwente.nl/en/eemcs/dmmp/hstt/) · ["XHSTT: An XML archive for high school timetabling problems in different countries"](https://www.researchgate.net/publication/51985603_XHSTT_An_XML_archive_for_high_school_timetabling_problems_in_different_countries)

- **International Timetabling Competition — ITC2011** (tercera competencia internacional, patrocinada por PATAT/EventMAP): 35 instancias reales de colegios de 10 países, en formato XHSTT. Sirve como termómetro de qué tan buenas son las soluciones "estado del arte" actuales.
  [Overview oficial](https://www.utwente.nl/en/eemcs/dmmp/hstt/itc2011/overview/) · [The Third International Timetabling Competition (paper)](https://www.researchgate.net/publication/257516108_The_Third_International_Timetabling_Competition)

- **Udine benchmark (Curriculum-Based Course Timetabling)** — usado en el *Track 3* del ITC2007 (universidades, no colegios, pero comparte la lógica de "carga curricular exacta" de nuestras RCP.01/02). Mantenido por Di Gaspero/Schaerf (Universidad de Udine, Italia).
  [Curriculum based course timetabling: New solutions to Udine benchmark instances](https://www.researchgate.net/publication/220461816_Curriculum_based_course_timetabling_New_solutions_to_Udine_benchmark_instances)

> ⚠️ Ninguna de estas instancias reales va a calzar con el marco regulatorio chileno específico (Estatuto Docente, JEC, Plan Diferenciado) — pero pueden servir de referencia de **escala** (cuántos profesores/cursos/bloques tienen instancias "reales" típicas) para diseñar nuestro propio caso de prueba, y de referencia de **calidad de solución** para saber si nuestra métrica de permanencia es razonable comparada con otras métricas de compactación ya estudiadas.

## 6. Técnicas de solución en la literatura

Organizado por familia, con lo que encontramos de cada una:

**Métodos exactos (MIP / Programación por Restricciones)**
- ["Integer programming techniques for educational timetabling"](https://www.sciencedirect.com/science/article/abs/pii/S0377221717302242) — ScienceDirect.
- ["Mathematical models and algorithms for a high school timetabling problem"](https://www.sciencedirect.com/science/article/abs/pii/S0305054815000428) — ScienceDirect.
- ["Integer programming for the generalized high school timetabling problem"](https://dl.acm.org/doi/abs/10.1007/s10951-014-0405-x) — *Journal of Scheduling*.
- Implementación práctica con **Google OR-Tools CP-SAT** aplicada a un caso real de colegio — buen punto de partida técnico si en algún momento queremos prototipar el chequeo de factibilidad de la sección 6.7 de la Parte III (Planteamiento de la solución) de este documento.
  [School Timetabling with Constraint Programming (Medium)](https://medium.com/suboptimally-speaking/school-timetabling-with-constraint-programming-495f1126c28d)

**Metaheurísticas clásicas (SA, TS, VNS, GA)**
- ["A fix-and-optimize heuristic for the high school timetabling problem"](https://www.sciencedirect.com/science/article/pii/S0305054814001816) — combina programación entera con *fix-and-optimize* y *variable neighborhood descent*, descomponiendo por clase/docente/día — muy relacionado con la descomposición en niveles que propusimos en la Parte III (Planteamiento de la solución) de este documento §5.
- ["diversification strategy for high school timetabling problem"](https://arxiv.org/pdf/1309.3285) — arXiv, de acceso abierto.
- ["A Comparative Study of Modern Heuristics on the School Timetabling Problem"](https://www.mdpi.com/1999-4893/8/3/723) — *Algorithms* (MDPI), 8(3):723, 2015. **Acceso abierto**.

**Hiper-heurísticas**
- Burke, E., Hart, E., Kendall, G., Newall, J., Ross, P., & Schulenburg, S. (2003). "Hyper-heuristics: an emerging direction in modern search technology." En *Handbook of Metaheuristics*. — El texto fundacional del concepto.
- Burke, E. K., McCollum, B., Meisels, A., Petrovic, S., & Qu, R. (2007). "A graph-based hyper-heuristic for educational timetabling problems." *European Journal of Operational Research*. [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0377221705006387)
- ["A review of hyper-heuristics for educational timetabling"](https://link.springer.com/article/10.1007/s10479-014-1688-1) — *Annals of Operations Research*.

**Metaheurísticas bio-inspiradas / de enjambre** (línea directamente emparentada con el framework de este repositorio, que hoy usa SBOA)
- ["Using particle swarm optimization to solve effectively the school timetabling problem"](https://link.springer.com/article/10.1007/s00500-012-0809-5) — *Soft Computing* (Springer).
- ["An Effective Local Particle Swarm Optimization-Based Algorithm for Solving the School Timetabling Problem"](https://www.mdpi.com/1999-4893/16/6/291) — *Algorithms* (MDPI), 16(6):291, 2023. **Acceso abierto**.
- ["A genetic algorithm approach to school timetabling"](https://www.researchgate.net/publication/233671156_A_genetic_algorithm_approach_to_school_timetabling) — referencia clásica de AG aplicado a school timetabling.

## 7. Lo más cercano a nuestro objetivo: compactación y minimización de huecos docentes

Esta es la sección más importante para nosotros, porque nuestra función objetivo (minimizar $Perm_d^{Fis}$, la permanencia física) **no es la más común** en la literatura — la mayoría de los papers optimizan cobertura curricular o satisfacción de preferencias, y tratan la compactación como una restricción blanda secundaria (igual que nosotros hacemos con RPE.01). Aun así, encontramos evidencia consistente de que este es un criterio de calidad reconocido y con nombre propio:

> De los resultados de búsqueda: *"Two compactness requirements must be met on a teacher's schedule: the minimization of working days and the avoidance of idle timeslots... the teachers' gaps criterion checks whether there are idle hours between teaching hours of each teacher."*

Esto confirma que "minimizar huecos del profesor" es un criterio de calidad **ya estudiado y con nombre** en la literatura (a veces llamado *teacher gaps*, *idle time*, o *compactness*) — lo que cambia en nuestro caso es que lo elevamos a **objetivo principal** en vez de dejarlo como criterio secundario, y que lo combinamos con el marco legal chileno específico (jornada docente, Estatuto Docente, JEC) — eso sí parece ser un ángulo poco explorado (ver sección 11).

Papers relevantes ya listados arriba que tocan esto directamente: *fix-and-optimize heuristic* (§6), *Mathematical models and algorithms for a high school timetabling problem* (§6), y el survey de Ceschia/Di Gaspero/Schaerf (§4) que cataloga la compactación como una de las "formulaciones estándar".

## 8. Asignación docente–asignatura (Nivel 1 de nuestro planteamiento)

Relacionado con la descomposición en niveles que propusimos (§5 de la Parte III (Planteamiento de la solución) de este documento: "¿quién dicta qué?" antes de "¿cuándo?"):

- El **"class-teacher model"** es la formulación clásica de este sub-problema (quién enseña cada asignatura-curso), con raíces en teoría de grafos/matching bipartito.
  ["A generalized class–teacher model for some timetabling problems"](https://www.sciencedirect.com/science/article/abs/pii/S0377221701003423) — EJOR.
- ["Educational timetabling problem with teaching load assignment using preferences and compactness"](https://www.researchgate.net/publication/384768488_Educational_timetabling_problem_with_teaching_load_assignment_using_preferences_and_compactness) — combina justamente carga docente **y** compactación, muy cerca de nuestro enfoque. *(Reciente — confirmar autores en la fuente.)*
- ["TEACHER TIMETABLING AND WORKLOAD ALLOCATION IN NEW SECONDARY EDUCATION SYSTEM"](https://www.researchgate.net/publication/397697530_TEACHER_TIMETABLING_AND_WORKLOAD_ALLOCATION_IN_NEW_SECONDARY_EDUCATION_SYSTEM) — muy reciente (número de publicación sugiere 2025). *(Confirmar autores en la fuente.)*
- Confirmado por búsqueda general: el "Teacher Assignment Problem" se describe en la literatura como un problema de asignación combinatoria donde se busca cubrir todas las asignaturas sin sobre/sub-cargar a ningún docente — coincide con nuestra lectura de esta etapa como un *Generalized Assignment Problem* en la Parte III (Planteamiento de la solución) de este documento §6.3.

## 9. Software y solvers ya desarrollados con acceso real

Estos son solvers **reales, funcionando, de código abierto**, a los que sí podríamos acceder para estudiar su arquitectura o incluso probarlos:

- **FET (Free Timetabling Software)** — desarrollado por Liviu Lalescu, licencia AGPLv3, código abierto. Pensado específicamente para colegios (no solo universidades). Resuelve horarios complejos típicamente en 5-20 minutos.
  [Sitio oficial](https://lalescu.ro/liviu/fet/) · [Wikipedia](https://en.wikipedia.org/wiki/FET_(timetabling_software)) · [SourceForge](https://sourceforge.net/projects/fet-timetabling/)

- **KHE (High School Timetabling Engine)** — librería en C, de código abierto, escrita por **Jeffrey Kingston** (2010-2012), diseñada específicamente para el formato XHSTT. Es la base de varios solvers que compitieron en el ITC2011. Si algún día queremos prototipar sobre instancias reales de XHSTT, este es el motor de referencia del campo.
  [Sitio oficial de KHE](http://jeffreykingston.id.au/khe/) · ["The KHE High School Timetabling Engine" (paper)](https://www.semanticscholar.org/paper/The-KHE-High-School-Timetabling-Engine-Kingston/a9e8c1ae3c3e32b1b1cbc7c1a178ff1e337441c2)

- **UniTime** — sistema de código abierto (Apereo Foundation), pensado para educación superior más que colegios, pero con arquitectura de scheduling distribuido que puede servir como referencia de diseño de sistema (no necesariamente del modelo matemático).
  [Apereo Foundation](https://www.apereo.org/programs/software/unitime)

- **GOAL solver** — solver híbrido de búsqueda local para high school timetabling, publicado en *Annals of Operations Research*, con buenos resultados en instancias ITC.
  [Springer](https://link.springer.com/article/10.1007/s10479-014-1685-4)

## 10. Trabajos realizados con horarios chilenos — profundización

Este es un hallazgo importante en sí mismo: **casi toda la producción académica chilena indexada que encontramos sobre optimización de horarios es de nivel universitario (salas + cursos), no de horarios escolares K-12 con las particularidades de JEC/Estatuto Docente.** Vale la pena tenerlo muy claro porque refuerza el argumento de novedad de la tesis (ver también §11).

### 10.1 Horarios universitarios chilenos (la mayoría de lo que existe)

- **Hernández Campos, R. A. (2008). "Programación de Horarios de Clases y Asignación de Salas en la Facultad de Ingeniería."** Tesis de Magíster, Universidad de Chile, Facultad de Ciencias Físicas y Matemáticas (profesor guía: Pablo Rey Sosa). Publicado también como artículo en la Revista Ingeniería de Sistemas (RIS) de la misma universidad. Implementa 3 enfoques de programación lineal entera (modelo único integrado; dos modelos secuenciales horario→sala; y un modelo unificado con "grupos de bloques horarios" de 1-3 períodos semanales), todos resueltos en menos de una hora de cómputo.
  ⚠️ **Precisión**: el caso de estudio real es la **Facultad de Ingeniería de la Universidad Diego Portales (UDP)** — la tesis se presentó y se graduó en la Universidad de Chile, pero los datos y el problema resuelto son de la UDP, no de la propia U. de Chile.
  [PDF — Revista Ingeniería de Sistemas, U. de Chile](https://www.dii.uchile.cl/~ris/RISXXII/horariosUDP_RISVersion%20FINAL.pdf) · [Repositorio Académico U. de Chile](https://repositorio.uchile.cl/handle/2250/103046)

- **"Generación de horarios académicos en INACAP utilizando algoritmos genéticos."** Universidad de Chile, Facultad de Ciencias Físicas y Matemáticas — memoria de título que aplica algoritmos genéticos a un caso real: INACAP, una institución de educación técnico-profesional chilena con múltiples sedes. Buen ejemplo concreto de AG aplicado a un caso real chileno (aunque de educación superior técnica, no escolar).
  [PDF — Repositorio Académico U. de Chile](https://repositorio.uchile.cl/bitstream/2250/131197/1/Generaci%C3%B3n-de-horarios-acad%C3%A9micos-en-INACAP-utilizando-algoritmos-gen%C3%A9ticos.pdf)

- **"Modelos de optimización para la programación de horarios y asignación de salas de clase en universidades."** Universidad de Chile — otra memoria/tesis sobre el mismo tema a nivel universitario.
  [Repositorio Académico U. de Chile](https://repositorio.uchile.cl/handle/2250/116603)

- Trabajo de tesis del **Departamento de Informática, Universidad Técnica Federico Santa María (UTFSM)** sobre programación de horarios — *(título exacto no confirmado desde el snippet de búsqueda; revisar directamente en la fuente).*
  [Repositorio UTFSM](https://repositorio.usm.cl/server/api/core/bitstreams/ffbd3a52-54fe-4e2c-9d3e-d4e93682dcd7/content)

- **"Algoritmo de tipo Búsqueda Tabú para..."** — publicado en Redalyc, con participación de la **Universidad Católica de la Santísima Concepción**, sobre horarios universitarios *vespertinos* (jornada nocturna/vespertina, un caso particular de la educación superior chilena).
  [PDF — Redalyc](https://www.redalyc.org/pdf/4977/497779321002.pdf)

### 10.2 El antecedente latinoamericano más directamente conectado (no es chileno)

- **Suárez-Chilma, V. F., Guerrero Aguirre, Á., & Castrillón Gómez, O. D. (2013). "Programación de Horarios Escolares basados en Ritmos Cognitivos usando un Algoritmo Genético de Clasificación No-dominada, NSGA-II."** *Información Tecnológica*, 24(1), 103–114. DOI: [10.4067/S0718-07642013000100012](https://www.scielo.cl/scielo.php?script=sci_arttext&pid=S0718-07642013000100012)
  [ResearchGate](https://www.researchgate.net/publication/262439341_Programacion_de_Horarios_Escolares_basados_en_Ritmos_Cognitivos_usando_un_Algoritmo_Genetico_de_Clasificacion_No-dominada_NSGA-II) · [SciELO Chile](https://www.scielo.cl/scielo.php?script=sci_arttext&pid=S0718-07642013000100012)
  ⚠️ **Corrección importante**: la revista (*Información Tecnológica*) es chilena, pero el caso de estudio es un **colegio público de Colombia** — no es un antecedente chileno, es el antecedente **latinoamericano** más directamente conectado a nuestro modelo. Usa ritmos cognitivos de los estudiantes como criterio dentro de una optimización multi-objetivo (NSGA-II), exactamente la idea pedagógica detrás de nuestra restricción blanda RPE.02 (preferencia de asignaturas exigentes en la mañana). Los autores reportan una reducción de la "mortalidad académica" (repitencia/fracaso) en los cursos programados según ritmos cognitivos frente a los programados de forma tradicional — vale la pena comparar su formulación de "ritmo cognitivo" contra nuestros parámetros $LM_a$/$PM_p$.

Con esta corrección, **no encontramos ningún antecedente que aplique optimización formal a horarios escolares K-12 dentro de Chile específicamente** — el caso chileno más cercano en el nivel escolar sigue sin aparecer en la literatura indexada revisada, lo que refuerza aún más el argumento de novedad de la sección 11.

### 10.3 Contexto regulatorio de la Jornada Escolar Completa (JEC)

Más allá de trabajos de optimización propiamente tales, encontramos documentación oficial de política pública sobre la JEC que **confirma y respalda** varios parámetros que ya usa la Parte II (Modelo matemático completo) de este documento (duración de bloque $\mathcal{t}=45$ min, régimen $\rho_c$, horas semanales mínimas):

- **["Jornada escolar completa en Chile"](https://bibliotecadigital.mineduc.cl/handle/20.500.12365/18697)** — Biblioteca Digital MINEDUC (Chile).
- **["Jornada Escolar Completa Diurna: Material de apoyo para la formulación del proyecto"](https://bibliotecadigital.mineduc.cl/handle/20.500.12365/18712)** — MINEDUC, orientaciones oficiales para que los colegios construyan su proyecto JEC — podría contener orientaciones operativas directamente relevantes para nuestros supuestos de modelamiento (sección 6 de la Parte II (Modelo matemático completo) de este documento).
- **["Tiempo y aprendizajes: Jornada Escolar completa en Chile"](https://repositorio.minedu.gob.pe/bitstream/handle/20.500.12799/6540/Tiempo%20y%20aprendizajes%20Jornada%20Escolar%20completa%20en%20Chile.pdf?sequence=1&isAllowed=y)** — curiosamente publicado por el repositorio del Ministerio de Educación **de Perú**, analizando el caso chileno desde afuera — una mirada externa/comparada que puede ser útil para la introducción de la tesis (cómo ve la región el modelo JEC chileno).
- Confirmado por búsqueda general: la JEC se implementó en 1997, exige 38 horas semanales mínimas en básica (3°-8°) y 42 horas semanales en media, con bloques de 45 minutos — cifras que coinciden con los parámetros ya usados en nuestro modelo.

### 10.4 Conclusión de esta sección

Hay una **brecha clara**: Chile tiene investigación académica indexada razonablemente activa en optimización de horarios *universitarios* (salas + cursos), pero **no encontramos ningún trabajo chileno** que modele formalmente la optimización de horarios *escolares* K-12 bajo el marco JEC + Estatuto Docente. El antecedente latinoamericano más cercano en el nivel escolar (NSGA-II + ritmos cognitivos, §10.2) ni siquiera es chileno — es de un colegio colombiano — y además lo aborda desde una única dimensión pedagógica, no desde el marco regulatorio-laboral completo que trata esta tesis. Esto refuerza, con evidencia concreta de la revisión bibliográfica, el argumento de novedad de la sección 11.

## 11. Lo que NO encontramos — y por qué eso importa para la tesis

Esto es tan importante como lo que sí encontramos:

- **No encontramos ningún paper que modele explícitamente el marco regulatorio educacional chileno** (Estatuto Docente, proporción 65% lectivo/no-lectivo, JEC, Plan Diferenciado de 27 asignaturas, colación docente por continuidad laboral de 300 min) como restricciones formales de un modelo de optimización de horarios. La literatura internacional (XHSTT, ITC) tiene restricciones *análogas* pero no *idénticas* — cada país tiene su propio marco laboral/curricular.
- **No encontramos literatura que use "permanencia física" (o un equivalente exacto) como función objetivo principal** — la compactación aparece casi siempre como restricción blanda secundaria (como en nuestras RPE), no como el objetivo que se minimiza en primer lugar.
- **No encontramos NINGÚN trabajo chileno publicado que aborde horarios escolares K-12** con modelos de optimización formales — toda la producción académica chilena indexada que hallamos es de nivel universitario (§10.1). El único antecedente escolar/K-12 en español que encontramos (§10.2, ritmos cognitivos con NSGA-II) es de un colegio **colombiano**, no chileno, y tampoco cubre el marco laboral docente.
- Esto sugiere que el **ángulo específico de la tesis** —minimizar permanencia física docente como objetivo principal, bajo el marco regulatorio chileno completo, a nivel de Enseñanza Media— es una combinación genuinamente poco explorada, aunque cada pieza por separado (compactación de horario, marco legal docente, metaheurísticas de horarios, optimización de horarios en Chile a nivel universitario) sí está bien estudiada por separado. Vale la pena dejar esto explícito en la introducción/justificación de la tesis.

## 12. Tabla resumen

| Tipo | Título / recurso | Fuente | Utilidad principal |
|---|---|---|---|
| Fundacional | Scheduling, Timetabling and Rostering — A Special Relationship? (Wren, 1996) | PATAT / LNCS 1153 | Define el paraguas conceptual de todo el campo |
| Survey | A survey of school timetabling research (Pillay, 2014) | Annals of OR | Mapa general del campo |
| Survey | Educational timetabling: Problems, benchmarks, and state-of-the-art results (Ceschia, Di Gaspero, Schaerf, 2023) | EJOR | Formulaciones estándar + benchmarks + resultados SOTA |
| Survey | Systematic Literature Review... High School Timetabling | ResearchGate | Metaheurísticas específicas para HSTP |
| Formato/benchmark | XHSTT | HSTT Project (U. Twente) | Instancias reales de colegios, 8-10 países |
| Competencia | ITC2011 | HSTT Project | 35 instancias reales + resultados de referencia |
| Benchmark | Udine benchmark (CB-CTT) | Di Gaspero/Schaerf | Lógica de carga curricular exacta |
| Técnica | Fix-and-optimize heuristic for HSTP | Computers & OR | Descomposición por clase/docente/día |
| Técnica | Hyper-heuristics (Burke et al.) | Handbook of Metaheuristics / EJOR | Marco de hiper-heurísticas |
| Técnica | PSO para school timetabling (2 papers) | Soft Computing / Algorithms (MDPI) | Línea bio-inspirada, cercana a SBOA |
| Objetivo específico | Teacher gaps / compactness (varios) | Computers & OR, EJOR | Antecedente directo de nuestra FO |
| Nivel 1 | Generalized class-teacher model (de Werra) | EJOR | Formulación de asignación docente |
| Software | FET | lalescu.ro/liviu/fet | Solver abierto, listo para colegios |
| Software | KHE | jeffreykingston.id.au/khe | Motor de referencia para XHSTT |
| Chile — universitario | Horarios y salas, Fac. Ingeniería UDP (Hernández Campos, 2008, tesis U. de Chile) | U. de Chile / RIS | Antecedente metodológico chileno más citable |
| Chile — universitario | Horarios académicos INACAP con AG | U. de Chile | AG aplicado a caso real chileno |
| Latam — escolar (no Chile) | Horarios con ritmos cognitivos, colegio colombiano (NSGA-II) | Información Tecnológica / SciELO | Antecedente directo de RPE.02 |
| Chile — normativa | JEC — Biblioteca Digital MINEDUC | mineduc.cl | Respaldo oficial de parámetros del modelo |
| Normativa | Estatuto Docente / DT Chile | dt.gob.cl | Base legal ya usada en Modelo.md |

## 13. Por dónde empezar a leer

Sugerencia de orden, de más general a más específico:

1. **Wren (1996)** — para tener clara la taxonomía completa antes de sumergirse en un solo dominio.
2. **Pillay (2014)** y **Ceschia/Di Gaspero/Schaerf (2023)** — los dos surveys, para tener el mapa completo del campo de *educational timetabling*.
3. La sección de **XHSTT/ITC2011** — para entender qué tan "reales" y grandes son las instancias que se usan en la literatura internacional, y comparar mentalmente contra el tamaño esperado de un colegio chileno típico.
4. El paper de **ritmos cognitivos con NSGA-II** (Colombia, publicado en revista chilena) y la memoria de **Hernández Campos (2008, U. de Chile, caso UDP)** — lo más cercano a nuestro contexto regional, uno desde el ángulo pedagógico-escolar y el otro desde el ángulo metodológico-universitario.
5. Los papers de **compactación/teacher gaps** (sección 7) — el antecedente más directo de nuestra función objetivo.
6. Recién ahí, los papers de técnicas de solución específicas (metaheurísticas, hiper-heurísticas, CP) — cuando ya tengamos claro el "quién más ha intentado esto" y "qué tan bien les fue".

---

**Sources** (todas las páginas consultadas en esta búsqueda):
- [Wren 1996 — Scheduling, Timetabling and Rostering (Semantic Scholar)](https://www.semanticscholar.org/paper/Scheduling,-Timetabling-and-Rostering-A-Special-Wren/c37c3e63ad47119900cf6ccea517aa1784c3c430)
- [Wren 1996 (Springer)](https://link.springer.com/chapter/10.1007/3-540-61794-9_51)
- [PATAT — Working Group on Automated Timetabling](https://patat.cs.kuleuven.be/node?page=1)
- [Pillay 2014 (Springer)](https://link.springer.com/article/10.1007/s10479-013-1321-8)
- [Ceschia, Di Gaspero, Schaerf 2023 (REPEC)](https://ideas.repec.org/a/eee/ejores/v308y2023i1p1-18.html)
- [Systematic Literature Review — Metaheuristics HSTP (ResearchGate)](https://www.researchgate.net/publication/364582707_Systematic_Literature_Review_of_Metaheuristic_Methodologies_for_High_School_Timetabling_Problem)
- [Systematic Literature Review — Course/Exam/School (ResearchGate)](https://www.researchgate.net/publication/400866154_A_Systematic_Literature_Review_of_Metaheuristic_Algorithms_for_Course_Exam_and_School_Timetabling)
- [HSTT Project / XHSTT / ITC2011 (U. Twente)](https://www.utwente.nl/en/eemcs/dmmp/hstt/itc2011/)
- [XHSTT XML archive paper (ResearchGate)](https://www.researchgate.net/publication/51985603_XHSTT_An_XML_archive_for_high_school_timetabling_problems_in_different_countries)
- [The Third International Timetabling Competition (ResearchGate)](https://www.researchgate.net/publication/257516108_The_Third_International_Timetabling_Competition)
- [Curriculum based course timetabling — Udine benchmark (ResearchGate)](https://www.researchgate.net/publication/220461816_Curriculum_based_course_timetabling_New_solutions_to_Udine_benchmark_instances)
- [School Timetabling with Constraint Programming (Medium)](https://medium.com/suboptimally-speaking/school-timetabling-with-constraint-programming-495f1126c28d)
- [A fix-and-optimize heuristic for HSTP (ScienceDirect)](https://www.sciencedirect.com/science/article/pii/S0305054814001816)
- [Mathematical models and algorithms for HSTP (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0305054815000428)
- [Integer programming techniques for educational timetabling (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0377221717302242)
- [A Comparative Study of Modern Heuristics on STP (MDPI)](https://www.mdpi.com/1999-4893/8/3/723)
- [diversification strategy for HSTP (arXiv)](https://arxiv.org/pdf/1309.3285)
- [A graph-based hyper-heuristic for educational timetabling (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0377221705006387)
- [A review of hyper-heuristics for educational timetabling (Springer)](https://link.springer.com/article/10.1007/s10479-014-1688-1)
- [Using PSO for school timetabling (Springer)](https://link.springer.com/article/10.1007/s00500-012-0809-5)
- [Local PSO-based algorithm for STP (MDPI)](https://www.mdpi.com/1999-4893/16/6/291)
- [A genetic algorithm approach to school timetabling (ResearchGate)](https://www.researchgate.net/publication/233671156_A_genetic_algorithm_approach_to_school_timetabling)
- [A generalized class-teacher model (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0377221701003423)
- [Educational timetabling with teaching load assignment (ResearchGate)](https://www.researchgate.net/publication/384768488_Educational_timetabling_problem_with_teaching_load_assignment_using_preferences_and_compactness)
- [Teacher timetabling and workload allocation (ResearchGate)](https://www.researchgate.net/publication/397697530_TEACHER_TIMETABLING_AND_WORKLOAD_ALLOCATION_IN_NEW_SECONDARY_EDUCATION_SYSTEM)
- [FET — Free Timetabling Software](https://lalescu.ro/liviu/fet/)
- [FET (Wikipedia)](https://en.wikipedia.org/wiki/FET_(timetabling_software))
- [KHE — Home page](http://jeffreykingston.id.au/khe/)
- [The KHE High School Timetabling Engine (Semantic Scholar)](https://www.semanticscholar.org/paper/The-KHE-High-School-Timetabling-Engine-Kingston/a9e8c1ae3c3e32b1b1cbc7c1a178ff1e337441c2)
- [UniTime — Apereo Foundation](https://www.apereo.org/programs/software/unitime)
- [GOAL solver (Springer)](https://link.springer.com/article/10.1007/s10479-014-1685-4)
- [Categorisation of nurse rostering problems (Springer)](https://link.springer.com/article/10.1007/s10951-010-0211-z)
- [Which algorithm to select in sports timetabling? (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0377221724004338)
- [An Introduction to Job Shop Scheduling to model the Timetabling Problem (ResearchGate)](https://www.researchgate.net/publication/370361619_An_introduction_to_Job_Shop_Scheduling_to_model_the_Timetabling_Scheduling_Problem)
- [Horarios con Ritmos Cognitivos — NSGA-II (ResearchGate)](https://www.researchgate.net/publication/262439341_Programacion_de_Horarios_Escolares_basados_en_Ritmos_Cognitivos_usando_un_Algoritmo_Genetico_de_Clasificacion_No-dominada_NSGA-II)
- [Búsqueda Tabú horarios universitarios (Redalyc)](https://www.redalyc.org/pdf/4977/497779321002.pdf)
- [Horarios de clases y asignación de salas — U. de Chile RIS](https://www.dii.uchile.cl/~ris/RISXXII/horariosUDP_RISVersion%20FINAL.pdf)
- [Modelos de optimización horarios universitarios — U. de Chile](https://repositorio.uchile.cl/handle/2250/116603)
- [Generación de horarios académicos en INACAP con AG — U. de Chile](https://repositorio.uchile.cl/bitstream/2250/131197/1/Generaci%C3%B3n-de-horarios-acad%C3%A9micos-en-INACAP-utilizando-algoritmos-gen%C3%A9ticos.pdf)
- [Repositorio UTFSM — Departamento de Informática](https://repositorio.usm.cl/server/api/core/bitstreams/ffbd3a52-54fe-4e2c-9d3e-d4e93682dcd7/content)
- [Técnicas de programación matemática — Universitat de València](https://producciocientifica.uv.es/documentos/5eb09cc3299952764111f134)
- [Jornada escolar completa en Chile (Biblioteca Digital MINEDUC)](https://bibliotecadigital.mineduc.cl/handle/20.500.12365/18697)
- [Jornada Escolar Completa Diurna — Material de apoyo (MINEDUC)](https://bibliotecadigital.mineduc.cl/handle/20.500.12365/18712)
- [Tiempo y aprendizajes: JEC en Chile (MINEDU Perú, análisis externo)](https://repositorio.minedu.gob.pe/bitstream/handle/20.500.12799/6540/Tiempo%20y%20aprendizajes%20Jornada%20Escolar%20completa%20en%20Chile.pdf?sequence=1&isAllowed=y)
- [Ley 19.070, Estatuto Docente (DT Chile)](https://www.dt.gob.cl/legislacion/1624/w3-article-60852.html)
- [Jornada laboral docente (DT Chile)](https://www.dt.gob.cl/portal/1628/w3-article-61586.html)
- [Jornada de trabajo docente (Colegio de Profesores de Chile, PDF)](https://www.colegiodeprofesores.cl/wp-content/uploads/2024/07/Jornada-de-trabajo-DOCENTE.pdf)

---

# Parte II — Modelo matemático completo

**Informe técnico de avance — Proyecto de Tesis**
*Hacia un marco de programación horaria escolar sensible al contexto: Modelos matemáticos y metaheurísticas para el sistema educativo chileno*

Autor: Hery Segovia Embry
Fecha: 22 de junio de 2026
Institución: Pontificia Universidad Católica de Valparaíso / Industria Inteligente (Doctorado PUCV)

> Nota de traspaso: este documento es una transcripción fiel del PDF original (`02 - Modelo - V20260622 - 15.1 - Entregado para diseño y pruebas de solver.pdf`) a formato Markdown, para facilitar su lectura, edición e iteración. La notación matemática se representa con LaTeX (`$...$` para expresiones en línea, `$$...$$` para ecuaciones destacadas).

---

## Contenido

1. [Introducción](#1-introducción)
2. [Enfoque de optimización y justificación](#2-enfoque-de-optimización-y-justificación)
3. [Estructura general del problema de optimización](#3-estructura-general-del-problema-de-optimización)
   - 3.1 [Función Objetivo](#31-función-objetivo)
   - 3.2 [Restricciones](#32-restricciones)
4. [Contexto regulatorio y operacional del problema: el caso chileno](#4-contexto-regulatorio-y-operacional-del-problema-el-caso-chileno)
   - 4.1 [Condiciones que encuadran la función objetivo](#41-condiciones-que-encuadran-la-función-objetivo)
   - 4.2 [Condiciones derivadas de la normativa educacional](#42-condiciones-derivadas-de-la-normativa-educacional-aplicable-a-la-enseñanza-media-en-relación-con-la-estructura-de-organización-del-currículum-planes-de-estudios-y-régimen-jornada-escolar-completa-jec)
     - 4.2.1 [Asignaturas Optativas](#421-asignaturas-optativas)
     - 4.2.2 [Asignaturas del Plan Común de Formación Electiva](#422-asignaturas-del-plan-común-de-formación-electiva-ds-876-de-2019-y-ds-193-de-2019)
     - 4.2.3 [Asignaturas del Plan Común de Formación Diferenciada](#423-asignaturas-del-plan-común-de-formación-diferenciada-ds-876-de-2019-y-ds-193-de-2019)
   - 4.3 [Condiciones derivadas de las normativas laborales](#43-condiciones-derivadas-de-las-normativas-laborales-que-enmarcan-el-ejercicio-de-las-funciones-docentes)
   - 4.4 [Variables exógenas](#44-variables-exógenas)
5. [Modelamiento del Problema de Optimización](#5-modelamiento-del-problema-de-optimización)
   - 5.1 [Conjuntos y subconjuntos](#51-conjuntos-y-subconjuntos)
   - 5.2 [Parámetros](#52-parámetros)
   - 5.3 [Variables](#53-variables)
   - 5.4 [Función Objetivo](#54-función-objetivo)
   - 5.5 [Restricciones](#55-restricciones)
6. [Supuestos considerados en el modelamiento](#6-supuestos-considerados-en-el-modelamiento)

---

## 1. Introducción

Anualmente todo establecimiento educacional, con el fin de procurar la entrega de sus servicios educacionales para el año siguiente, debe ejecutar un complejo proceso de programación de horarios, el cual consiste en distribuir el tiempo de dedicación de un número determinado de profesores que conforman su dotación docente, para que impartan un número definido de asignaturas en los niveles de 1° medio a 4° medio, asignándose dentro de una grilla de bloques horarios dentro de una semana.

El desarrollo adecuado de este proceso requiere que el resultado:
1. Se encuadre a los planes curriculares y normativas educacionales vigentes.
2. Respete la legislación laboral que resguarda condiciones de quienes desarrollan las funciones docentes.
3. Cumpla con políticas pedagógicas derivadas del proyecto educativo del establecimiento.

Las "salidas" principales de este proceso de planeación son "parrillas" o "grillas" con programaciones horarias que muestran, por una parte, la asignación semanal de asignaturas para un curso-paralelo de Enseñanza Media, con el detalle diario de asignaturas que se imparten junto a los profesores asignados, y por otra parte, desde la perspectiva de un docente, la asignación semanal que cada uno tiene de las clases que debe dictar en los distintos cursos-paralelos de Enseñanza Media asignados, el tiempo de recreo, de colación y el tiempo no lectivo.

> Las Figuras 1 y 2 del documento original muestran ejemplos de grillas horarias: una para un curso (con asignaturas y profesores por día/período) y otra para un docente (con clases, recreos, colación y tiempo no lectivo por día/período). Se omite su reproducción tabular exacta en este traspaso; se referencian como material gráfico del documento original.

## 2. Enfoque de optimización y justificación

La programación de horarios escolares está categorizada dentro de problemas combinatorios NP-Hard con funciones objetivos y restricciones lineales y variables de decisión enteras. La literatura muestra que existen múltiples enfoques de optimización que pueden ser mono-objetivo o multi-objetivos, cuya adopción se aborda de acuerdo con el contexto particular de los sistemas y/o subsistemas educacionales que se utilizan como objeto de estudio (por ejemplo, optimización del currículum, uso de recursos como salas de clases, laboratorios, tiempo de profesores, satisfacción de preferencias de alumnos y/o profesores, etc.).

En el presente modelamiento se ha escogido como **objetivo principal minimizar la permanencia física semanal de los docentes** en el establecimiento. La permanencia física se entiende como el tiempo transcurrido entre el primer y el último bloque en que el docente debe estar presente en el establecimiento durante cada día. Este enfoque busca generar programaciones horarias compactas, reduciendo tramos diarios extensos, huecos internos y tiempos ociosos entre actividades, sin dejar de cumplir las restricciones curriculares, organizacionales y laborales aplicables al sistema escolar chileno.

El objeto de estudio escogido incorpora a los establecimientos del subsistema de secundaria (equivalente a enseñanza media, que cubre los niveles de 1° medio a 4° medio) de formación científico-humanista chilenos, que reciben aportes del Estado como fuente de financiamiento. De acuerdo con información recogida de las bases de datos abiertos del Ministerio de Educación de Chile (MINEDUC), representa el 76% del total de establecimientos escolares chilenos.

## 3. Estructura general del problema de optimización

### 3.1 Función Objetivo

La función objetivo base ($FO_{base}$) se define como la minimización de la permanencia física semanal total de los docentes:

$$\min FO_{base} = \sum_{d \in D} Perm_d^{Fis}$$

donde

$$Perm_d^{Fis} = \sum_{s \in S} Span_{d,s}$$

y

$Span_{d,s}$ = tramo diario, en minutos, entre el inicio del primer bloque y el término del último bloque con presencia o actividad del docente $d$ en el día $s$.

La función objetivo global, incorporando restricciones blandas, se expresa como:

$$\min FO = \sum_{d \in D} Perm_d^{Fis} + \lambda^{Huec} \cdot \sum_{d \in D}\sum_{s \in S}\sum_{p \in P} Huec_{d,s,p} \cdot \delta_p + FO^{RPE02} + FO^{RPE03} + FO^{RPE04} + FO^{RPE05}$$

### 3.2 Restricciones

El presente modelamiento incorpora **26 familias de restricciones duras y 5 familias de restricciones blandas** que derivan de reglas lógicas, normativas, curriculares y de políticas del establecimiento. Algunas restricciones duras se mantienen como redundancias de implementación, porque no modifican el conjunto factible si las variables se crean directamente sobre dominios válidos, pero pueden facilitar la lectura del modelo, reforzar la consistencia de datos y acelerar la propagación del solver.

- **Restricciones duras**
  - Restricciones lógicas esenciales (RLE): 11 restricciones.
  - Restricciones relacionadas con el Currículum y Plan de Estudios (RCP): 5 restricciones.
  - Restricciones relacionadas con la Jornada Escolar y organización diaria (RJE): 3 restricciones.
  - Restricciones relacionadas con la normativa laboral docente (RLD): 7 restricciones.
- **Restricciones blandas**
  - Restricciones relacionadas con las políticas del establecimiento (RPE): 5 restricciones.

**Tabla 1: Detalle de restricciones del modelamiento — tipos, notación y descripción**

| Tipo | Subtipo | Notación | Descripción corta |
|---|---|---|---|
| Duras | Restricciones lógicas esenciales | RLE.01 | No solapamiento docente en un mismo período |
| | | RLE.02 | No solapamiento por curso-paralelo en un mismo período considerando todas las modalidades |
| | | RLE.03 | Vinculación asignación de clase con activación de presencia docente |
| | | RLE.04 | Vinculación Clase/Actividad de nivel → Ocupación del curso-paralelo |
| | | RLE.05 | Uso permitido de cada bloque según su tipo (clase / recreo / colación). Restricción de dominio; redundancia de implementación si las variables se crean solo en períodos válidos. |
| | | RLE.06 | Disponibilidad del docente (días y bloques). Incluye cotas redundantes de implementación para reforzar propagación del solver. |
| | | RLE.07 | Habilitación y elegibilidad del docente por asignatura y nivel |
| | | RLE.08 | Profesor Jefe dicta asignatura "Orientación" de su curso |
| | | RLE.09 | Definición y acotación de la presencia del docente (variable de presencia Y) |
| | | RLE.10 | Una sola actividad por período y docente |
| | | RLE.11 | Unicidad del docente por asignatura, modalidad y grupo receptor |
| | Restricciones relacionadas con el Currículum y Plan de Estudios | RCP.01 | Programación exacta de la carga semanal definida por asignatura, modalidad, agrupamiento y sección |
| | | RCP.02 | Programación exacta de la carga semanal total del curso-paralelo, incluyendo horas de libre disposición ya definidas exógenamente. |
| | | RCP.03 | Asignaturas Optativas (1° y 2° Medio). Simultaneidad por nivel y bloqueo del curso mediante $U_{c,s,p}^{Opt}$ |
| | | RCP.04 | Asignaturas Electivas (3° y 4° Medio). Simultaneidad por grupos y bloqueo de cursos vía agrupamientos. |
| | | RCP.05 | Plan Diferenciado (3° y 4° Medio): simultaneidad por grupos y bloqueo de cursos vía agrupamientos |
| | Restricciones relacionadas con la Jornada Escolar y organización diaria | RJE.01 | Topes diarios de bloques/clases por curso (según régimen JEC/no JEC). |
| | | RJE.02 | Colación estudiantil por curso/día en franjas definidas por establecimiento |
| | | RJE.03 | Recreos estudiantiles: coherencia y bloqueo del curso. Incluye redundancias de implementación respecto de RLE.05 para asegurar ausencia de clases y ocupación curricular en recreos. |
| | Restricciones relacionadas con la normativa laboral docente | RLD.01 | Jornada máxima semanal del Docente (límite contractual operativo) |
| | | RLD.02 | Límite de horas lectivas semanales del docente |
| | | RLD.03 | Colación docente diaria por continuidad laboral (obligatoria si existe una ventana continua de actividad laboral docente de duración acumulada mayor o igual a $\Theta = 300$ minutos, sin interrupción suficiente mediante ausencia de actividad laboral o colación docente.) |
| | | RLD.04 | Registro y validación de Recreos (docentes) |
| | | RLD.05 | Límite diario de permanencia laboral del docente |
| | | RLD.06 | Tiempo mínimo semanal de recreo del docente |
| | | RLD.07 | Semántica y validación de "primer/último/huecos" (docente, por día) |
| Blanda | Restricciones relacionadas con las políticas del establecimiento – RPE | RPE.01 | Compactación docente (penalización de huecos internos) |
| | | RPE.02 | Ventanas preferidas para asignaturas de mayor carga cognitiva (preferencia en la mañana) |
| | | RPE.03 | Distribución semanal mínima por asignatura (evitar concentración) |
| | | RPE.04 | Preferencias para asignación de bloques continuos para ciertas asignaturas |
| | | RPE.05 | Preferencia por bloques no lectivos docentes de duración mínima de 90 minutos. Penaliza secuencias de tiempo no lectivo docente que comienzan y no alcanzan una duración acumulada mínima de 90 minutos. |

## 4. Contexto regulatorio y operacional del problema: el caso chileno

### 4.1 Condiciones que encuadran la función objetivo

Para una mejor comprensión de las dimensiones y variables que componen la función objetivo, en esta sección se describen aspectos relevantes del contexto que encuadra la problemática, los elementos que componen la permanencia docente, las variables que intervienen, y las condiciones cruciales (legales) que definen principales parámetros y restricciones.

El ejercicio profesional de profesoras y profesores en los establecimientos que reciben aportes del Estado de Chile, se encuentra regulada en el **Estatuto Docente (Ley 19.070)** cuyo artículo 5 indica que el ejercicio de la profesión docente incluye **cuatro tipos de funciones, tres de las cuales son exclusivas de los profesionales de la educación**:

| # | Función | Descripción |
|---|---|---|
| 1 | Funciones docentes | Aquellas relacionadas a los procesos de enseñanza de los estudiantes |
| 2 | Funciones técnico–pedagógicas de apoyo | Funciones indirectas y de soporte de las funciones docentes |
| 3 | Funciones docentes-directivas | Funciones indirectas de gestión y liderazgo del establecimiento |
| 4 | Otras funciones | Actividades no incluidas en las tres anteriores |

Por su parte, las funciones docentes se distribuyen en tres tipos de dedicación de tiempo (D.S. 453):

| # | Tipo de tiempo | Descripción |
|---|---|---|
| 1 | Tiempo lectivo | Ejecución de clases en aula |
| 2 | Tiempo no lectivo | Labores de apoyo (preparación de clases, corrección de pruebas, trabajo con pares, atención de alumnos y apoderados, etc.) |
| 3 | Tiempo de Recreo | Tiempo de descanso que no debe destinarse a las anteriores |

Por su parte, el **Código del Trabajo chileno** impone a toda organización empleadora la obligación de interrumpir la jornada diaria de un trabajador cuando su tiempo de trabajo continuo sea mayor o igual a 5 horas cronológicas, para su descanso y para que pueda optar por un lapso de colación (mínimo 30 minutos, denominado "Colación" en este modelamiento). **Este tiempo no se computa dentro de la Jornada Laboral**, pero sí establece un tiempo de permanencia efectiva del docente en el establecimiento.

> Nota conceptual: la noción de "Permanencia" no es sinónimo de "Jornada". Mientras la primera responde al tiempo que un docente está presente al interior del establecimiento (lapso entre hora de ingreso y salida en un día), la "Jornada" responde a un concepto asociado a la normativa laboral que exige al docente estar a disposición del empleador y exige al empleador remunerar dicho tiempo. El tiempo de colación no es parte de la jornada de trabajo, por lo tanto no es remunerado.

**Componentes de la Permanencia Semanal Docente** (Figura 3 del original): la Permanencia se compone de:
- Jornada laboral contractual, que se divide en:
  - Jornada destinada a funciones docentes → Tiempo lectivo, Tiempo no lectivo, Tiempo recreo
  - Jornada destinada a funciones técnico-pedagógicas
  - Jornada destinada a funciones docentes directivas
  - Jornada destinada a otras funciones
- Tiempo destinado a colación (no constituye Jornada laboral)

El problema abordado en el modelamiento se enfoca **exclusivamente** en el **tiempo destinado a las funciones docentes**, por cuanto allí aplica la problemática combinatoria que requiere ser optimizada (Figura 4 del original: Componentes de la Permanencia Semanal Docente incluidas en el Modelamiento).

En la organización de esta figura:
- **Variable de Optimización**: Permanencia.
- **Variables auxiliares**: Jornada Laboral destinada a funciones docentes.
- **Variables de decisión**: Tiempo lectivo, Tiempo no lectivo, Tiempo recreo, Tiempo destinado a colación.

La permanencia física diaria del docente corresponde al tramo comprendido entre el inicio del primer bloque en que debe estar presente y el término del último bloque en que debe estar presente durante el día (Figura 5 del original ilustra esto con una grilla de ejemplo). Por tanto, **no equivale necesariamente a la suma de los bloques con actividad asignada**, ya que también incluye los huecos internos entre actividades cuando el docente permanece físicamente en el establecimiento.

El tiempo asignado a funciones docentes corresponde a la suma de los bloques con actividad docente registrada: clases, recreos y períodos no lectivos. En cambio, la permanencia física corresponde al tramo diario entre la entrada y la salida efectiva del docente, por lo que puede incluir huecos internos sin actividad asignada. En consecuencia, el modelo distingue entre tiempo de actividad docente y permanencia física diaria.

Téngase presente que:
- La duración hora pedagógica (tiempo lectivo) = 45 minutos.
- La duración de los Recreos es variable (parámetro definido exógenamente por la administración del colegio).
- La colación para cualquier docente debe ser ≥ 30 minutos y no computa en jornada laboral pero sí en permanencia. Se activa con una regla que se detalla más adelante (RLD.03).

El proceso de asignación debe aplicarse a todos los docentes en las asignaturas correspondientes a enseñanza media, y en todos los cursos-paralelos de 1° medio a 4° medio del establecimiento, sujeto a múltiples restricciones duras y blandas originadas de condiciones y requisitos educacionales y laborales. Se definirán grillas más compactas o más dispersas en la asignación de clases, recreos, tiempo no lectivo y de colación, con distintas permanencias por docente.

### 4.2 Condiciones derivadas de la normativa educacional aplicable a la Enseñanza Media en relación con la estructura de organización del Currículum, Planes de Estudios, y régimen Jornada Escolar Completa (JEC)

- Para efectos del presente modelamiento, se consideran los servicios educacionales que presta un colegio en los niveles del ciclo de Enseñanza Media: 1° Medio, 2° Medio, 3° Medio, 4° Medio.
- Cada nivel de Enseñanza Media puede tener paralelos (ej. 1° Medio A y 1° Medio B). La cantidad de paralelos es un dato exógeno que fija cada colegio.
- Cada nivel de Enseñanza Media tiene un Plan de Estudios establecido por el Ministerio de Educación (MINEDUC), en el que se detallan las asignaturas y las cargas horarias mínimas exigidas por la normativa. Para efectos de este modelamiento, la administración del establecimiento define exógenamente la carga curricular semanal exacta que debe programarse para cada asignatura, curso-paralelo, modalidad, agrupamiento y sección, según corresponda. Se asume que dicha carga ya fue validada previamente respecto de los mínimos exigidos por el Plan de Estudios. Por tanto, **el modelo no verifica el cumplimiento normativo de esos mínimos**, sino que programa exactamente la carga curricular definida como dato de entrada.
- Los niveles de Enseñanza Media considerados pueden estar acogidos al régimen de Jornada Escolar Completa (JEC) establecido por el MINEDUC. Bajo este régimen, el establecimiento debe considerar la carga horaria total exigida por el Plan de Estudios, incluyendo las horas de libre disposición. La administración del colegio define exógenamente la carga semanal exacta que debe ser programada para cada asignatura, curso-paralelo, modalidad, agrupamiento y sección, incorporando previamente la decisión institucional sobre el uso de las horas de libre disposición.

  Para efectos de este trabajo de modelamiento, la definición de asignaturas, modalidades, agrupamientos, secciones y cargas horarias se considera una decisión exógena de la administración del establecimiento. Se asume que dicha administración ya verificó el cumplimiento de los mínimos curriculares exigidos por la normativa, con o sin JEC, y que ya definió el uso de las horas de libre disposición. En consecuencia, **el modelo no valida mínimos curriculares ni decide excedentes de carga; solo asigna en la grilla la carga semanal exacta previamente definida.**
- Las clases de cada asignatura de Enseñanza Media se deben desarrollar en cada paralelo de cada curso, dentro de una "grilla horaria" semanal que contiene bloques o periodos para clases y para recreo. En el caso de cursos bajo régimen de JEC, se debe asignar un bloque o período de 45 minutos para colación de estudiantes. Esta condición no induce simultaneidad de pausa para la colación de estudiantes en todos los cursos-paralelos de Enseñanza Media con JEC. Pueden haber más bloques que la administración del colegio define de manera exógena (en base a la capacidad del comedor se determinan uno o más periodos posibles de colación de estudiantes). Las condiciones para asignar períodos de colación a "cursos-paralelos" son independientes de las reglas para asignar colación a un docente.
- Cada período de clases tiene una duración de 45 minutos (equivale a una hora pedagógica).
- En relación con los períodos de recreo, su duración y cantidad por día son variables exógenas (parámetros) que define el establecimiento.
- Las horas de las asignaturas deben distribuirse dentro de los días de la semana. Si bien no hay restricciones o reglas precisas, existen orientaciones pedagógicas que hacen recomendable evitar la realización continua de muchas horas de la misma asignatura, o procurar que algunas asignaturas se hagan en bloques de dos horas pedagógicas.
- Los docentes, de acuerdo a su especialización, pueden estar habilitados y/o restringidos para realizar ciertas asignaturas:
  - **Rol de Profesor Jefe**: se asume que solo el docente que asume el rol de Profesor Jefe de un "Curso-Paralelo" de Educación Media puede dictar la asignatura de "Orientación". También se asume que solo puede haber un profesor Jefe por "Curso-paralelo".
  - **Profesores de especialidad**: se asume que solo el docente de la especialidad (que cuenta con una mención específica) puede dictar las asignaturas comprendidas dentro del área curricular pertinente a dicha especialidad (ej. un profesor de matemáticas no puede hacer clases de Historia). También se asume que solo puede haber un profesor de especialidad por asignatura. Esta definición se considera condición exógena que debe estar previamente definida como decisión del colegio (qué asignaturas puede dictar un docente y en qué niveles).
- Se asume que para un "curso-paralelo", una asignatura determinada debe ser realizada solo por un docente que esté habilitado para dictarla.

#### 4.2.1 Asignaturas Optativas

En los niveles de 1° Medio y 2° Medio, de acuerdo al Plan de Estudios del MINEDUC, los estudiantes deben escoger entre cursar la asignatura de "Música" o "Artes visuales". Las condiciones de cómo opera esto se enuncian a continuación:

- El Colegio debe ofrecer ambas asignaturas optativas. Los alumnos de una clase, al optar por una de las dos asignaturas optativas ("Música" o "Artes Visuales"), se dividen en grupos de elección. Esta condición obliga a que todas las asignaturas optativas abiertas para el nivel, y sus respectivas secciones cuando existan, se dicten simultáneamente en el mismo día y período.
- Considerando un colegio con dos clases por nivel (1° Medio A y B, 2° Medio A y B), las opciones de programación son:
  - **Ambas asignaturas en cada clase (nivel–paralelo) de manera simultánea** (colores homogéneos por clase, no se mezclan con el otro paralelo — se dictan de manera independiente, en horarios y/o con profesores distintos).
  - **Ambas asignaturas agrupando alumnos de un nivel (ambos paralelos A y B)** que optaron por una u otra asignatura — la simultaneidad es por nivel, con receptores mezclados de ambos paralelos del mismo nivel.
  - **Apertura de secciones**: si la demanda por una asignatura supera la capacidad máxima permitida (tamaño de sala/laboratorio o políticas pedagógicas), deben abrirse secciones. Se mantiene la simultaneidad para todas las asignaturas optativas abiertas y para todas sus secciones dentro del nivel correspondiente. Cada sección simultánea debe ser impartida por un docente distinto.
- La elección del estudiante es por todo el año escolar.
- Solo se pueden mezclar alumnos de distintos paralelos **dentro de un nivel**. No se pueden mezclar alumnos de distintos niveles (ej. no se pueden mezclar en el grupo de Música alumnos de 1° Medio y 2° Medio).
- Las horas de ambas asignaturas están definidas en el Plan de Estudios del MINEDUC.
- La modalidad de oferta de las asignaturas (si mezcla o no paralelos de un nivel, y/o abre o no secciones) es una decisión exógena de la administración del establecimiento, considerada bajo una estructura de parámetros predefinidos.
- El modelamiento matemático debe permitir todas estas posibilidades mediante una estructura de **agrupamientos optativos** definidos exógenamente por la administración del establecimiento. Cada agrupamiento optativo (definido como $\pi \in \Pi^{Opt}$) representa el conjunto de cursos-paralelos cuyos estudiantes participan conjuntamente en una misma franja optativa. Un agrupamiento puede estar compuesto por un solo curso-paralelo (optativas independientes por paralelo), o por dos o más paralelos del mismo nivel (mezcla de paralelos). **En ningún caso un agrupamiento optativo puede mezclar estudiantes de niveles distintos.** Para cada agrupamiento optativo activo, todas las asignaturas optativas y secciones abiertas asociadas a dicho agrupamiento deben programarse simultáneamente en los mismos días y períodos.
- El modelo debe: (a) permitir agrupamientos de alumnos de distintos paralelos dentro de un mismo nivel; (b) permitir asignar una condición de simultaneidad de realización en días y períodos; y (c) garantizar que cuando se active una franja optativa para un nivel, todas las asignaturas optativas y secciones abiertas para ese nivel sean programadas simultáneamente.

#### 4.2.2 Asignaturas del Plan Común de Formación Electiva (D.S. 876 de 2019, y D.S. 193 de 2019)

Dentro del Plan de Estudios MINEDUC, los niveles de 3° Medio y 4° Medio tienen un Plan Común de Formación Electiva, que incluye las siguientes asignaturas:

1. Religión
2. Historia, Geografía y Ciencias Sociales
3. Artes
4. Educación Física y Salud

Funciona de manera similar a las optativas, pero admite más opciones de programación:

- Posibilidad de conformar grupos de estudiantes no solo de un mismo nivel y distintos paralelos, sino también mezclando alumnos de distintos niveles (3° y 4° Medio).
- No necesariamente el estudiante debe elegir una de las 4 asignaturas posibles, ni tampoco obliga necesariamente a que las asignaturas se dicten de modo simultáneo. La administración puede decidir dictar todas las asignaturas para todos los estudiantes sin que estos tengan que elegir, usando horas de libre disposición.
- Estas consideraciones generan múltiples opciones de programación posibles, entre ellas (a modo de ejemplo, con un colegio de 3° Medio A/B y 4° Medio A/B):
  - Programar de modo que todos los alumnos cursen las 4 asignaturas electivas de manera independiente sin mezclar clases ni niveles (usando horas de libre disposición mínimas del Plan de Estudios).
  - Programar de manera independiente por clase y nivel, donde el alumno elige solo una de las 4 (no usa horas de libre disposición) → las 4 asignaturas deben dictarse simultáneamente.
  - Programar de manera independiente por clase y nivel permitiendo que el alumno opte por 2 de las 4, limitando la elección a un grupo de asignaturas que se dictan simultáneamente (varias combinaciones posibles de pares fijos + electivos, usando distintas cantidades de horas de libre disposición).
  - Mezclar alumnos de distintas clases (paralelos A y B) dentro de un mismo nivel, donde el alumno debe escoger una de las 4 electivas (se dictan simultáneamente) — puede requerir abrir secciones si la demanda supera el tamaño permitido.
  - Fusionar clases (paralelos dentro de un nivel), cursando Religión y Educación Física obligatorias, y escogiendo entre Historia y Artes — puede requerir secciones.
  - Fusionar clases y niveles, donde el alumno escoge una de las 4 electivas (se dictan simultáneamente) — puede requerir secciones.
  - Combinaciones mixtas según políticas pedagógicas y preferencias (ej.: Religión fusiona todas las clases en todos los niveles; Educación Física se dicta por clase sin mezclar; Historia/Artes se dictan simultáneamente por nivel sin mezclar niveles) — puede requerir secciones.
- La decisión de cómo configurar los grupos de estudiantes (mezclando o no niveles y paralelos) y la simultaneidad de algunas asignaturas es una definición exógena previa de la administración del colegio.

El modelamiento matemático debe permitir todas estas posibilidades: agrupamientos de alumnos de distintos paralelos y/o niveles que opten por una asignatura electiva, y la posibilidad de generar grupos de asignaturas que se dicten simultáneamente (días y períodos).

#### 4.2.3 Asignaturas del Plan Común de Formación Diferenciada (D.S. 876 de 2019, y D.S. 193 de 2019)

Dentro del Plan de Estudios MINEDUC, en los niveles de 3° Medio y 4° Medio, el establecimiento debe ofrecer un mínimo de 6 asignaturas (de dos áreas curriculares diferentes) para 3° medio, y otras 6 asignaturas (de dos áreas diferentes) para 4° medio. Estas asignaturas se escogen de un total de 27 estipuladas en el Plan de Estudios:

**Tabla: Asignaturas que conforman el Plan Común de Formación Diferenciada**

| N° | Área | Subárea | Nombre del curso |
|---|---|---|---|
| 1 | A | Filosofía | Estética |
| 2 | A | Filosofía | Filosofía política |
| 3 | A | Filosofía | Seminario de filosofía |
| 4 | A | Historia, geografía y ciencias sociales | Comprensión histórica del presente |
| 5 | A | Historia, geografía y ciencias sociales | Geografía, territorio y desafíos socioambientales |
| 6 | A | Historia, geografía y ciencias sociales | Economía y sociedad |
| 7 | A | Lengua y literatura | Taller de literatura |
| 8 | A | Lengua y literatura | Lectura y escritura especializadas |
| 9 | A | Lengua y literatura | Participación y argumentación en democracia |
| 10 | B | Ciencias | Biología de los ecosistemas |
| 11 | B | Ciencias | Biología celular y molecular |
| 12 | B | Ciencias | Ciencias de la salud |
| 13 | B | Ciencias | Física |
| 14 | B | Ciencias | Química |
| 15 | B | Matemática | Límites, derivadas e integrales |
| 16 | B | Matemática | Probabilidades y estadística descriptiva e inferencial |
| 17 | B | Matemática | Pensamiento computacional y programación |
| 18 | B | Matemática | Geometría 3D |
| 19 | C | Artes | Artes visuales, audiovisuales y multimediales |
| 20 | C | Artes | Creación y composición musical |
| 21 | C | Artes | Diseño y arquitectura |
| 22 | C | Artes | Interpretación y creación en danza |
| 23 | C | Artes | Interpretación y creación en teatro |
| 24 | C | Artes | Interpretación musical |
| 25 | C | Educación física y salud | Promoción de estilos de vida activos y saludables |
| 26 | C | Educación física y salud | Ciencias del ejercicio físico y deportivo |
| 27 | C | Educación física y salud | Expresión corporal |

- Cada estudiante debe escoger 3 asignaturas del plan. Cada asignatura contempla un total de 6 horas pedagógicas semanales.
- Se admite que en cada asignatura de este plan diferenciado se mezclen alumnos de distintos paralelos y niveles.
- Dada la cantidad de asignaturas que pueden conformar la oferta (mínimo 12, máximo 27), dependiendo de la disponibilidad de recursos del establecimiento (físicos o económicos), el colegio debe definir las modalidades posibles de programación, considerando opciones de agrupamiento de estudiantes (mezcla de distintas clases y niveles) y posibilidades de agrupar asignaturas que deban dictarse de manera simultánea. Adicionalmente, si la demanda de una asignatura supera el límite máximo permitido, deben abrirse secciones. Se asume que la administración del colegio define exógenamente: la cantidad y cuáles asignaturas se dictan; la cantidad de grupos de asignaturas simultáneas y cómo se mezclan los grupos de alumnos; y la cantidad de secciones que deben abrirse. **Cuando dos o más secciones de una misma oferta diferenciada deban programarse simultáneamente, el modelo debe impedir que un mismo docente sea asignado a más de una de esas secciones en el mismo bloque horario.**
- Ejemplo ilustrativo: el colegio decide dictar 15 asignaturas agrupadas en 3 grupos simultáneos:
  - Grupo 1: Economía y sociedad; Biología celular y molecular; Geometría 3D; Taller de literatura; Ciencias del ejercicio físico y salud.
  - Grupo 2: Límites, derivadas e integrales; Participación y argumentación en democracia; Seminario de filosofía; Biología de los ecosistemas.
  - Grupo 3: Estética; Física; Comprensión histórica del presente; Química; Diseño y Arquitectura.

  Se pueden mezclar alumnos de cualquier clase (nivel-paralelo), debiendo escoger una asignatura de la oferta de cada uno de los tres grupos definidos.

### 4.3 Condiciones derivadas de las normativas laborales que enmarcan el ejercicio de las funciones docentes

- Se parte de la base que el establecimiento tiene una dotación de profesores suficiente para atender las necesidades derivadas de su oferta de asignaturas.
- Cada profesor tiene una **Jornada Contractual semanal** (parámetro) por las funciones docentes, estipulada en su contrato de trabajo.
- La administración del establecimiento debe asignar a cada profesor asignaturas y distribuirlas en la grilla semanal, respetando un conjunto de condiciones:
  a. Es deseable que la asignación de Jornada Laboral por funciones docentes no supere la Jornada estipulada en el contrato de trabajo de cada docente.
  b. En ningún caso la Jornada estipulada en el contrato de trabajo debe superar la **Jornada semanal máxima de 44 horas semanales**.
  c. La administración debe asegurar que la distribución de la dedicación del profesor a clases (tiempo lectivo) respete los límites de la **Ley 20.903**: el tiempo lectivo no debe superar el **65%** de la Jornada Contractual (regla general; los establecimientos con ≥80% de alumnos prioritarios tienen 60% para profesores de 1° a 4° básico — excepción no incorporada a este modelo, que se limita a Enseñanza Media). Este parámetro permite, a partir del Tiempo Lectivo asignado, calcular la Jornada Mínima Laboral que debe asignarse a funciones docentes.
  d. De acuerdo al artículo 9, inciso 7 del DFL N°1 (1997) de Educación, se debe procurar que los bloques de horas no lectivas asignadas a un docente no sean inferiores a **90 minutos**. Esta condición se trata como restricción **blanda** (RPE.05), penalizando las secuencias de tiempo no lectivo que no alcanzan 90 minutos acumulados.
  e. El tiempo de recreo semanal asignado debe cumplir un mínimo semanal equivalente a **4 minutos por cada hora pedagógica asignada**.
  f. La normativa laboral chilena obliga a otorgar tiempo de **Colación de mínimo 30 minutos** cuando se trabaja de manera continua un tiempo ≥ 5 horas cronológicas. Este tiempo no se computa dentro de la Jornada Laboral, pero sí establece un tiempo de permanencia efectiva del docente en el establecimiento.
  g. Las condiciones (a)-(f) se consignan como requisitos del problema y se operacionalizan en la sección 5.

### 4.4 Variables exógenas

De acuerdo con el enfoque de optimización, los siguientes datos de entrada se consideran definidos exógenamente por la administración del establecimiento (se asume que dicha administración ya verificó previamente el cumplimiento de las normativas curriculares, organizacionales y laborales que regulan estos datos):

- Número de paralelos por nivel.
- Carga semanal exacta de horas pedagógicas a programar por asignatura, curso-paralelo, modalidad, agrupamiento y sección, según corresponda.
- Apertura de secciones (optativas/electivos/diferenciada).
- Uso de horas de libre disposición, incorporado previamente en las cargas semanales exactas que el modelo debe programar.
- Habilitaciones docente-asignatura (incluida la asignatura de Orientación, que debe ser dictada por el docente con rol de Profesor Jefe).
- Definición de grupos simultáneos.
- Cantidad y duración de los recreos diarios.
- Bloques horarios que pueden ser usados como colación para estudiantes.
- Asignaturas que deben dictarse en bloques simultáneos.

## 5. Modelamiento del Problema de Optimización

### 5.1 Conjuntos y subconjuntos

#### 5.1.1 Conjuntos y subconjunto de docentes

| Símbolo | Descripción |
|---|---|
| $D$ | Conjunto de docentes que desarrollan funciones docentes en el establecimiento. $D = (d_1, d_2, \ldots, d_n)$, donde $n$ = Total docentes. |
| $D^{Med} \subseteq D$ | Conjunto de docentes a quienes se les puede asignar horas en Enseñanza Media. $D^{Med} = \{d \in D : \exists c \in C^{Med}, \exists a \in A^{Med} : Q_{d,a,c} = 1\}$, o equivalentemente: $D^{Med} = \bigcup_{c \in C^{Med}, a \in A^{Med}} D_{c,a}^{Med}$ |
| $D_{c,a}^{Med} \subseteq D$ | Conjunto de docentes autorizados/habilitados para dictar la asignatura $a$ en curso $c$, dentro del ciclo de enseñanza media (1° Medio a 4° Medio). |

#### 5.1.2 Conjuntos de períodos y estructura temporal

| Símbolo | Descripción |
|---|---|
| $P$ | Periodos/bloques horarios del día. $P = \{1, \ldots, |P|\}$, donde cada $p$ tiene una duración $\delta_p$ en minutos. |
| $P^{Clases} \subseteq P$ | Subconjunto de períodos válidos para asignar realización de clases. |
| $p^{-Cl}$ | Para cada $p \in P^{Clases}$, se define $p^{-Cl}$ como el período inmediatamente anterior a $p$ dentro del conjunto ordenado $P^{Clases}$. Si $p$ es el primer período de $P^{Clases}$, entonces $p^{-Cl} = \emptyset$. Este predecesor se utiliza para identificar el inicio de una secuencia de tiempo no lectivo docente en RPE.05. |
| $H_p^{NL90}$ | Subconjunto de períodos de clase consecutivos, a partir del período $p \in P^{Clases}$, cuya duración acumulada permite evaluar si una secuencia de tiempo no lectivo alcanza al menos 90 minutos. Para cada $p \in P^{Clases}$, $H_p^{NL90}$ contiene los primeros períodos consecutivos de $P^{Clases}$, desde $p$, necesarios para alcanzar una duración acumulada mayor o igual a $MinNL$, cuando ello sea posible. Si desde $p$ hasta el final del día no se alcanza $MinNL$, entonces $H_p^{NL90}$ contiene todos los períodos de clase restantes desde $p$. <br><br> $H_p^{NL90} = \{q \in P^{Clases}: p \le q \le q^*(p)\}$ <br> donde: $q^*(p) = \min\left\{q \in P^{Clases}: q \ge p, \displaystyle\sum_{\substack{h \in P^{Clases}\\ p \le h \le q}} \delta_h \ge MinNL\right\}$ <br><br> Si no existe $q^*(p)$, se define $q^*(p)$ como el último período de $P^{Clases}$ del día. <br> *Nota: esto permite formular RPE.05 sin crear una estructura compleja de ventanas nuevas por docente. Además, es consistente con RLE.05, que indica que $p$ se usa en períodos de clase.* |
| $P^{Recr} \subseteq P$ | Subconjunto de períodos válidos para asignar recreos. |
| $P^{Recr-Int} \subseteq P^{Recr}$ | Subconjunto de períodos de recreo que tienen un período lectivo o laboral inmediatamente anterior y un período lectivo o laboral inmediatamente posterior dentro de la grilla diaria. Estos recreos se consideran intermedios y permiten modelar la permanencia obligatoria del docente cuando tiene presencia antes y después del recreo. Para cada $p \in P^{Recr-Int}$, se definen: $p^-$ (período inmediatamente anterior) y $p^+$ (período inmediatamente posterior). |
| $P^{Col-Doc} \subseteq P$ | Subconjunto de períodos (franja de bloques) establecidos por la administración del colegio como posibles bloques para asignar colación a los docentes. No pueden formar parte de este subconjunto los períodos que pertenecen a $P^{Recr}$, pero sí podría ocupar bloques que alternativamente pueden usarse para asignar clases. Hay períodos en los que se puede asignar tanto una clase como también colación docente. No admite simultaneidad de asignación de clases y almuerzo. |
| $P^{Col-Est} \subseteq P$ | Subconjunto de períodos (franja de bloques) establecidos por la administración del colegio como posibles bloques para asignar colación a los "cursos-paralelos" (estudiantes). No pueden formar parte de este subconjunto los períodos que pertenecen a $P^{Recr}$, pero sí podría ocupar bloques que alternativamente pueden usarse para asignar clases. No admite simultaneidad de asignación de clases y colación. |
| $S$ | Conjunto de días de la semana habilitados para recibir asignaciones horarias. Se consideran 5 días por semana de Lunes a Viernes fijo para todos los cursos-paralelos de Enseñanza Media. $S = \{Lunes, Martes, Miércoles, Jueves, Viernes\}$ |

#### 5.1.3 Conjuntos de niveles y clases (incluye paralelos)

| Símbolo | Descripción |
|---|---|
| $C$ | Conjunto de todos los niveles del establecimiento. $C = C^{Bás} \cup C^{Med}$ |
| $C^{Med}$ | Subconjunto de niveles de enseñanza media incluidos en el presente modelamiento (1° Medio a 4° Medio). $C^{Med} = \{1M, 2M, 3M, 4M\}$ |
| $R^{Med}$ | Conjunto de todas las **clases** (nivel $c$ – paralelo $r$) de enseñanza media que hay en el colegio. Defínase "Clase" como una entidad básica que representa un grupo de estudiantes que actúan como unidad receptora base de asignación de asignaturas ($a$), dictadas por un docente ($d$), en determinados días ($s$) y períodos ($p$). Contiene todos los cursos-paralelos de la enseñanza media: $R^{Med} = \{(1M,A);(1M,B);(2M,A);(2M,B);\ldots;(4M,A);(4M,B)\}$. Se asume que la cantidad de paralelos por curso es una preferencia pedagógica o decisión que toma la administración del colegio de manera exógena para cada nivel. |
| $\Pi^{Opt}$ | Conjunto de agrupamientos optativos activos definidos exógenamente por la administración del establecimiento para los niveles con asignaturas optativas ($c \in C^{Opt}$). Cada agrupamiento optativo $\pi \in \Pi^{Opt}$ representa un conjunto de cursos-paralelos cuyos estudiantes participan conjuntamente en una misma franja optativa. Un agrupamiento puede estar formado por un solo curso-paralelo (sin mezcla) o por dos o más cursos-paralelos del mismo nivel (mezcla dentro del nivel). $\pi \subseteq \{(c,r) \in R^{Med}: c \in C^{Opt}\}$. Para toda $\pi \in \Pi^{Opt}$, debe existir un único nivel $c(\pi) \in C^{Opt}$ tal que todos los cursos-paralelos contenidos en $\pi$ pertenezcan a ese mismo nivel (no pueden mezclarse niveles): $\forall \pi \in \Pi^{Opt}, \exists! c(\pi) \in C^{Opt}: \forall (c,r) \in \pi, c = c(\pi)$. <br><br> Se define además el **parámetro** de membresía optativa: $\zeta_{c,r,\pi}^{Opt} \in \{0,1\}$ ($=1$ si el curso-paralelo $(c,r)$ pertenece al agrupamiento optativo $\pi$; 0 en caso contrario). *(OJO: son parámetros, no conjuntos)*. Como condición de consistencia de datos, cada curso-paralelo de los niveles con optativas debe pertenecer exactamente a un agrupamiento optativo activo: $\sum_{\pi \in \Pi^{Opt}} \zeta_{c,r,\pi}^{Opt} = 1 \; \forall (c,r) \in R^{Med}, c \in C^{Opt}$ *(OJO: no es un conjunto sino una condición)*. Esta formulación permite representar tanto la opción sin mezcla de paralelos como la opción con mezcla de paralelos, y evita que el modelo mezcle niveles. |
| $\Pi^{Elect}$ | Conjunto de agrupamientos posibles para fusionar grupos de alumnos de paralelos y/o niveles distintos para cursar asignaturas del Plan Común de Formación General Electivo (3° y 4° Medio). La normativa permite mezclar tanto alumnos de paralelos como de niveles distintos. La decisión de fusionar grupos de todos los niveles y paralelos, o solo paralelos dentro de un nivel, o no hacer fusiones, es exógena. Cada agrupación se representa por $\pi \in \Pi^{Elect}$, con $\pi_i \subseteq \{(c,r), c \in C^{Elect}, (c,r) \in R^{Med}\}$. Ejemplo (3° y 4° medio con dos paralelos $r$): $\Pi^{Elect} = \{\pi_1^{Elect}, \pi_2^{Elect}, \pi_3^{Elect}\} = \{(3MA,3MB,4MA,4MB), (3MA,3MB), (4MA,4MB)\}$, donde $\pi_1^{Elect}$ fusiona niveles y paralelos, $\pi_2^{Elect}$ fusiona solo paralelos de 3° Medio, $\pi_3^{Elect}$ fusiona solo paralelos de 4° Medio. Hay más combinaciones posibles, pero se asumen las ya enunciadas. |
| $\Pi^{Dif}$ | Conjunto de agrupamientos posibles para fusionar alumnos de paralelos y/o niveles distintos para cursar asignaturas del Plan Común de Formación Diferenciada (3° y 4° Medio). Análogo a $\Pi^{Elect}$: $\pi_i \subseteq \{(c,r), c \in C^{Dif}, r \in R(c)\}$. Ejemplo: $\Pi^{Dif} = \{\pi_1^{Dif}, \pi_2^{Dif}, \pi_3^{Dif}\} = \{(3MA,3MB,4MA,4MB), (3MA,3MB), (4MA,4MB)\}$ con el mismo significado que en electivas. |

#### 5.1.4 Conjunto de asignaturas y grupos curriculares

| Símbolo | Descripción |
|---|---|
| $A$ | Conjunto de asignaturas que se dictan en el establecimiento. |
| $A^{Med} \subseteq A$ | Subconjunto de asignaturas que pertenecen al plan de estudios de los niveles de 1° a 4° medio. $A^{Med} = \{a \in A : a \text{ pertenece a Plan de Estudios de 1° a 4° Medio}\}$ |
| $A^{Reg} \subseteq A^{Med}$ | Subconjunto de asignaturas de Enseñanza Media Regulares del Plan de Estudios MINEDUC, excluyendo asignaturas optativas, electivas y diferenciadas. $A^{Reg} = A^{Med} \setminus (A^{Opt} \cup A^{Elect} \cup A^{Dif})$. Este conjunto se usa como dominio de la variable regular $x_{d,c,r,a,s,p}$. Por tanto, en las restricciones de asignaturas regulares debe utilizarse $a \in A^{Reg}$, no $a \in A$. |
| $A^{Opt} \subseteq A^{Med}$ | Subconjunto de asignaturas de Enseñanza Media Optativas (Artes Visuales y Música), aplicable a 1° y 2° Medio. $A^{Opt} = \{Artes\ visuales, Música\}$ |
| $A^{Elect} \subseteq A^{Med}$ | Subconjunto de asignaturas Plan Común de Formación Electiva MINEDUC, aplicable a 3° y 4° Medio. $A^{Elect} = \{Religión; Historia, Geografía\ y\ Cs.\ Sociales; Artes; Educ.\ Física\ y\ Salud\}$ |
| $A^{Dif} \subseteq A^{Med}$ | Subconjunto de asignaturas Plan Común Diferenciado MINEDUC, aplicable a 3° y 4° Medio. |
| $C^{Opt}$ | Subconjunto de niveles con asignaturas optativas (con simultaneidad). $C^{Opt} = \{1M, 2M\}$ |
| $K^{Elect}$ | Conjunto de grupos de simultaneidad de realización de asignaturas electivas. Cada grupo contiene asignaturas electivas que deben dictarse de manera simultánea en los mismos días $s$ y bloques horarios $p$. La definición de la cantidad de grupos ($|K^{Elect}|$) y cuáles asignaturas conforman cada grupo es exógena, y aplica solo cuando se decide fusionar paralelos/niveles en agrupamientos $\pi_i^{Elect}$. $K^{Elect} = \{k_1^{Elect}, \ldots, k_n^{Elect}\}$, donde cada $k_i^{Elect}$ contiene un subconjunto de $n$ ofertas $(a_i,\pi)_{i=(1\to n)}$ que deben ejecutarse de manera simultánea para el grupo $\pi$. |
| $K^{Dif}$ | Conjunto de grupos de simultaneidad de realización de asignaturas diferenciadas, análogo a $K^{Elect}$. $K^{Dif} = \{k_1^{Dif}, \ldots, k_n^{Dif}\}$. |
| $\Omega^{Elect}$ | Conjunto de triples activos de simultaneidad electiva. Cada triple $(k,a,\pi) \in \Omega^{Elect}$ indica que la oferta electiva $(a,\pi)$ pertenece efectivamente al grupo de simultaneidad $k$, y que existen secciones abiertas para dicha oferta. Las restricciones de simultaneidad de RCP.04 deben aplicarse únicamente sobre este conjunto activo. $\Omega^{Elect} = \{(k,a,\pi): k \in K^{Elect}, a \in A^{Elect}, \pi \in \Pi^{Elect}, \xi_{k,a,\pi}^{Elect} = 1, |G_{a,\pi}^{Elect}| > 0\}$ |
| $\Omega_k^{Elect}$ | Subconjunto auxiliar de ofertas electivas activas asociadas al grupo de simultaneidad $k$. Se utiliza para definir parámetros derivados de participación de cursos-paralelos en grupos electivos y para simplificar la implementación computacional de RLE.02, RLE.04 y RCP.04. $\Omega_k^{Elect} = \{(a,\pi): (k,a,\pi) \in \Omega^{Elect}\} \; \forall k \in K^{Elect}$. *Nota: esta definición de subconjunto permite escribir $\chi_{c,r,k}^{Elect}$ de forma más clara y programable, sin volver a recorrer todo $\Omega^{Elect}$ cada vez.* |
| $\Omega^{Dif}$ | Conjunto de triples activos de simultaneidad diferenciada, análogo a $\Omega^{Elect}$. $\Omega^{Dif} = \{(k,a,\pi): k \in K^{Dif}, a \in A^{Dif}, \pi \in \Pi^{Dif}, \xi_{k,a,\pi}^{Dif} = 1, |G_{a,\pi}^{Dif}| > 0\}$ |
| $\Omega_k^{Dif}$ | Subconjunto auxiliar de ofertas diferenciadas activas asociadas al grupo de simultaneidad $k$. $\Omega_k^{Dif} = \{(a,\pi): (k,a,\pi) \in \Omega^{Dif}\} \; \forall k \in K^{Dif}$ |
| $\Omega^{Off}$ | Conjunto de ofertas electivas y diferenciadas efectivamente abiertas. Se utiliza como dominio de parámetros, variables auxiliares y holguras asociados a la notación $Off$. $\Omega^{Off} = \Omega^{Elect,Off} \cup \Omega^{Dif,Off}$, donde: $\Omega^{Elect,Off} = \{(a,\pi): a \in A^{Elect}, \pi \in \Pi^{Elect}, |G_{a,\pi}^{Elect}| > 0\}$ y $\Omega^{Dif,Off} = \{(a,\pi): a \in A^{Dif}, \pi \in \Pi^{Dif}, |G_{a,\pi}^{Dif}| > 0\}$ |

#### 5.1.5 Otros conjuntos

| Símbolo | Descripción |
|---|---|
| $W^{Doc}$ | Conjunto de ventanas "deslizantes" de períodos o bloques continuos cuya duración acumulada es mayor o igual a $\Theta = 300$ minutos (5 horas). $(p,q) \in W^{Doc}$ representa una secuencia continua de períodos del día, desde el período $p$ hasta el período $q$, que debe ser revisada para determinar si existe trabajo docente continuo sin interrupción suficiente. $W^{Doc} = \left\{(p,q): 1 \le p \le q \le |P|, \sum_{t=p}^{q} \delta_t \ge \Theta\right\}$. Para efectos de continuidad laboral docente, los períodos de recreo no rompen por sí mismos la contigüidad temporal de la ventana. La continuidad se rompe solo si el docente no tiene actividad laboral asignada en algún período de la ventana, o si se le asigna formalmente colación docente en un período habilitado. |
| $G$ | Índice potencial de **secciones** abiertas para una asignatura, oferta o agrupamiento. Una sección representa un grupo operativo de estudiantes que recibe una misma asignatura y que, cuando se programa simultáneamente con otras secciones de la misma oferta, requiere un docente distinto. $G = \{1, \ldots, G^{máx}\}$, donde $G^{máx}$ representa un tope máximo de secciones posibles. |
| $G_{\pi,a}^{Opt}$ ($\forall \pi \in \Pi^{Opt}, a \in A^{Opt}$) | Conjunto de secciones abiertas de la asignatura optativa $a$ para el agrupamiento optativo $\pi$. Si dos o más secciones se programan simultáneamente dentro del mismo agrupamiento, deben ser impartidas por docentes distintos. $G_{\pi,a}^{Opt} = \{1,2,\ldots,\sigma_{\pi,a}^{Opt}\}$, donde $\sigma_{a,\pi}^{Opt}$ es un parámetro exógeno que indica el número de secciones que se abren para la asignatura optativa $a$ en el agrupamiento $\pi$. |
| $G_{a,\pi}^{Elect}$ ($\forall a \in A^{Elect}, \pi \in \Pi^{Elect}$) | Conjunto de secciones abiertas por cada asignatura electiva $a$ para el agrupamiento $\pi$. Si dos o más secciones de una misma oferta $(a,\pi)$ se programan simultáneamente, deben ser impartidas por docentes distintos. $G_{a,\pi}^{Elect} = \{1,2,\ldots,\sigma_{a,\pi}^{Elect}\}$, donde $\sigma_{a,\pi}^{Elect}$ es un parámetro exógeno que indica el número de secciones que se abren de la asignatura electiva $a$ en el agrupamiento $\pi$. |
| $G_{a,\pi}^{Dif}$ ($\forall a \in A^{Dif}, \pi \in \Pi^{Dif}$) | Conjunto de secciones abiertas por cada asignatura del Plan Diferenciado $a$ para el agrupamiento $\pi$. Análogo a $G_{a,\pi}^{Elect}$. $G_{a,\pi}^{Dif} = \{1,2,\ldots,\sigma_{a,\pi}^{Dif}\}$ |
| $\Omega^{Opt}$ | Conjunto de secciones optativas abiertas. Cada elemento $(\pi,a,g) \in \Omega^{Opt}$ representa una sección $g$ de la asignatura optativa $a$, abierta para el agrupamiento $\pi$. Identifica las secciones a considerar en las restricciones de simultaneidad de RCP.03. $\Omega^{Opt} = \{(\pi,a,g): \pi \in \Pi^{Opt}, a \in A^{Opt}, g \in G_{\pi,a}^{Opt}\}$ |
| $\Omega_\pi^{Opt}$ | Conjunto de asignaturas y secciones optativas abiertas para la oferta $\pi$. $\Omega_\pi^{Opt} = \{(a,g): (\pi,a,g) \in \Omega^{Opt}\}$ |
| $I_{p,q}$ | Conjunto de períodos contenidos en la ventana continua $(p,q)$. Se utiliza en RLD.03 para verificar si el docente $d$ mantiene una secuencia continua de actividad laboral durante los períodos de la ventana. $I_{p,q} = \{h \in P: p \le h \le q\}$. Para efectos de RLD.03, se entenderá como actividad laboral docente en el período $p$ la expresión $v_{d,s,p} + n_{d,s,p} + B_{d,s,p}$, donde $v_{d,s,p}$ representa docencia lectiva, $n_{d,s,p}$ representa actividad no lectiva programada y $B_{d,s,p}$ representa recreo docente asignado. La colación docente $Col_{d,s,p}^{Doc}$ **no** forma parte de la actividad laboral, porque precisamente opera como interrupción de la continuidad. |

### 5.2 Parámetros

Se hace presente que las variables y parámetros de acumulación de tiempo se trabajarán en **minutos**.

#### 5.2.1 Parámetros relativos a la estructura y organización académica del establecimiento

##### 5.2.1.1 Parámetros de tiempo y estructura semanal

- **$\delta_p \in \mathbb{Z}_+, \forall p \in P$**: Duración del período $p$ en minutos. Puede variar entre períodos (ej. clases de 45 minutos, recreos de 20 o 15 minutos, claves horarias de 15 o 30 minutos para colación si se usa el mínimo legal del Código del Trabajo). La duración es propia del período $p$ y aplica a cualquier actividad asignada en ese período (clase, no lectivo, recreo o colación).
- **$\tau_p^{ini} = \sum_{h \in P, h<p} \delta_h$**: Representa el minuto de inicio del período $p$, medido desde el comienzo de la jornada diaria.
- **$\tau_p^{fin} = \sum_{h \in P, h \le p} \delta_h$**: Representa el minuto de término del período $p$. Los parámetros $\tau_p^{ini}$ y $\tau_p^{fin}$ permiten calcular la permanencia física diaria del docente como la diferencia entre el término del último bloque con presencia y el inicio del primer bloque con presencia.
- **$\mathcal{t} \in \mathbb{Z}_+$**: Minutos por cada hora pedagógica. Por regla general $\mathcal{t} = 45$. Se usa solo para convertir las horas que están en el Plan de Estudios del MINEDUC (publicadas en horas pedagógicas).
- **$P^{Clases} \subseteq P$**: Subconjunto (definido exógenamente) de períodos válidos para asignar realización de clases. Actúa como máscara temporal para restringir qué períodos se pueden usar para actividades lectivas.
- **$PM_p \in \{0,1\}$**: Es 1 si el período $p$ corresponde a la franja temporal "Tarde"; 0 si corresponde a "Mañana" (dato cargado exógenamente). Actúa como máscara para establecer preferencias del establecimiento, por ejemplo, evitar que ciertas asignaturas se ubiquen en la franja de la tarde.

##### 5.2.1.2 Parámetros de estructura académica y plan de estudios MINEDUC

- **$\rho_c \in \{0,1\}$**: Régimen de Jornada del nivel o curso $c$ (1 = con JEC, 0 = sin JEC). En el presente modelamiento se ha asumido que todos los niveles de la enseñanza media están bajo el régimen JEC, por lo tanto este parámetro opera como una constante implícita ($\rho_c = 1$). *(No se elimina porque se deja para potenciales ampliaciones del modelamiento en instancias que sí tengan diferenciación entre niveles que puedan o no estar bajo el régimen JEC.)*
- **$L_{c,r}^{Tot} \in \mathbb{R}_+$**: Carga semanal total exacta, en horas pedagógicas, que debe programarse para el curso-paralelo $(c,r)$. Se define exógenamente e incorpora la carga obligatoria del Plan de Estudios, la oferta efectiva de asignaturas, la organización de optativas/electivas/diferenciadas, y el uso ya decidido de las horas de libre disposición.
- **$L_{c,r,a}^{Reg} \in \mathbb{R}_+$**: Carga semanal exacta, en horas pedagógicas, que debe programarse para la asignatura regular $a$ en el curso-paralelo $(c,r)$. Se define exógenamente y se asume previamente validada respecto de los mínimos curriculares exigidos por el Plan de Estudios MINEDUC.

##### 5.2.1.3 Parámetros del Plan de Estudios MINEDUC asociados a Asignaturas Optativas (1° Medio y 2° Medio)

- **$\sigma_{\pi,a}^{Opt} \in \mathbb{N}_{\ge 0}$**: Número de secciones predefinidas que se abren para la asignatura optativa $a$ en cada agrupamiento optativo $\pi$ ($\pi \in \Pi^{Opt}, a \in A^{Opt}$). $\sigma_{\pi,a}^{Opt} = 0$ significa que la asignatura no se ofrece en el agrupamiento; $\sigma_{\pi,a}^{Opt} \ge 1$ significa que se abren una o más secciones. Cada sección abierta pertenece a $G_{\pi,a}^{Opt}$ y debe formar parte del conjunto activo $\Omega^{Opt}$. Cuando el agrupamiento $\pi$ active una franja optativa mediante $U_{\pi,s,p}^{Opt}=1$, todas las secciones $(a,g) \in \Omega_\pi^{Opt}$ deberán programarse simultáneamente.

  *Validación de consistencia de datos para optativas simultáneas*: dado que todas las secciones optativas abiertas del nivel $c$ se programan en las mismas franjas $U_{\pi,s,p}^{Opt}$, las cargas semanales exactas de dichas secciones deben ser compatibles entre sí. Si se utiliza el parámetro $L_{\pi,a,g}^{Opt}$, debe verificarse que $L_{c,a,g}^{Opt} = L_c^{Opt} \; \forall (c,a,g) \in \Omega^{Opt}$, donde $L_c^{Opt}$ representa la cantidad de horas pedagógicas semanales asociadas a las franjas optativas del nivel $c$. Si las secciones optativas abiertas para un mismo nivel tienen cargas distintas, no pueden ser sincronizadas mediante una única variable $U_{c,s,p}^{Opt}$ sin introducir infactibilidad.
- **$L_\pi^{Opt} \in \mathbb{R}^+$**: Carga semanal exacta, en horas pedagógicas, que debe programarse para la franja optativa del agrupamiento $\pi \in \Pi^{Opt}$. Se define exógenamente y debe ser consistente con las cargas de todas las secciones optativas abiertas en dicho agrupamiento.

  *Condición de consistencia de datos*: dado que todas las secciones optativas abiertas de un mismo nivel se programan simultáneamente mediante una única variable $U_{\pi,s,p}^{Opt}$, debe verificarse que las cargas semanales de dichas secciones sean iguales: si se utiliza $L_{\pi,a,g}^{Opt}$, debe cumplirse $L_{\pi,a,g}^{Opt} = L_\pi^{Opt} \; \forall (\pi,a,g) \in \Omega^{Opt}$. Si esta igualdad no se cumple, no es válido usar una única variable $U_{\pi,s,p}^{Opt}$ para sincronizar todas las secciones optativas del nivel, porque se generaría una inconsistencia estructural en la programación. La carga semanal exacta se aplica por agrupamiento optativo, permitiendo que distintos paralelos del mismo nivel tengan franjas independientes si así se define exógenamente.
- **$L_{\pi,a,g}^{Opt} \in \mathbb{R}^+$** (se usa si se mantiene adicionalmente carga por sección): carga semanal exacta, en horas pedagógicas, que corresponde a la sección $g$ de la asignatura optativa $a$ en el agrupamiento $\pi$. Debe verificarse como condición de consistencia de datos que $L_{\pi,a,g}^{Opt} = L_\pi^{Opt}$ para toda sección abierta. Con esto se mantiene la posibilidad de registrar carga por sección, pero se evita el error estructural de sincronizar cargas distintas con una sola franja.
- **$Act_\pi^{Opt} \in \{0,1\}$**: Parámetro binario que indica si el agrupamiento optativo $\pi$ se encuentra activo. En el presente modelo, $\Pi^{Opt}$ debe contener únicamente agrupamientos activos; por tanto, puede asumirse $Act_\pi^{Opt} = 1$ para todo $\pi \in \Pi^{Opt}$. Si se desea cargar agrupamientos potenciales no activos, las variables y restricciones asociadas a $\pi$ deben condicionarse a $Act_\pi^{Opt}=1$.
- **$Mix_c^{Opt} \in \{0,1\}$**: Parámetro binario de validación de datos que indica si el establecimiento permite que los agrupamientos optativos $\pi \in \Pi^{Opt}$ del nivel $c$ contengan estudiantes de más de un paralelo. No crea por sí mismo los agrupamientos; solo valida la estructura exógena cargada en $\Pi^{Opt}$. $Mix_c^{Opt}=0 \Rightarrow |\pi|=1 \; \forall \pi \in \Pi^{Opt}: c(\pi)=c$; $Mix_c^{Opt}=1 \Rightarrow |\pi|\ge 1 \; \forall \pi \in \Pi^{Opt}: c(\pi)=c$. Además, $\forall \pi \in \Pi^{Opt}, |\{c:(c,r)\in\pi\}|\le 1$ (esta última condición impide mezclar niveles distintos en optativas, aun cuando $Mix_c^{Opt}=1$; queda como validación coherente con $\Pi^{Opt}$, no como parámetro de control directo).

##### 5.2.1.4 Parámetros del Plan de Estudios MINEDUC asociados a Asignaturas del Plan Común Electivo (3° Medio y 4° Medio)

- **$\sigma_{a,\pi}^{Elect} \in \mathbb{N}_{\ge 0}$** ($a \in A^{Elect}, \pi \in \Pi^{Elect}$): Número de secciones abiertas de la electiva $a$ en el agrupamiento $\pi$. $\sigma_{a,\pi}^{Elect}=0$ = no se ofrece; $\ge 1$ = se abren una o más secciones. Permite asignar cuáles electivas se ofrecen y abrir secciones al mezclar clases.
- **$L_{a,\pi,g}^{Elect} \in \mathbb{R}^+$** ($\forall a \in A^{Elect}, \pi \in \Pi^{Elect}, g \in G^{Elect}$): Carga semanal exacta, en horas pedagógicas, que debe programarse para la sección $g$ de la oferta electiva $(a,\pi)$. Se define exógenamente considerando la oferta abierta, el agrupamiento $\pi$, la cantidad de secciones $g$, y la carga curricular que debe recibir cada sección. *Obs.: este parámetro reemplaza la lógica de sumar los requerimientos curriculares de todos los cursos-paralelos participantes — una misma sección electiva puede recibir estudiantes de distintos cursos-paralelos, pero su carga horaria semanal se programa una sola vez como sección.*
- **$\zeta_{(c,r),\pi}^{Elect} \in \{0,1\}$** ($\pi \in \Pi^{Elect}, (c,r) \in R^{Med}, c \in C^{Med}$): Indicador de membresía de una clase $(c,r)$ dentro de un agrupamiento $\pi$. $=1$ indica que $(c,r)$ puede enviar estudiantes a las secciones electivas ofrecidas en $\pi$; $=0$ indica que no participa. Recuérdese que $\pi \in \Pi^{Elect}$ representa un pool de clases (niveles-paralelos) y/o niveles desde donde pueden provenir estudiantes que se mezclan para cursar electivas.
- **$\xi_{k,a,\pi}^{Elect} \in \{0,1\}$** ($k \in K^{Elect}, a \in A^{Elect}, \pi \in \Pi^{Elect}$): Indicador de membresía de la oferta $(a,\pi)$ dentro del grupo de simultaneidad $k$. Si $=1$, la oferta pertenece al grupo $k$ y RCP.04 se aplica al triple activo $(k,a,\pi) \in \Omega^{Elect}$; si $=0$, RCP.04 no aplica para ese triple. Validación de datos de entrada: $\sum_{k \in K^{Elect}} \xi_{k,a,\pi}^{Elect} \le 1 \; \forall a \in A^{Elect}, \forall \pi \in \Pi^{Elect}$ (impide que una misma oferta pertenezca a más de un grupo). Si se requiere que toda oferta abierta pertenezca obligatoriamente a un grupo: $\sum_{k \in K^{Elect}} \xi_{k,a,\pi}^{Elect} = 1 \; \forall a \in A^{Elect}, \forall \pi \in \Pi^{Elect} \text{ con } |G_{a,\pi}^{Elect}|>0$.
- **$\chi_{c,r,k}^{Elect} \in \{0,1\}$** ($\forall (c,r) \in R^{Med}, \forall k \in K^{Elect}$): Parámetro binario **derivado** (no es variable de decisión) que indica si el curso-paralelo $(c,r)$ participa en al menos una oferta electiva activa perteneciente al grupo $k$. Debe calcularse antes de construir las restricciones del solver: $\chi_{c,r,k}^{Elect} = \min\left\{1, \sum_{(a,\pi)\in\Omega_k^{Elect}} \zeta_{c,r,\pi}^{Elect}\right\}$. Equivalentemente: $\chi_{c,r,k}^{Elect}=1 \Leftrightarrow \exists(a,\pi)\in\Omega_k^{Elect}: \zeta_{c,r,\pi}^{Elect}=1$. Si $\Omega_k^{Elect}=\emptyset$, entonces $\chi_{c,r,k}^{Elect}=0$ para todo $(c,r)$. Se utiliza en RLE.02, RLE.04, RCP.04, RCP.02 y RJE.01 para bloquear el curso-paralelo cuando el grupo electivo $k$ se programa en un bloque $(s,p)$, evitando sobreconteo por varias ofertas o secciones simultáneas dentro del mismo grupo. *Nota: debe precomputarse desde $\zeta^{Elect}$ y $\Omega_k^{Elect}$ antes de su primer uso en RLE.02/RLE.04.*

##### 5.2.1.5 Parámetros del Plan de Estudios MINEDUC asociados a Asignaturas del Plan Común de Formación Diferenciada (3° Medio y 4° Medio)

- **$\sigma_{a,\pi}^{Dif} \in \mathbb{N}_{\ge 0}$** ($a \in A^{Dif}, \pi \in \Pi^{Dif}$): Número de secciones abiertas de la asignatura del Plan Diferenciado $a$ en el agrupamiento $\pi$. $\sigma_{a,\pi}^{Dif}=0$ significa que la asignatura no se ofrece en el agrupamiento $\pi$; $\sigma_{a,\pi}^{Dif}\ge 1$ significa que se abre una o más secciones de la asignatura $a$ en el agrupamiento $\pi$. Este parámetro permite: cuáles de las Asignaturas del Plan Diferenciado se ofrecen; abrir secciones al mezclar paralelos y niveles.
- **$L_{a,\pi,g}^{Dif} \in \mathbb{R}^+$** ($\forall a\in A^{Dif}, \forall\pi\in\Pi^{Dif}, \forall g\in G^{Dif}$): Carga semanal exacta, expresada en horas pedagógicas, que debe programarse para la sección $g$ de la oferta diferenciada $(a,\pi)$. Se define exógenamente por la administración del establecimiento, considerando la asignatura diferenciada abierta, el agrupamiento de estudiantes $\pi$, la cantidad de secciones $g$, y la carga curricular que debe recibir cada sección. *Obs.: este parámetro reemplaza la lógica de sumar los requerimientos curriculares de todos los cursos-paralelos participantes — una misma sección diferenciada puede recibir estudiantes de distintos cursos-paralelos; sin embargo, su carga horaria semanal se programa una sola vez como sección.*
- **$\zeta_{c,r,\pi}^{Dif} \in \{0,1\}$** ($\pi\in\Pi^{Dif}, (c,r)\in R^{Med}, c\in C^{Med}$): Indicador de membresía de una clase $(c,r)$ (nivel-paralelo) dentro de un agrupamiento $\pi$. $\zeta_{c,r,\pi}^{Dif}=1$ indica que la clase $(c,r)$ puede enviar estudiantes a las secciones de las asignaturas diferenciadas ofrecidas en $\pi$; $\zeta_{c,r,\pi}^{Dif}=0$ indica que la clase $(c,r)$ no participa en $\pi$. Recuérdese que $\pi\in\Pi^{Dif}$ representa un pool de clases (niveles-paralelos) desde donde pueden provenir estudiantes que se mezclan para cursar asignaturas del Plan Diferenciado.
- **$\xi_{k,a,\pi}^{Dif} \in \{0,1\}$** ($k\in K^{Dif}, a\in A^{Dif}, \pi\in\Pi^{Dif}$): Indicador de membresía de la oferta $(a,\pi)$ dentro del grupo de simultaneidad $k$. Si $\xi_{k,a,\pi}^{Dif}=1$, la oferta diferenciada $(a,\pi)$ pertenece al grupo $k$, por tanto las restricciones de simultaneidad de RCP.05 se aplican al triple activo $(k,a,\pi)\in\Omega^{Dif}$. Si $\xi_{k,a,\pi}^{Dif}=0$, la oferta no pertenece al grupo $k$, por tanto RCP.05 no debe aplicar restricciones para ese triple. Validación de datos de entrada: $\sum_{k\in K^{Dif}} \xi_{k,a,\pi}^{Dif} \le 1 \; \forall a\in A^{Dif}, \forall\pi\in\Pi^{Dif}$ (impide que una misma oferta diferenciada pertenezca a más de un grupo de simultaneidad). Si el establecimiento requiere que toda oferta diferenciada abierta pertenezca obligatoriamente a un grupo, la condición puede fortalecerse a igualdad para las ofertas con secciones abiertas: $\sum_{k\in K^{Dif}} \xi_{k,a,\pi}^{Dif} = 1 \; \forall a\in A^{Dif}, \forall\pi\in\Pi^{Dif}$ con $|G_{a,\pi}^{Dif}|>0$. Si se permite que una oferta diferenciada no pertenezca a ningún grupo, se mantiene la desigualdad $\le 1$.
- **$\chi_{c,r,k}^{Dif} \in \{0,1\}$** ($\forall(c,r)\in R^{Med}, \forall k\in K^{Dif}$): Parámetro binario **derivado** que indica si el curso-paralelo $(c,r)$ participa en al menos una oferta diferenciada activa perteneciente al grupo de simultaneidad $k$. No es una variable de decisión del modelo; debe calcularse como dato derivado antes de construir las restricciones del solver: $\chi_{c,r,k}^{Dif} = \min\left\{1, \sum_{(a,\pi)\in\Omega_k^{Dif}} \zeta_{c,r,\pi}^{Dif}\right\} \; \forall(c,r)\in R^{Med}, \forall k\in K^{Dif}$. Equivalentemente: $\chi_{c,r,k}^{Dif}=1 \Leftrightarrow \exists(a,\pi)\in\Omega_k^{Dif}: \zeta_{c,r,\pi}^{Dif}=1$. Por tanto, $\chi_{c,r,k}^{Dif}=1$ si el curso-paralelo $(c,r)$ pertenece a algún agrupamiento $\pi$ asociado a una oferta diferenciada activa del grupo $k$; $\chi_{c,r,k}^{Dif}=0$ si $\Omega_k^{Dif}=\emptyset$, para todo $(c,r)\in R^{Med}$. Este parámetro se utiliza posteriormente en RLE.02, RLE.04, RCP.05, RCP.02 y RJE.01 para bloquear el curso-paralelo cuando el grupo diferenciado $k$ se programa en un bloque $(s,p)$, evitando sobreconteo por la existencia de varias ofertas o secciones simultáneas dentro del mismo grupo. *Nota: $\chi^{Dif}$ queda definido antes de su primer uso en las restricciones lógicas esenciales.*

##### 5.2.1.6 Parámetros de preferencias de distribución semanal y continuidad

Estos parámetros gobiernan políticas internas del establecimiento sobre cómo se distribuyen las sesiones de cada asignatura en la semana y cuántos bloques consecutivos se permiten.

**Parámetros de distribución mínima por modalidad:**

- **$ReqDays_{c,r,a}^{Reg} \in \mathbb{Z}_+=\{1,2,3,4,5\}$** ($\forall (c,r) \in R^{Med}, \forall a \in A^{Reg}$): Cantidad mínima deseada de días en que debe distribuirse la asignatura regular $a$ del curso-paralelo $(c,r)$. Definida exógenamente como preferencia para evitar concentración excesiva. Es parte de una restricción **blanda** (penaliza $FO$), parámetro ajustable (tuning).
- **$ReqDays_{c,a}^{Opt} \in \mathbb{Z}_+=\{1,2,3,4,5\}$** ($\forall c \in C^{Opt}, \forall a \in A^{Opt}$ con $|G_{c,a}^{Opt}|>0$): Análogo para la asignatura optativa $a$ del nivel $c$.
- **$ReqDays_{a,\pi}^{Off} \in \mathbb{Z}_+=\{1,2,3,4,5\}$** ($\forall (a,\pi) \in \Omega^{Off}$): Análogo para la oferta electiva o diferenciada $(a,\pi)$.

**Parámetros de continuidad por modalidad:**

- **$MinRun_{c,a}^{Reg} \in \mathbb{Z}_{\ge 1}$** ($\forall c \in C^{Med}, \forall a \in A^{Reg}$): Mínimo de bloques consecutivos en que deben programarse clases para la asignatura $a$ del nivel $c$. Refleja políticas pedagógicas de "continuidad de bloques - carga cognitiva".
- **$MaxRun_{c,a}^{Reg} \in \mathbb{Z}_{\ge MinRun_{c,a}^{Reg}}$** ($\forall c \in C^{Med}, \forall a \in A^{Reg}$): Máximo de bloques consecutivos permitidos, para evitar saturación de carga cognitiva.
- **$MinRun_{c,a}^{Opt} \in \mathbb{Z}_{\ge 1}$** / **$MaxRun_{c,a}^{Opt} \in \mathbb{Z}_{\ge MinRun_{c,a}^{Opt}}$** ($\forall c \in C^{Opt}, \forall a \in A^{Opt}$ con $|G_{c,a}^{Opt}|>0$): Análogos para asignaturas optativas.
- **$MinRun_{a,\pi}^{Off} \in \mathbb{Z}_{\ge 1}$** / **$MaxRun_{a,\pi}^{Off} \in \mathbb{Z}_{\ge MinRun_{a,\pi}^{Off}}$** ($\forall (a,\pi) \in \Omega^{Off}$): Análogos para ofertas electivas/diferenciadas.
- **$MaxDay_c^{\rho_c} \in \mathbb{Z}_+$**: Máximo de horas pedagógicas de clase por día permitidas para el curso $c$ bajo el régimen de jornada $\rho_c$. Definido exógenamente.
- **$M^{day} \in \mathbb{Z}_+$**: Cota grande segura para activar variables binarias de presencia diaria de una asignatura u oferta. $M^{day} = |D| \cdot |P^{Clases}|$. Se utiliza en RPE.03 para vincular la existencia de clases en un día con las variables $\Gamma^{Reg}$, $\Gamma^{Opt}$ y $\Gamma^{Off}$.

##### 5.2.1.7 Parámetros de activación asociados a "permisos" para destinar usos a los bloques

- **$L_{a,p} \in \{0,1\}$**: Permiso de dictar $a$ en el período $p$ (1 = permitido; 0 = prohibido).
- **$Rec_p \in \{0,1\}$**: Bloques que son recreo (1 = recreo; 0 = no). Si $Rec_p=1$, entonces $x_{d,c,r,a,s,p}=0$.
- **$Col_p^{Est} \in \{0,1\}$**: Bloques/períodos $p$ posibles habilitados para colación de estudiantes. Aplica a todos los días de la semana.
- **$ReqCol_{c,r,s}^{Est} \in \{0,1\}$**: Parámetro operativo exógeno que indica si el curso-paralelo $(c,r)$ debe tener colación estudiantil el día $s$. Vale 1 si la administración requiere que $(c,r)$ almuerce el día $s$, y 0 en caso contrario. No es decidido por el solver; debe cargarse como dato de entrada según la organización diaria definida por el establecimiento.

#### 5.2.2 Parámetros relacionados con los docentes

##### 5.2.2.1 Parámetros relativos a atributos de los docentes

- **$J_d^{Contr} \in \mathbb{Z}_+$**: Jornada laboral contractual semanal del docente $d$ (en minutos, admite solo múltiplos de 60). Dato conocido de la relación laboral.
- **$Pjef_{d,c,r} \in \{0,1\}$**: Habilitación del docente $d$ para asumir rol de "Profesor Jefe" en curso $c$, paralelo $r$.
- **$Q_{d,c,a} \in \{0,1\}$**: Habilitación del docente $d$ para dictar la asignatura $a$ en el nivel/curso $c$, de acuerdo con su formación y normativa MINEDUC.
- **$Disp_{d,s,p} \in \{0,1\}$**: Disponibilidad del docente $d$ el día $s$ en el período/bloque $p$. Si $=1$, el docente está disponible en $(s,p)$; si $=0$, no puede ser asignado a clases, actividades no lectivas, recreos ni presencia laboral en ese período, salvo excepción explícita del modelo.

##### 5.2.2.2 Parámetros asociados a la legislación laboral y educacional en materia de condiciones para el ejercicio de la función docente

- **$JMax_d^{Contr}$**: Jornada laboral máxima contractual semanal permitida por la legislación para cualquier docente $d$ (minutos, múltiplos de 60). $JMax_d^{Contr} = 44 \times 60 = 2460$. *Fuentes: artículo 55 de la Ley 19.070 (Estatuto Docente), artículo 22 del Código del Trabajo, Ley 21.561 (Reforma 40 horas).*
- **$\psi \in \mathbb{R}_+$**: Proporción máxima del tiempo lectivo que se puede asignar a un docente respecto de su Jornada semanal para funciones docentes. **$\psi = 0.65$ (constante)**. Controla la relación en RLD.02 mediante $T_d^L \le \psi \cdot J_d^{FxDoc}$, donde $T_d^L$ es el tiempo lectivo semanal asignado y $J_d^{FxDoc}$ el tiempo semanal total asignado a funciones docentes. Permite calcular el Tiempo Mínimo Contractual semanal para el ejercicio de funciones docentes (art. 4° transitorio Ley 20.903 y Resolución Exenta N.º 0187/2023 de la Superintendencia de Educación).
- **$\mathcal{r} \in \mathbb{Z}_+$**: Cantidad mínima de minutos de recreo que debe asignarse al docente $d$, por cada hora pedagógica lectiva semanal asignada. $\mathcal{r} = 4$ (minutos por cada hora pedagógica semanal asignada al docente). Permite calcular el Tiempo Mínimo de recreo docente ($TMin_d^R$) a partir del tiempo lectivo semanal $T_d^L$: $TMin_d^R = \frac{\mathcal{r}}{\mathcal{t}} \cdot T_d^L$. *Fuente legal: Ley 20.903 y artículo 129 del D.S. 453 MINEDUC.*
- **$\Theta \in \mathbb{Z}_+$**: Umbral legal de trabajo continuo que activa la exigencia de interrupción o colación docente. $\Theta = 300$ minutos. No debe aplicarse sobre la suma total diaria de actividades del docente, sino sobre ventanas continuas de trabajo definidas en $W^{Doc}$. *Fuentes: artículo 34 del Código del Trabajo y jurisprudencia administrativa de la Dirección del Trabajo, Ord. N° 5196 (09/10/2018).*
- **$MaxLabDay_d \in \mathbb{Z}_+$**: Tope de permanencia laboral diaria para el docente $d$ (minutos por día) = 10 horas = 600 minutos (artículo 28 del Código del Trabajo, Chile).
- **$MinNL \in \mathbb{Z}_+$**: Duración mínima deseada para una secuencia de tiempo no lectivo asignada a un docente, en minutos. $MinNL = 90$. Se utiliza en RPE.05 para penalizar, como restricción blanda, las secuencias de tiempo no lectivo que no alcanzan una duración acumulada mínima de 90 minutos. *(Transforma la regla de 90 minutos en un parámetro calibrable y explícito para el solver.)*

#### 5.2.3 Parámetros de penalización (peso)

- **$\lambda^{Huec} \in \mathbb{R}_+$**: Penalización para desincentivar huecos internos dentro del tramo diario de permanencia física del docente. Actúa como penalización secundaria de compactación: una vez que la FO principal minimiza $Perm_d^{Fis}$, $\lambda^{Huec}$ permite preferir horarios con menos bloques vacíos internos. Su calibración debe evitar que la penalización por huecos domine el término principal de permanencia física. En términos operativos, la penalización por un hueco típico (ej. un bloque de 45 min) debe equivaler a pocos minutos de presencia adicional, no a decenas.

  *Regla de calibración*: se define un equivalente en minutos $m^*$ que se considere "costo" por un hueco de un bloque: $\lambda^{Huec} \cdot \delta_p \approx m^* \Rightarrow \lambda^{Huec} \approx \frac{m^*}{\delta_p}$. Con $\delta_p = 45$ min y $m^* = 10-20$ min, resulta $\lambda^{Huec} \in [0.22; 0.44]$ (un hueco de 45 minutos pesa el equivalente a añadir 10 a 20 minutos de presencia).

  *Rangos sugeridos*: Conservador $\lambda^{Huec} \approx 0.15$; Moderado $\lambda^{Huec} \approx 0.25-0.40$; Agresivo $\lambda^{Huec} \ge 0.50$.

  *Procedimiento de ajuste*: arrancar con $\lambda^{Huec}=0.30$; ejecutar prueba piloto (2-3 soluciones) comparando presencia total, N° de huecos y su distribución; ajuste fino — si aún hay muchos huecos sin mejorar presencia, aumentar $\lambda^{Huec}$; si la presencia aumenta para cerrar huecos "a cualquier costo", disminuir $\lambda^{Huec}$. Se puede estabilizar por subconjuntos de profesores ($D^{Bas-1}, D^{Bas-2}, D^{Med}$), usando penalizaciones por subconjunto.
- **$\lambda^{LM,PM} \in \mathbb{R}_+$**: Penalización para desincentivar que ciertas asignaturas se programen en bloques de tarde, privilegiando su ubicación en la mañana (política pedagógica interna, no restricción normativa). $LM_a \in \{0,1\}$ (1 si $a$ tiene preferencia de programación en la mañana) y $PM_p \in \{0,1\}$ (1 si el período $p$ es "Tarde") son máscaras de datos exógenas.

  *Regla de calibración*: costo pedagógico $m^*$ (minutos) por un bloque LM en tarde: $\lambda^{LM,PM} \cdot \delta_p \approx m^* \Rightarrow \lambda^{LM,PM} \approx \frac{m^*}{\delta_p}$. Con $\delta_p=45$ min y $m^*=9-16$ min, resulta $\lambda^{LM,PM} \in [0.20; 0.35]$.

  *Rangos sugeridos*: Conservador $\approx (0.10; 0.20)$ ≡ 4.5–9 min; Moderado $\approx (0.20; 0.35)$ ≡ 9–16 min; Agresivo $\ge (0.40; 0.60)$ ≡ 16–27 min.

  *Procedimiento de ajuste*: arrancar con $\lambda^{LM,PM}=0.30$; prueba piloto comparando presencia total y N° de asignaciones de Matemáticas/Lenguaje en la tarde; ajustar según si predominan asignaciones en tarde (subir peso) o si la presencia aumenta para evitarlas "a cualquier costo" (bajar peso).
- **$\lambda_{days}^{Reg}, \lambda_{days}^{Opt}, \lambda_{days}^{Off} \in \mathbb{R}_+$**: Penalización asociada a la preferencia del establecimiento de distribuir la realización de asignaturas regulares / optativas / electivas-diferenciadas en distintos días de la semana, según la carga total semanal de tales asignaturas. Desincentivan soluciones donde la programación no cumple los días mínimos declarados. *Observación: cada peso penaliza exclusivamente la holgura de su propia modalidad ($\lambda_{days}^{Reg} \to \varsigma_{c,r,a}^{Reg}$; $\lambda_{days}^{Opt} \to \varsigma_{c,a}^{Opt}$; $\lambda_{days}^{Off} \to \varsigma_{a,\pi}^{Off}$) — no deben intercambiarse pesos entre modalidades.*
- **$\lambda_{run}^{Reg,Max}$ / $\lambda_{run}^{Reg,Min}$**: Penalización asociada al incumplimiento de continuidad máxima/mínima (bloques seguidos) para asignaturas regulares, según $MaxRun_{c,a}^{Reg}$/$MinRun_{c,a}^{Reg}$.
- **$\lambda_{run}^{Opt,Max}$ / $\lambda_{run}^{Opt,Min}$**: Análogos para asignaturas optativas.
- **$\lambda_{run}^{Off,Max}$ / $\lambda_{run}^{Off,Min}$**: Análogos para ofertas electivas/diferenciadas.
- **$\lambda_{NL90} \in \mathbb{R}_+$**: Peso de penalización asociado a RPE.05. Penaliza los minutos faltantes para que una secuencia de tiempo no lectivo docente alcance la duración mínima deseada $MinNL=90$ minutos. Su calibración debe evitar que esta preferencia domine la función objetivo principal de permanencia física, porque se trata de una condición blanda y no de una restricción de factibilidad.

> **Nota general de consistencia de dominios**: todo parámetro indexado por modalidad debe definirse sobre el dominio exacto en que será usado. Para asignaturas regulares se utilizará $(c,r,a)$, para optativas $(c,a)$, y para electivas/diferenciadas $(a,\pi) \in \Omega^{Off}$. No deben generarse restricciones sobre combinaciones inexistentes de asignaturas, agrupamientos o secciones.

### 5.3 Variables

#### 5.3.1 Variable objetivo de alto nivel

- **$Perm_d^{Fis}$**: Permanencia física semanal (en minutos) del docente $d$. Variable a optimizar. Tipo: Entera. Se calcula como $Perm_d^{Fis} = \sum_{s \in S} Span_{d,s}$, donde $Span_{d,s}$ representa la permanencia física diaria del docente $d$ en el día $s$, medida como el tramo entre el inicio del primer bloque con presencia y el término del último bloque con presencia.

  *Observación*: **no** debe calcularse como $J_d^{FxDoc} + T_d^{Col}$, porque esa expresión suma bloques con actividad laboral y colación, pero no necesariamente mide el tramo físico diario entre entrada y salida.

#### 5.3.2 Variables binarias de asignación de clases

- **$x_{d,c,r,a,s,p} \in \{0,1\}$**: Asignación de clase regular al docente $d$, en el curso-paralelo $(c,r) \in R^{Med}$, asignatura regular $a \in A^{Reg}$, el día $s \in S$ en el período $p \in P^{Clases}$. $1$ = se asigna; $0$ = no se asigna. *(Clase regular corresponde a las contenidas en el Plan de Estudios que no son optativas — Música y Artes Visuales para 1° y 2° medio — ni forman parte del Plan Común Electivo ni Diferenciado.)*
- **$x_{d,\pi,a,g,s,p}^{Opt} \in \{0,1\}$**: Asignación de clase optativa al docente $d$, para dictar la sección $g \in G_{\pi,a}^{Opt}$ de la asignatura optativa $a \in A^{Opt}$, en el agrupamiento optativo $\pi \in \Pi^{Opt}$, el día $s$ y período $p \in P^{Clases}$. Permite al solver crear variables optativas tanto por paralelo individual como por agrupamiento de paralelos.
- **$x_{d,a,\pi,g,s,p}^{Elect} \in \{0,1\}$**: Asignación de clase electiva al docente $d$, para dictar la sección $g \in G_{a,\pi}^{Elect}$ de la asignatura electiva $a \in A^{Elect}$ en el agrupamiento $\pi \in \Pi^{Elect}$, en el día $s$, período $p$. ($\pi$ agrupa cursos-paralelos desde donde provienen estudiantes que comparten la misma oferta electiva.)
- **$x_{d,a,\pi,g,s,p}^{Dif} \in \{0,1\}$**: Asignación de clase de asignatura del Plan Diferenciado al docente $d$, para dictar la sección $g \in G_{a,\pi}^{Dif}$ de la asignatura $a \in A^{Dif}$ en el agrupamiento $\pi \in \Pi^{Dif}$, en el día $s$, período $p$.

#### 5.3.3 Variables binarias de selección docente por asignatura, modalidad y grupo receptor

Este grupo de variables permite identificar qué docente queda seleccionado para impartir una asignatura durante la semana, según la modalidad curricular y el grupo receptor correspondiente. No representan una clase ubicada en un día y período específico, sino una decisión de asignación docente de nivel superior, que luego se vincula con las variables horarias $x$. Su incorporación permite asegurar que una misma asignatura, sección u oferta no sea fragmentada entre varios docentes a lo largo de la semana.

- **$z_{d,c,r,a}^{Reg} \in \{0,1\}$**: Selección del docente $d$ para impartir asignatura regular $a$ al curso-paralelo $(c,r)$. $1$ = docente $d$ es seleccionado; $0$ = no.
- **$z_{d,\pi,a,g}^{Opt} \in \{0,1\}$**: Selección del docente $d$ para impartir la sección $g$ de la asignatura optativa $a$ en el agrupamiento optativo $\pi$.
- **$z_{d,a,\pi,g}^{Elect} \in \{0,1\}$**: Selección del docente $d$ para impartir la sección $g$ de la oferta electiva $(a,\pi)$.
- **$z_{d,a,\pi,g}^{Dif} \in \{0,1\}$**: Selección del docente $d$ para impartir la sección $g$ de la oferta diferenciada $(a,\pi)$.

#### 5.3.4 Variables binarias y auxiliares de uso del tiempo docente

- **$B_{d,s,p} \in \{0,1\}$**: Asignación de bloque de recreo al docente $d$, el día $s$, en el período $p$. Se usa para computar $T_d^R$ y garantizar consistencia entre recreos de estudiantes y asignación al docente en dichos recreos en su jornada.
- **$n_{d,s,p} \in \{0,1\}$**: Asignación de bloque no lectivo al docente $d$ el día $s$, en el período $p$. Permite diferenciar claramente "presencia sin clase" de la simple ausencia.
- **$StartNL_{d,s,p} \in \{0,1\}$**: Variable auxiliar binaria que indica si en el período $p$ comienza una secuencia de tiempo no lectivo para el docente $d$, en el día $s$. Toma valor 1 cuando $n_{d,s,p}=1$ y el período de clase inmediatamente anterior no tiene tiempo no lectivo asignado al mismo docente. Se utiliza en RPE.05.
- **$\varsigma_{d,s,p}^{NL90} \ge 0$** ($\forall d \in D, \forall s \in S, \forall p \in P^{Clases}$): Variable de holgura no negativa que mide los minutos faltantes para que una secuencia de tiempo no lectivo iniciada en $p$ alcance la duración mínima deseada $MinNL=90$ minutos. Se penaliza mediante $\lambda_{NL90}$. Si la secuencia alcanza al menos 90 minutos, la holgura puede tomar valor 0.
- **$Col_{d,s,p}^{Doc} \in \{0,1\}$**: Asignación de bloque de colación al docente $d$ el día $s$, en el período $p$. Se usa para calcular $T_d^{Col}$ y garantizar que, si se activa la variable de requerimiento de colación diaria, exista exactamente un bloque de colación en la franja permitida.
- **$ReqCol_{d,s}^{Doc} \in \{0,1\}$**: Variable auxiliar binaria que indica si al docente $d$, en el día $s$, se le requiere asignar colación docente como resultado de la aplicación de RLD.03. No debe activarse por el total diario acumulado de actividades ni por decisión libre del solver, sino únicamente por la existencia de al menos una ventana continua de trabajo que requiera interrupción. Toma valor 1 si existe una ventana continua que justifica colación docente en el día $s$, y 0 en caso contrario. Cuando $=1$, RLD.03 obliga a asignar exactamente un bloque de colación docente en una franja permitida. Se activa cuando el docente tiene una jornada laboral continua $\ge$ 5 horas (300 minutos).
- **$NeedCol_{d,s,p,q}^{Doc} \in \{0,1\}$** ($\forall d \in D, \forall s \in S, \forall (p,q) \in W^{Doc}$): Variable auxiliar binaria que indica si la ventana continua $(p,q) \in W^{Doc}$, en el día $s$, para el docente $d$, justifica activar el requerimiento de colación docente. Toma valor 1 cuando todos los períodos de la ventana se encuentran cubiertos por actividad laboral docente o por colación docente. Toma valor 0 si dentro de la ventana existe al menos un período que no corresponde a actividad laboral ni a colación docente.

#### 5.3.5 Variables de presencia "paraguas" y "marcadores" diarios para docentes

- **$Y_{d,s,p} \in \{0,1\}$**: Variable binaria de presencia o actividad registrada del docente $d$ en el día $s$, período $p$. Toma valor 1 si el docente realiza alguna actividad registrada en ese bloque: clase, recreo docente, actividad no lectiva o colación docente. Toma valor 0 si no tiene actividad registrada en ese bloque. Permite identificar el primer y último bloque con presencia registrada del docente. La permanencia física diaria **no** se calcula como $\sum_p Y_{d,s,p}\delta_p$, sino mediante $Span_{d,s}$.
- **$ActDay_{d,s} \in \{0,1\}$**: Variable binaria que indica si el docente $d$ tiene al menos un bloque con presencia o actividad registrada en el día $s$. Se usa para asegurar la correcta definición del primer y último bloque de presencia diaria.
- **$f_{d,s,p} \in \{0,1\}$**: Indicador de que $p$ es el primer período con presencia del docente $d$ el día $s$. Se usa para identificar el inicio de la jornada diaria y calcular la amplitud temporal de permanencia diaria (span).
- **$\ell_{d,s,p} \in \{0,1\}$**: Indicador de que $p$ es el último período con presencia del docente $d$ el día $s$. Se usa, junto con $f_{d,s,p}$, para determinar la amplitud temporal de permanencia diaria (span).
- **$Huec_{d,s,p} \in \{0,1\}$**: 1 si el bloque $(s,p)$ es un hueco interno (sin presencia) entre dos bloques con presencia el mismo día; 0 en caso contrario. Se utiliza para construir el término de penalización por huecos y refinar soluciones con igual permanencia pero distinta "compactación" diaria.
- **$Pre_{d,s,p} \in \{0,1\}$**: Variable auxiliar binaria que indica si, para el docente $d$, en el día $s$, existe al menos un período con presencia registrada antes del período $p$. Se utiliza en RLD.07 para detectar correctamente huecos internos.
- **$Post_{d,s,p} \in \{0,1\}$**: Variable auxiliar binaria que indica si existe al menos un período con presencia registrada después del período $p$. Se utiliza en RLD.07 para detectar correctamente huecos internos.
- **$Span_{d,s} \in \mathbb{Z}_+$**: Variable entera acumuladora que representa la permanencia física diaria del docente $d$ en el día $s$, medida como el tramo entre el inicio del primer período con presencia registrada y el término del último período con presencia registrada. Se calcula como:

  $$Span_{d,s} = \sum_{p \in P} \tau_p^{fin} \cdot \ell_{d,s,p} - \sum_{p \in P} \tau_p^{ini} \cdot f_{d,s,p} \qquad \forall d \in D, \forall s \in S$$

  Si el docente no tiene presencia registrada en el día $s$, entonces $ActDay_{d,s}=0$, no se activa ningún primer ni último bloque, y $Span_{d,s}=0$.

#### 5.3.6 Variables auxiliares para "nivel-paralelo" y franjas especiales

- **$u_{c,r,s,p} \in \{0,1\}$**: Indicador de "curso-paralelo ocupado". $u_{c,r,s,p}=1$ si el curso-paralelo $(c,r)$ queda ocupado curricularmente en el día $s$, período $p$, ya sea por una clase regular, franja optativa, franja electiva o franja del Plan Diferenciado. Esta variable cuenta el bloque una sola vez para el curso-paralelo, aunque internamente existan varias secciones u ofertas simultáneas. Toma valor 0 si el curso-paralelo no tiene actividad curricular en ese bloque.

  Sirve para: (1) garantizar que un curso-paralelo no tenga más de una clase simultánea en un mismo bloque; (2) formular reglas de distribución y continuidad que dependen solo del curso (evitar saturación diaria, reservar bloques libres en ciertas franjas, etc.), operando como un "interruptor" por curso-paralelo sin involucrar índices de docentes $d$ ni asignaturas $a$; (3) computar la carga horaria efectiva del curso-paralelo en minutos, contando cada bloque ocupado una sola vez, con independencia de cuántas secciones, docentes u ofertas simultáneas estén asociadas a ese bloque.
- **$v_{d,s,p} \in \{0,1\}$**: Indicador "docente en clase" (independiente del curso). $v_{d,s,p}=1$ si el docente $d$ está impartiendo alguna clase en cualquier $(c,r)$ el día $s$ en el período $p$. Permite separar "presencia" ($Y$) de "clase" ($v$), y por diferencia identificar tiempo no lectivo y huecos: $Tiempo\ no\ clases = (Y\times\delta_p)-(v\times\delta_p)$; $Tiempo\ muerto = (Y\times\delta_p)-[(v\times\delta_p)+(r\times\delta_p)+(l\times\delta_p)+(n\times\delta_p)]$. Asegura el no solapamiento del docente de forma limpia: $\sum_{d,a} x_{d,c,r,a,s,p} = v_{c,r,s,p} \Rightarrow v_{c,r,s,p} \le 1$. También ayuda a expresar compactación de la carga, límites diarios, continuidad y descansos.
- **$U_{\pi,s,p}^{Opt} \in \{0,1\}$**: Indicador de bloques de asignaturas optativas, por agrupamiento optativo. Señala que un período $p$ en un día $s$ del agrupamiento $\pi$ ha sido asignado para realización de asignatura optativa. Se usa para expresar la simultaneidad rígida por nivel, sin "ensuciar" variables generales: si $U_{\pi,s,p}^{Opt}=1$, entonces todas las secciones optativas abiertas del agrupamiento $\pi$ (todos los elementos $(a,g) \in \Omega_\pi^{Opt}$) deben programarse en el mismo día $s$ y período $p$; si $=0$, no puede programarse ninguna sección optativa de $\pi$ en ese bloque.
- **$U_{k,s,p}^{Elect} \in \{0,1\}$** ($k \in K^{Elect}$): Variable auxiliar binaria para el grupo de asignaturas electivas parte de $k \in K^{Elect}$. Indica que el período $p$ del día $s$ ha sido asignado para que se dicten simultáneamente las asignaturas agrupadas en $k$.
- **$U_{k,s,p}^{Dif} \in \{0,1\}$** ($k \in K^{Dif}$): Análogo para el grupo de asignaturas del Plan Diferenciado parte de $k \in K^{Dif}$.

#### 5.3.7 Variables auxiliares para colación de estudiantes

- **$Col_{c,r,s,p}^{Est} \in \{0,1\}$** ($\forall (c,r) \in R^{Med}, \forall s \in S, \forall p \in P$): Variable binaria de decisión que indica si el curso-paralelo $(c,r)$ toma colación estudiantil el día $s$, período $p$. Debe activarse solo en períodos pertenecientes a $P^{Col-Est}$, y no puede superponerse con actividad curricular del curso-paralelo.

#### 5.3.8 Variables auxiliares acumuladoras

- **$J_d^{Fx\,doc}$**: Tiempo semanal total asignado al docente $d$ para funciones docentes, en minutos. Suma del tiempo lectivo, no lectivo programado y de recreo asignado. Variable auxiliar acumuladora. Tipo: Entera. Se calcula como $J_d^{Fx\,doc} = T_d^L + T_d^{NL} + T_d^R$, o directamente como:

  $$J_d^{Fx\,doc} = \sum_{s \in S}\sum_{p \in P} (v_{d,s,p}+n_{d,s,p}+B_{d,s,p}) \cdot \delta_p \qquad \forall d \in D$$

  $J_d^{Fx\,doc}$ mide el tiempo semanal asignado a funciones docentes. No debe confundirse con $Perm_d^{Fis}$ (que se calcula mediante la suma de los *spans* diarios: $Perm_d^{Fis} = \sum_{s\in S} Span_{d,s}$). Por tanto, $J_d^{FxDoc}$ se usa para restricciones laborales de jornada y proporción lectiva, mientras que $Perm_d^{Fis}$ se usa como término principal de la función objetivo. El tiempo de colación docente $Col_{d,s,p}^{Doc}$ **no** se incluye en $J_d^{FxDoc}$, porque no forma parte de la jornada laboral, aunque sí incide en la permanencia física del docente en el establecimiento.
- **$JMin_d^{Fx\,doc}$ — SE ELIMINA**: No se define $JMin_d^{FxDoc}$ como variable del modelo. La condición normativa de proporción máxima de tiempo lectivo se controla directamente en RLD.02 mediante $T_d^L \le \psi \cdot J_d^{FxDoc}$. Si se desea reportar posteriormente una jornada mínima equivalente para fines de interpretación administrativa, puede calcularse fuera del solver como indicador derivado: $JMin_d^{FxDoc,Rep} = 60 \cdot \left\lceil \frac{T_d^L}{60\cdot\psi} \right\rceil$ (redondeo hacia arriba cuando el resultado tenga decimales). Este indicador de reporte no forma parte del modelo de optimización.
- **$T_d^L$**: Tiempo lectivo semanal (clases en aula) asignado al docente $d$, en minutos. Variable auxiliar acumuladora. Tipo: Entera. Se calcula como:

  $$T_d^L = \sum_{s\in S}\sum_{p\in P^{Clases}} \{v_{d,s,p}\cdot\delta_p\} \qquad \forall d \in D$$

  La variable $v_{d,s,p}$ resume si el docente $d$ realiza actividad lectiva en el día $s$, período $p$, con independencia de si la clase corresponde a una asignatura regular, optativa, electiva o diferenciada. *(No se requiere sumar directamente todas las variables $x$ por modalidad para calcular $T_d^L$.)*
- **$T_d^{NL}$**: Tiempo no lectivo semanal asociado al docente $d$, en minutos. Variable auxiliar acumuladora. Tipo: Entera. $T_d^{NL} = \sum_{s\in S}\sum_{p\in P} \{n_{d,s,p}\times\delta_p\}$
- **$T_d^R$**: Tiempo de recreo semanal asignado al docente $d$, en minutos. Variable auxiliar acumuladora. Tipo: Entera. $T_d^R = \sum_{s\in S}\sum_{p\in P} \{B_{d,s,p}\times\delta_p\} \; \forall d\in D$. Dado que $B_{d,s,p}$ solo puede activarse en períodos de recreo, la suma se restringe explícitamente a $P^{Recr}$.
- **$TMin_d^R$**: Tiempo mínimo semanal de recreo que debe cumplir el docente $d$, en minutos. Variable auxiliar acumuladora. Tipo: Entera. Se calcula a partir del tiempo lectivo semanal $T_d^L$, considerando que la normativa exige $\mathcal{r}=4$ minutos de recreo por cada hora pedagógica lectiva de duración $\mathcal{t}$: $TMin_d^R = \frac{\mathcal{r}}{\mathcal{t}}\cdot T_d^L$, o equivalentemente $TMin_d^R = \mathcal{r}\cdot\left(\frac{\sum_{s\in S}\sum_{p\in P^{Clases}} v_{d,s,p}\cdot\delta_p}{\mathcal{t}}\right) \; \forall d\in D$. Esta formulación calcula el mínimo de recreo en función de la cantidad de horas pedagógicas lectivas efectivamente asignadas al docente, no en función del número simple de bloques en los que $v_{d,s,p}=1$.
- **$T_d^{Col}$**: Tiempo de colación semanal asignado al docente $d$ en minutos. Variable auxiliar acumuladora. Tipo: Entera. $T_d^{Col} = \sum_{s\in S}\sum_{p\in P} \{Col_{d,s,p}^{Doc}\times\delta_p\}$

#### 5.3.9 Otras variables auxiliares, indicadores (flag) y acumuladoras

- **$TO_{d,s}$**: Variable auxiliar acumuladora. Cantidad de minutos correspondiente a "huecos" internos (sin asignación de presencia) para el docente $d$ el día $s$. Tipo: Entero. $TO_{d,s} = Span_{d,s} - \sum_p (\delta_p \times Y_{d,s,p})$
- **$\Gamma_{c,r,a,s}^{Reg} \in \{0,1\}$**: Variable auxiliar (flag) de activación por día. Identifica si una asignatura regular $a$, del nivel $c$, paralelo $r$, se imparte en el día $s$. Es 1 si la asignatura se imparte en cualquier bloque del día; 0 si no se imparte en ningún bloque. Se usa para modelar la preferencia del colegio de que las asignaturas se distribuyan en más de un día según su carga semanal.
- **$\Gamma_{\pi,a,s}^{Opt} \in \{0,1\}$**: Análogo para identificar si una asignatura optativa $a$, del agrupamiento optativo $\pi$, se imparte en el día $s$.
- **$\Gamma_{a,\pi,s}^{Off} \in \{0,1\}$**: Análogo para identificar si una asignatura Electiva o del Plan Diferenciado, bajo la oferta $(a,\pi)$, se imparte en el día $s$.
- **$\varsigma_{c,r,a}^{Reg} > 0$**: Variable de holgura (no negativa) para medir el déficit de días y generar penalización en la FO, cuando las horas de asignaturas regulares no se distribuyen en distintos días según las preferencias declaradas por el colegio.
- **$\varsigma_{\pi,a}^{Opt} > 0$**: Análoga para asignaturas optativas.
- **$\varsigma_{a,\pi}^{Off} > 0$**: Análoga para asignaturas electivas y/o del Plan Diferenciado.
- **$X_{c,r,a,s,p}^{Reg} \in \{0,1\}$**: Variable auxiliar binaria que indica si la asignatura regular $a$ del curso-paralelo $(c,r)$ se encuentra programada en el día $s$, período $p$. $X_{c,r,a,s,p}^{Reg} = \sum_{d\in D} x_{d,c,r,a,s,p}$. Dado que RLE.02 impide el solapamiento del curso-paralelo, esta suma toma valor 0 o 1. Se usa para modelar la preferencia del colegio de que las asignaturas se organicen en bloques seguidos.
- **$X_{\pi,a,s,p}^{Opt} \in \{0,1\}$**: Variable auxiliar binaria que indica si la asignatura optativa $a$, asociada al agrupamiento optativo $\pi$, se encuentra programada en el día $s$, período $p$, considerando todas sus secciones abiertas.
- **$X_{a,\pi,s,p}^{Off} \in \{0,1\}$**: Variable auxiliar binaria que indica si la oferta electiva o diferenciada $(a,\pi)$ se encuentra programada en el día $s$, período $p$, considerando sus secciones abiertas.

> **Nota de consistencia de variables auxiliares**: las variables auxiliares $X, \Gamma, U, Start$ y $\varsigma$ deben definirse con los mismos dominios de las variables y restricciones que las utilizan. En particular, las variables asociadas a $Off$ deben indexarse por $(a,\pi) \in \Omega^{Off}$, y no por combinaciones genéricas $a,\pi$ sin validación de existencia.

### 5.4 Función Objetivo

$$
\begin{aligned}
\min FO \;=\; & \sum_{d \in D} \sum_{s \in S} Span_{d,s} \\
+\; & \lambda^{Huec} \cdot \sum_{d \in D}\sum_{s \in S}\sum_{p \in P} Huec_{d,s,p}\cdot\delta_p \\
+\; & \lambda^{LM,PM} \cdot \Bigg[ \sum_{(c,r)\in R^{Med}}\sum_{a\in A^{Reg}}\sum_{s\in S}\sum_{p\in P^{Clases}} X_{c,r,a,s,p}^{Reg}\cdot\delta_p\cdot(LM_a\cdot PM_p) \\
& \quad + \sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}}\sum_{s\in S}\sum_{p\in P^{Clases}} X_{\pi,a,s,p}^{Opt}\cdot\delta_p\cdot(LM_a\cdot PM_p) \\
& \quad + \sum_{s\in S}\sum_{p\in P^{Clases}}\sum_{(a,\pi)\in\Omega^{Off}} X_{a,\pi,s,p}^{Off}\cdot\delta_p\cdot(LM_a\cdot PM_p) \Bigg] \\
+\; & \lambda_{days}^{Reg}\cdot \sum_{(c,r)\in R^{Med}}\sum_{a\in A^{Reg}} \varsigma_{c,r,a}^{Reg} \\
+\; & \lambda_{days}^{Opt}\cdot \sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}} \varsigma_{\pi,a}^{Opt} \\
+\; & \lambda_{days}^{Off}\cdot \sum_{(a,\pi)\in\Omega^{Off}} \varsigma_{a,\pi}^{Off} \\
+\; & FO^{Run} \\
+\; & FO^{NL90}
\end{aligned}
$$

Donde:

$$
\begin{aligned}
FO^{Run} = \; & \lambda_{run}^{Reg,Min}\sum \varsigma^{Reg,Min} + \lambda_{run}^{Reg,Max}\sum \varsigma^{Reg,Max} \\
+\; & \lambda_{run}^{Opt,Min}\sum \varsigma^{Opt,Min} + \lambda_{run}^{Opt,Max}\sum \varsigma^{Opt,Max} \\
+\; & \lambda_{run}^{Off,Min}\sum \varsigma^{Off,Min} + \lambda_{run}^{Off,Max}\sum \varsigma^{Off,Max}
\end{aligned}
$$

$$FO^{NL90} = \lambda_{NL90} \cdot \sum_{d\in D}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{d,s,p}^{NL90}$$

El término $FO^{NL90}$ penaliza los minutos faltantes para que las secuencias de tiempo no lectivo docente alcancen la duración mínima deseada de 90 minutos. Este término corresponde a la restricción blanda RPE.05.

En esta formulación, el término principal

$$\sum_{d\in D}\sum_{s\in S} Span_{d,s}$$

minimiza directamente la permanencia física semanal de los docentes. El término de huecos internos actúa como compactador secundario.

### 5.5 Restricciones

#### 5.5.1 Restricciones lógicas esenciales (RLE). (11)

Su propósito es abordar la factibilidad combinatoria y de recursos básicos.

---

**RLE.01 — No solapamiento docente en un mismo período** · Tipo: Dura

*Descripción*: Garantiza que un mismo docente no sea programado para impartir más de una clase en el mismo día y período, condición lógica esencial para la factibilidad del horario y la seguridad operativa.

*Ámbito/Índices*: $\forall d \in D, s \in S, p \in P^{Clases} \subseteq P$. Conjuntos usados: $C=C^{Med}, R^{Med}, A, C^{Opt}, A^{Opt}, A^{Elect}, \Pi^{Elect}, A^{Dif}, \Pi^{Dif}$, y sus índices de sección $G_{c,a}^{Opt}, G_{a,\pi}^{Elect}, G_{a,\pi}^{Dif}$.

*Formulación algebraica*:

$$\sum_{c\in C}\sum_{r\in R(c)}\sum_{a\in A} x_{d,c,r,a,s,p} + \sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}}\sum_{g\in G_{c,a}^{Opt}} x_{d,\pi,a,g,s,p}^{Opt} + \sum_{a\in A^{Elect}}\sum_{\pi\in\Pi^{Elect}}\sum_{g\in G_{a,\pi}^{Elect}} x_{d,a,\pi,g,s,p}^{Elect} + \sum_{a\in A^{Dif}}\sum_{\pi\in\Pi^{Dif}}\sum_{g\in G_{a,\pi}^{Dif}} x_{d,a,\pi,g,s,p}^{Dif} \le 1 \qquad \forall d,s,p\in P^{Clases}$$

*Notas y observaciones*:
- Cubre todas las modalidades de clase: regulares, optativas, electivas y plan diferenciado.
- La presencia y los "interruptores" se vinculan en restricciones posteriores (ej. $v_{d,s,p}$ y $Y_{d,s,p}$ se activan cuando cualquiera de las variables de clase es 1).
- La exclusión respecto de recreos $B_{d,s,p}$, no lectivo $n_{d,s,p}$ y colación $Col_{d,s,p}^{Doc}$ se garantiza con otras restricciones de partición/uso de período por docente.

---

**RLE.02 — No solape por curso-paralelo en un mismo período considerando todas las modalidades** · Tipo: Dura

*Descripción*: Asegura que cada curso-paralelo $(c,r)$ reciba a lo sumo una actividad curricular en el mismo día y período, considerando clases regulares, franjas optativas, franjas electivas y franjas del Plan Diferenciado.

*Ámbito/Índices*: $\forall (c,r)\in R^{Med}, \forall s\in S, \forall p\in P^{Clases}$. Asignaturas regulares $a\in A^{Reg}$; docentes $d\in D$; niveles con optativas $c\in C^{Opt}$; grupos de simultaneidad electiva $k\in K^{Elect}$; grupos de simultaneidad diferenciada $k\in K^{Dif}$; parámetros de participación $\chi_{c,r,k}^{Elect}$ y $\chi_{c,r,k}^{Dif}$; variables de franja $U_{c,s,p}^{Opt}, U_{k,s,p}^{Elect}, U_{k,s,p}^{Dif}$.

*Formulación algebraica*: $\chi_{c,r,k}^{Elect}$ y $\chi_{c,r,k}^{Dif}$ son parámetros derivados (definidos en 5.2.1.4 y 5.2.1.5), no variables de decisión.

$$\sum_{d\in D}\sum_{a\in A^{Reg}} x_{d,c,r,a,s,p} + \sum_{\pi\in\Pi^{Opt}} \zeta_{c,r,\pi}^{Opt}\cdot U_{\pi,s,p}^{Opt} + \sum_{k\in K^{Elect}} \chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect} + \sum_{k\in K^{Dif}} \chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif} \le 1 \qquad \forall(c,r)\in R^{Med}, s\in S, p\in P^{Clases}$$

*Notas y observaciones*:
- Controla el no solapamiento del curso-paralelo considerando todas las modalidades curriculares.
- La participación en optativas/electivas/diferenciadas se representa mediante variables de franja $U$ y parámetros de participación $\chi$.
- $U_{c,s,p}^{Opt}$ activa la franja optativa del nivel $c$; $\chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect}$ activa la participación en un grupo electivo; $\chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif}$ activa la participación en un grupo diferenciado.
- Si se admite co-docencia simultánea, esta restricción debe adaptarse distinguiendo co-docencia de solapamiento curricular. En este modelamiento se mantiene la regla general de a lo sumo una actividad curricular por bloque $(s,p)$.

---

**RLE.03 — Vinculación asignación de clase con activación de permanencia docente** · Tipo: Dura

*Descripción*: Si un docente imparte algún tipo de clase (regular, optativa, electiva o diferenciada) en un período, entonces debe marcarse que está enseñando en ese período y, además, que está presente en el establecimiento. Condición lógica de consistencia operativa.

*Ámbito/Índices*: $\forall d\in D, s\in S, p\in P$. Conjuntos usados en las sumas: $C, R^{Med}, A, C^{Opt}, A^{Opt}, A^{Elect}, \Pi^{Elect}, A^{Dif}, \Pi^{Dif}$, y sus índices de sección.

*Formulación algebraica* (definición de "docente enseñando" a partir de cualquier clase):

$$v_{d,s,p} \le \sum_{c\in C}\sum_{r\in R(c)}\sum_{a\in A} x_{d,c,r,a,s,p} + \sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}}\sum_{g\in G_{c,a}^{Opt}} x_{d,\pi,a,g,s,p}^{Opt} + \sum_{a\in A^{Elect}}\sum_{\pi\in\Pi^{Elect}}\sum_{g\in G_{a,\pi}^{Elect}} x_{d,a,\pi,g,s,p}^{Elect} + \sum_{a\in A^{Dif}}\sum_{\pi\in\Pi^{Dif}}\sum_{g\in G_{a,\pi}^{Dif}} x_{d,a,\pi,g,s,p}^{Dif} \qquad \forall d,s,p\in P^{Clases}$$

Acote superior para evitar "falsos positivos" (coherente con RLE.01) — misma expresión con $\ge$ en lugar de $\le$, $\forall d,s,p\in P^{Clases}$.

Vinculación con presencia: $Y_{d,s,p} \ge v_{d,s,p} \qquad \forall d,s,p\in P^{Clases}$

*Notas y observaciones*:
- Con RLE.01 ya se cuenta con $\sum(Clases)\le 1$, por lo que las dos primeras desigualdades fuerzan $v_{d,s,p}=1$ solo cuando existe una clase en $(s,p)$, y $v_{d,s,p}=0$ en caso contrario.
- $Y_{d,s,p}\ge v_{d,s,p}$ garantiza que enseñar implica presencia. En restricciones posteriores se añadirán activaciones de presencia $Y_{d,s,p}$ a partir de otros usos de período (recreos $B_{d,s,p}$, no lectivo $n_{d,s,p}$ y colación $Col_{d,s,p}^{Doc}$).

---

**RLE.04 — Vinculación Clase/Actividad de nivel → Ocupación del curso-paralelo** · Tipo: Dura

*Descripción*: Declara y activa el "interruptor de ocupación del curso-paralelo" $u_{c,r,s,p}$. Si un curso-paralelo $(c,r)$ tiene cualquier actividad curricular en $(s,p)$ (clase regular, franja optativa, electiva o del Plan Diferenciado), entonces debe marcarse $u_{c,r,s,p}=1$. El no solapamiento entre modalidades se controla en RLE.02; RLE.04 solo define la ocupación única del curso-paralelo para uso en restricciones posteriores de carga, jornada y colación.

*Ámbito/Índices*: $\forall (c,r)\in R^{Med}, \forall s\in S, \forall p\in P^{Clases}$. Para clases regulares $a\in A^{Reg}$; para optativas $c\in C^{Opt}, r\in R(c)$ usando $U_{c,s,p}^{Opt}$; para electivas $k\in K^{Elect}$ usando $\chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect}$; para diferenciadas $k\in K^{Dif}$ usando $\chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif}$.

*Formulación algebraica*:

1. Encendido por clases regulares: $u_{c,r,s,p} \ge \sum_{d\in D}\sum_{a\in A^{Reg}} x_{d,c,r,a,s,p} \qquad \forall(c,r)\in R^{Med},\forall s\in S,\forall p\in P^{Clases}$ *(se usa $A^{Reg}$, no $A$, porque optativas/electivas/diferenciadas se activan mediante variables de franja o agrupamiento).*
2. Encendido por franja de Optativas: $u_{c,r,s,p} \ge \zeta_{c,r,\pi}^{Opt}\cdot U_{\pi,s,p}^{Opt} \qquad \forall(c,r)\in R^{Med},\forall\pi\in\Pi^{Opt},\forall s\in S,\forall p\in P^{Clases}$ *(solo debe formularse para $\pi\in\Pi^{Opt}$, no para todo $(c,r)$).*
3. Encendido por electivas (asignaturas agrupadas simultáneas): $u_{c,r,s,p} \ge \chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect} \qquad \forall(c,r)\in R^{Med},\forall k\in K^{Elect},\forall s\in S,\forall p\in P^{Clases}$ *(no debe calcularse sumando todas las secciones $x^{Elect}$, porque varias ofertas pueden estar activas simultáneamente como alternativas de elección).*
4. Encendido por diferenciadas: $u_{c,r,s,p} \ge \chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif} \qquad \forall(c,r)\in R^{Med},\forall k\in K^{Dif},\forall s\in S,\forall p\in P^{Clases}$
5. Acotamiento superior (evita "falsos positivos"): $u_{c,r,s,p} \le \sum_{d\in D}\sum_{a\in A^{Reg}} x_{d,c,r,a,s,p} + \sum_{\pi\in\Pi^{Opt}} \zeta_{c,r,\pi}^{Opt}\cdot U_{\pi,s,p}^{Opt} + \sum_{k\in K^{Elect}} \chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect} + \sum_{k\in K^{Dif}} \chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif} \qquad \forall(c,r)\in R^{Med},\forall s\in S,\forall p\in P^{Clases}$

*Notas y observaciones*:
- RLE.02 ya asegura que las clases regulares no generen doble ocupación; RLE.04 no agrega una nueva regla de no solapamiento, sino que define $u_{c,r,s,p}$ como ocupación única del curso-paralelo en el bloque.
- Los términos $\chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect}$ y $\chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif}$ encienden $u_{c,r,s,p}$ solo si el curso-paralelo participa en el grupo de simultaneidad $k$ activo en el período.
- No debe usarse el término aislado $\mathbf{1}[c\in C^{Opt}]$ en el acotamiento superior de $u_{c,r,s,p}$; la condición correcta es $\mathbf{1}[c\in C^{Opt}]\cdot U_{c,s,p}^{Opt}$.
- Debe distinguirse entre no solapamiento (RLE.02) y ocupación (RLE.04, que define $u_{c,r,s,p}$).
- *Nota técnica de implementación*: puede construirse una expresión auxiliar (no necesariamente una nueva variable) $Occ_{c,r,s,p} = \sum_{d\in D}\sum_{a\in A^{Reg}} x_{d,c,r,a,s,p} + \mathbf{1}[c\in C^{Opt}]\cdot U_{c,s,p}^{Opt} + \sum_{k\in K^{Elect}} \chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect} + \sum_{k\in K^{Dif}} \chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif}$, de modo que RLE.02 queda simplemente $Occ_{c,r,s,p}\le 1$ y RLE.04 puede usar $u_{c,r,s,p}=Occ_{c,r,s,p}$ (formulación más compacta). Los parámetros $\chi^{Elect}$ y $\chi^{Dif}$ deben precomputarse desde $\Omega_k^{Elect}, \Omega_k^{Dif}, \zeta^{Elect}$ y $\zeta^{Dif}$ — son datos derivados de entrada para el solver, no variables de decisión.

---

**RLE.05 — Uso permitido de cada bloque según su tipo (clase / recreo / colación). Restricciones de dominio y redundancias de implementación** · Tipo: Dura

*Descripción*: Define de forma explícita qué actividades pueden programarse en cada tipo de período: las clases solo en períodos de "no-recreo"; los recreos solo en períodos de recreo; la colación estudiantil solo en $P^{Col-Est}$; la colación docente solo en $P^{Col-Doc}$. Con esto se asegura coherencia operativa del horario y se respeta la definición exógena de franjas de colación fijada por la administración.

> *Condición de redundancia de implementación*: si las variables se crean sobre todo el conjunto $P$, estas restricciones son necesarias para impedir asignaciones fuera de dominio. Si las variables se crean directamente sobre dominios válidos (ej. $x$ solo para $p\in P^{Clases}$, $B$ solo para $p\in P^{Recr}$, $Col^{Est}$ solo para $p\in P^{Col-Est}$, $Col^{Doc}$ solo para $p\in P^{Col-Doc}$, y $n$ solo para $p\in P^{Clases}$), entonces RLE.05 opera como redundancia de implementación: puede mantenerse para documentar el modelo, validar consistencia de datos y reforzar la propagación del solver, pero no debe interpretarse como restricción estructural independiente.

*Ámbito/Índices*: $\forall s\in S, p\in P$. Donde aplique: $d\in D, c\in C, r\in R(c), a\in A, A^{Opt}, A^{Elect}, A^{Dif}, \pi\in\Pi^{Elect},\Pi^{Dif}, g\in G_{c,a}^{Opt}, G_{a,\pi}^{Elect}, G_{a,\pi}^{Dif}$. Convenciones: $P^{Recr}\subset P$; $P^{Clases}:=P\setminus P^{Recr}$; $P^{Col-Est}\subseteq P^{Clases}$; $P^{Col-Doc}\subseteq P^{Clases}$.

*Formulación algebraica* (restricciones de dominio; obligatorias si las variables se definen sobre $P$ completo, redundantes si se crean solo sobre sus dominios válidos):

1. Clases solo en período de clase: $x_{d,c,r,a,s,p}\le\mathbf{1}[p\in P^{Clases}]$; $x_{d,c,a,g,s,p}^{Opt}\le\mathbf{1}[p\in P^{Clases}]$; $x_{d,a,\pi,g,s,p}^{Elect}\le\mathbf{1}[p\in P^{Clases}]$; $x_{d,a,\pi,g,s,p}^{Dif}\le\mathbf{1}[p\in P^{Clases}]$.
2. Recreo docente solo en períodos de recreo: $B_{d,s,p}\le\mathbf{1}[p\in P^{Recr}] \; \forall d,s,p$.
3. Colación estudiantil solo en períodos institucionalizados: $Col_{c,r,s,p}^{Est}\le\mathbf{1}[p\in P^{Col-Est}] \; \forall c,r,s,p$.
4. Colación docente en períodos institucionalizados: $Col_{d,s,p}^{Doc}\le\mathbf{1}[p\in P^{Col-Doc}] \; \forall d,s,p$.
5. No lectivo programado solo en períodos de clase: $n_{d,s,p}\le\mathbf{1}[p\in P^{Clases}] \; \forall d,s,p$.

*Notas y observaciones*:
- En un mismo $(s,p)\in P^{Clases}$ pueden coexistir clases para ciertos cursos-paralelos y colación estudiantil para otros, siempre que $p\in P^{Col-Est}$ (igual para docentes con $p\in P^{Col-Doc}$).
- Solamente $P^{Recr}$ define exclusión total del uso para clases; colación es una actividad permitida en subconjuntos institucionalizados de $P^{Clases}$.
- Debe interpretarse como familia de restricciones de dominio; en implementación eficiente pueden omitirse si las variables no se crean fuera de sus dominios válidos, reportándose entonces como redundancias de implementación.

---

**RLE.06 — Disponibilidad del docente (días y bloques)** · Tipo: Dura

*Descripción*: Restringe programar a un docente fuera de su disponibilidad horaria declarada. Procura que las clases y demás actividades del docente ocurran en bloques en los que está disponible.

*Ámbito/Índices*: $\forall d\in D, s\in S, p\in P$.

*Formulación algebraica*: $Y_{d,s,p} \le Disp_{d,s,p} \qquad \forall d,s,p$

Restricciones redundantes de implementación para agilizar el solver:

$$x_{d,c,r,a,s,p} \le Disp_{d,s,p} \quad \forall d\in D,\forall(c,r)\in R^{Med},\forall a\in A^{Reg},\forall s\in S,\forall p\in P^{Clases}$$
$$x_{d,c,a,g,s,p}^{Opt} \le Disp_{d,s,p} \quad \forall d\in D,\forall c\in C^{Opt},\forall a\in A^{Opt},\forall g\in G_{c,a}^{Opt},\forall s\in S,\forall p\in P^{Clases}$$
$$x_{d,a,\pi,g,s,p}^{Elect} \le Disp_{d,s,p} \quad \forall d\in D,\forall(a,\pi,g)\text{ electiva abierta},\forall s\in S,\forall p\in P^{Clases}$$
$$x_{d,a,\pi,g,s,p}^{Dif} \le Disp_{d,s,p} \quad \forall d\in D,\forall(a,\pi,g)\text{ diferenciada abierta},\forall s\in S,\forall p\in P^{Clases}$$
$$n_{d,s,p} \le Disp_{d,s,p}, \quad B_{d,s,p}\le Disp_{d,s,p} \quad \forall d\in D,\forall s\in S,\forall p\in P^{Clases}$$
$$Col_{d,s,p}^{Doc} \le Disp_{d,s,p} \quad \forall d\in D,\forall s\in S,\forall p\in P^{Col-Doc}$$

*Notas y observaciones*:
- Estas desigualdades son redundantes si $Y_{d,s,p}$ está correctamente vinculada con todas las actividades docentes y se mantiene la cota principal $Y_{d,s,p}\le Disp_{d,s,p}$. Se conservan como cortes válidos de implementación para fortalecer la propagación del solver.
- Con RLE.03, RLE.09 y RLE.10, la cota principal bloquea cualquier actividad docente fuera de la disponibilidad, siempre que toda actividad docente active correctamente $Y_{d,s,p}$.

---

**RLE.07 — Habilitación y elegibilidad del docente por asignatura y nivel** · Tipo: Dura

*Descripción*: Asegura que la asignación de una clase solo se haga a un docente habilitado para esa asignatura y ese nivel (artículo 46 letra g Ley General de Educación; D.S. N.º 352/2003). Evita asignaciones pedagógicamente improcedentes. El modelo hace cumplir esta restricción mediante el parámetro $Q_{d,a,c}$.

*Ámbito/Índices*: Clases regulares $\forall d\in D,(c,r)\in R^{Med},a\in A,s\in S,p\in P$; optativas $\forall d\in D,c\in C^{Opt},a\in A^{Opt},g\in G_{c,a}^{Opt},s\in S,p\in P$; electivas $\forall d\in D,a\in A^{Elect},\pi\in\Pi^{Elect},g\in G_{a,\pi}^{Elect},s\in S,p\in P$; diferenciadas $\forall d\in D,a\in A^{Dif},\pi\in\Pi^{Dif},g\in G_{a,\pi}^{Dif},s\in S,p\in P$.

*Formulación algebraica*:

1. Clases regulares: $x_{d,c,r,a,s,p} \le Q_{d,a,c} \quad \forall d,c,r,a,s,p$
2. Optativas: $x_{d,\pi,a,g,s,p}^{Opt} \le Q_{d,a,c} \quad \forall d,\pi\in\Pi^{Opt},a\in A^{Opt},g,s,p$
3. Electivas (verificación solo respecto de los niveles $c$ que efectivamente participan en $\pi$, identificados mediante $\sum_{r\in R(c)}\zeta_{c,r,\pi}^{Elect}\ge 1$): $x_{d,a,\pi,g,s,p}^{Elect} \le Q_{d,a,c} \quad \forall d\in D,\forall a\in A^{Elect},\forall\pi\in\Pi^{Elect},\forall g\in G_{a,\pi}^{Elect},\forall s\in S,\forall p\in P^{Clases},\forall c\in C^{Med}$ tal que $\sum_{r\in R(c)}\zeta_{c,r,\pi}^{Elect}\ge 1$.
4. Diferenciadas (análogo, con $\zeta^{Dif}$): $x_{d,a,\pi,g,s,p}^{Dif} \le Q_{d,a,c} \quad \forall d\in D,\forall a\in A^{Dif},\forall\pi\in\Pi^{Dif},\forall g\in G_{a,\pi}^{Dif},\forall s\in S,\forall p\in P^{Clases},\forall c\in C^{Med}$ tal que $\sum_{r\in R(c)}\zeta_{c,r,\pi}^{Dif}\ge 1$.

*Notas y observaciones*:
- Si una sección electiva/diferenciada incluye estudiantes de uno o más niveles $c$, el docente que la imparte debe estar habilitado para cada nivel efectivamente presente en $\pi$ (por eso se usa $\ge 1$, no $=1$, ya que un agrupamiento puede contener más de un paralelo del mismo nivel).
- Consistente con RLE.11 (elegibilidad del docente seleccionado vía $z$): RLE.07 actúa sobre $x$, RLE.11 sobre $z$.
- Se combina con RLE.05 (uso permitido de períodos) y RLE.06 (disponibilidad) para excluir asignaciones inviables por tiempo o dominio.

---

**RLE.08 — Profesor Jefe dicta asignatura "Orientación" de su curso** · Tipo: Dura

*Descripción*: Vincula la asignatura de Orientación del curso-paralelo $(c,r)$ con su Profesor Jefe, de modo que las clases de Orientación de ese curso sean impartidas por el/la docente designado(a) como Profesor Jefe (MINEDUC 2018, 2021; Decreto Exento N.º 1264/2016; Decreto Exento N.º 876/2019).

*Ámbito/Índices*: $\forall(c,r)\in R^{Med},s\in S,p\in P$. Aplica a la asignatura $a=$ Orientación. Usa el parámetro $Pjef_{d,c,r}\in\{1,0\}$.

*Formulación algebraica*: $x_{d,c,r,a=Orientación,s,p} \le Pjef_{d,c,r} \quad \forall d,c,r,s,p$

*Notas y observaciones*:
- Si Orientación se implementa como taller/actividad no indexada por $(c,r)$, debe capturarse el enlace con el curso forzando que cualquier clase de Orientación que active $u_{c,r,s,p}$ lo haga a través de un docente con $Pjef_{d,c,r}=1$.
- Convive con RLE.07 (elegibilidad $Q_{d,a,c}$), RLE.06 (disponibilidad) y RLE.05 (uso de períodos).

---

**RLE.09 — Definición y acotación de la presencia del docente (variable de presencia Y)** · Tipo: Dura

*Descripción*: Establece la semántica exacta de $Y_{d,s,p}$: representa la presencia de un docente $d$ en $(s,p)$ si y solo si realiza alguna actividad en ese período — enseñar ($v$), estar en recreo ($B$), realizar actividad no lectiva programada ($n$) o tomar colación docente ($Col^{Doc}$). Evita "presencias fantasmas" sin actividad.

*Ámbito/Índices*: $\forall d\in D, s\in S, p\in P$.

*Formulación algebraica*:

1. Presencia cubre todas las actividades: $Y_{d,s,p}\ge v_{d,s,p}$; $Y_{d,s,p}\ge B_{d,s,p}$; $Y_{d,s,p}\ge n_{d,s,p}$; $Y_{d,s,p}\ge Col_{d,s,p}^{Doc}$ $\forall d,s,p$.
2. Acotamiento superior (si no hay actividad ⟹ no hay presencia): $Y_{d,s,p} \le v_{d,s,p}+B_{d,s,p}+n_{d,s,p}+Col_{d,s,p}^{Doc} \quad \forall d,s,p$

*Notas y observaciones*:
- En conjunto, (1) y (2) implementan linealmente $Y_{d,s,p}=\max\{v_{d,s,p},B_{d,s,p},n_{d,s,p},Col_{d,s,p}^{Doc}\}$.
- Se combina con RLE.03/04 (Clase → $v$ → $Y$), RLE.05 (dominio de períodos) y RLE.06 ($Y_{d,s,p}\le Disp_{d,s,p}$) para impedir presencia fuera de disponibilidad o en bloques no permitidos.
- Si la política del establecimiento permite "presencia sin actividad", debe eliminarse la cota superior (2) o crearse una actividad explícita que la represente, manteniendo la trazabilidad del cómputo de permanencia.

---

**RLE.10 — Una sola actividad por período y docente** · Tipo: Dura

*Descripción*: Asegura que cada docente $d$, en cada día y bloque $(s,p)$, realice a lo sumo una actividad: enseña ($v$), está en recreo ($B$), está en actividades no lectivas ($n$), o toma colación docente ($Col^{Doc}$). Evita combinaciones simultáneas y deja la presencia $Y$ libre de ambigüedades.

*Ámbito/Índices*: $\forall d\in D, s\in S, p\in P$.

*Formulación algebraica*: $v_{d,s,p}+B_{d,s,p}+n_{d,s,p}+Col_{d,s,p}^{Doc} \le 1 \quad \forall d,s,p$

*Notas y observaciones*:
- Junto con RLE.09 ($Y_{d,s,p}\ge$ cada actividad y $Y_{d,s,p}\le$ suma de actividades), esta cota implica $Y_{d,s,p}\in\{0,1\}$ y que $Y$ se enciende solo por una actividad por bloque.
- Compatible con RLE.03 (Clase → $v$ → $Y$), RLE.05 (dominio de períodos), RLD.03 (colación) y RLD.04 (recreos).

---

**RLE.11 — Unicidad del docente por asignatura, modalidad y "grupo receptor"** (regular: curso-paralelo; optativa: nivel-sección; electiva/diferenciada: agrupamiento-sección) · Tipo: Dura

*Descripción*: Fuerza unicidad del docente seleccionado para impartir una asignatura durante toda la semana, según la modalidad curricular y el grupo receptor/sección correspondiente. En asignaturas regulares, la unicidad se define por curso-paralelo y asignatura. En optativas, electivas y diferenciadas, la unicidad se define por sección, porque pueden existir múltiples secciones abiertas de una misma asignatura u oferta. Vincula las variables de selección docente $z$ con las variables de asignación $x$:

- Regulares: un solo docente por $(c,r,a)$.
- Optativas: un solo docente por sección optativa $(c,a,g)$ — si hay varias secciones simultáneas, el modelo impide que un mismo docente sea seleccionado para más de una.
- Electivas/Diferenciadas: un solo docente por sección de oferta $(a,\pi,g)$ — análogamente, no puede repetirse entre secciones simultáneas.

Esta restricción evita "fragmentar" una misma asignatura, sección u oferta entre docentes distintos en días/bloques diferentes, y permite que distintas secciones de una misma asignatura sean impartidas por docentes distintos cuando el establecimiento haya definido exógenamente la apertura de más de una sección.

*Ámbito/Índices*: cursos y paralelos $(c,r)\in R^{Med}$; asignaturas regulares $a\in A^{Reg}$; optativas $a\in A^{Opt}$ con $c\in C^{Opt}$, $g\in G_{c,a}^{Opt}$; electivas $a\in A^{Elect}$ con $\pi\in\Pi^{Elect}$, $g\in G_{a,\pi}^{Elect}$; Plan Diferenciado $a\in A^{Dif}$ con $\pi\in\Pi^{Dif}$, $g\in G_{a,\pi}^{Dif}$; docentes $d\in D$; días/períodos $s\in S,p\in P^{Clases}$; elegibilidad $Q_{d,a,c}$; membresía de agrupamientos $\zeta_{c,r,\pi}^{Elect},\zeta_{c,r,\pi}^{Dif}\in\{0,1\}$.

*Formulación algebraica*:

**1. Asignaturas regulares**: $z_{d,c,r,a}^{Reg}\in\{0,1\}$ = docente elegido para $(c,r,a)$.

- Unicidad (si $L_{c,r,a}^{Reg}>0$): $\sum_{d\in D} z_{d,c,r,a}^{Reg} = 1 \quad \forall c,r\in R^{Med};\forall a\in A^{Reg}$ con $L_{c,r,a}^{Reg}>0$
- Enlace clase → docente seleccionado: $x_{d,c,r,a,s,p} \le z_{d,c,r,a}^{Reg} \quad \forall d\in D,\forall(c,r)\in R^{Med},\forall a\in A^{Reg};\forall s\in S,\forall p\in P^{Clases}$
- Elegibilidad del docente seleccionado: $z_{d,c,r,a}^{Reg} \le Q_{d,a,c} \quad \forall d\in D,\forall(c,r)\in R^{Med},\forall a\in A^{Reg}$

**2. Asignaturas Optativas**: $z_{d,\pi,a,g}^{Opt}\in\{0,1\}$.

- Unicidad por $(\pi,a)$ (si $|G_{\pi,a}^{Opt}|>0$): $\sum_{d\in D} z_{d,\pi,a,g}^{Opt} = 1 \quad \forall\pi\in\Pi^{Opt},\forall a\in A^{Opt},\forall g\in G_{\pi,a}^{Opt}$
- Enlace clase → docente: $x_{d,\pi,a,g,s,p}^{Opt} \le z_{d,\pi,a,g}^{Opt} \quad \forall d\in D,\forall\pi\in\Pi^{Opt},\forall a\in A^{Opt},\forall g\in G_{\pi,a}^{Opt},\forall s\in S,\forall p\in P^{Clases}$
- Elegibilidad: $z_{d,\pi,a,g}^{Opt} \le Q_{d,a,c(\pi)} \quad \forall d\in D,\forall\pi\in\Pi^{Opt},\forall a\in A^{Opt},\forall g\in G_{\pi,a}^{Opt}$
- Impide un mismo docente en dos secciones simultáneas de una misma optativa dentro del mismo agrupamiento (sin impedir dictar en otro paralelo/agrupamiento en otro horario): $\sum_{g\in G_{c,a}^{Opt}} z_{d,\pi,a,g}^{Opt} \le 1 \quad \forall d\in D,\forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}$ *(se aplica cuando las secciones se consideran simultáneas por diseño institucional; si se permiten franjas distintas, debe reemplazarse por una versión condicionada a los grupos de simultaneidad exógenos).*

**3. Asignaturas Electivas y del Plan Diferenciado**: $z_{d,a,\pi,g}^{Elect}, z_{d,a,\pi,g}^{Dif}\in\{0,1\}$.

- Unicidad por oferta $(a,\pi)$ (si hay secciones abiertas): $$\sum_{d\in D} z_{d,a,\pi,g}^{Elect} = 1 \quad \forall a\in A^{Elect},\forall\pi\in\Pi^{Elect},\forall g\in G_{a,\pi}^{Elect}$$ $$\sum_{d\in D} z_{d,a,\pi,g}^{Dif} = 1 \quad \forall a\in A^{Dif},\forall\pi\in\Pi^{Dif},\forall g\in G_{a,\pi}^{Dif}$$
- Enlace clase → docente seleccionado: $$x_{d,a,\pi,g,s,p}^{Elect}\le z_{d,a,\pi,g}^{Elect} \quad \forall d\in D,\forall a\in A^{Elect},\forall\pi\in\Pi^{Elect},\forall g\in G_{a,\pi}^{Elect},\forall s\in S,\forall p\in P^{Clases}$$ $$x_{d,a,\pi,g,s,p}^{Dif}\le z_{d,a,\pi,g}^{Dif} \quad \forall d\in D,\forall a\in A^{Dif},\forall\pi\in\Pi^{Dif},\forall g\in G_{a,\pi}^{Dif},\forall s\in S,\forall p\in P^{Clases}$$
- Elegibilidad del docente seleccionado (para todos los niveles presentes en $\pi$): para cada oferta $(a,\pi)$ el docente elegido debe estar habilitado en cada nivel $c$ que integre el agrupamiento $\pi$. Operativizando con la membresía considerando nivel — $\min\left\{1,\sum_{r\in R(c)}\zeta_{c,r,\pi}^{Elect}\right\}\in\{0,1\}$ y $\min\left\{1,\sum_{r\in R(c)}\zeta_{c,r,\pi}^{Dif}\right\}\in\{0,1\}$ — entonces: $$z_{d,a,\pi,g}^{Elect}\le Q_{d,a,c} \quad \forall d\in D,\forall a\in A^{Elect},\forall\pi\in\Pi^{Elect},\forall g\in G_{a,\pi}^{Elect},\forall c\in C^{Med} \text{ tal que } \sum_{r\in R(c)}\zeta_{c,r,\pi}^{Elect}\ge 1$$ $$z_{d,a,\pi,g}^{Dif}\le Q_{d,a,c} \quad \forall d\in D,\forall a\in A^{Dif},\forall\pi\in\Pi^{Dif},\forall g\in G_{a,\pi}^{Dif},\forall c\in C^{Med} \text{ tal que } \sum_{r\in R(c)}\zeta_{c,r,\pi}^{Dif}\ge 1$$ *(Se usa $\ge 1$ porque un agrupamiento puede contener más de un paralelo del mismo nivel. Si se considerara $=1$, la condición podría fallar cuando $\pi$ contiene dos paralelos de un mismo nivel.)*
- Restricción de unicidad docente para distintas secciones de una misma oferta Electiva o Diferenciada $(a,\pi)$: $$\sum_{g\in G_{(a,\pi)}^{Elect}} z_{d,a,\pi,g}^{Elect} \le 1 \quad \forall d\in D,\forall a\in A^{Elect},\forall\pi\in\Pi^{Elect}$$ $$\sum_{g\in G_{(a,\pi)}^{Dif}} z_{d,a,\pi,g}^{Dif} \le 1 \quad \forall d\in D,\forall a\in A^{Dif},\forall\pi\in\Pi^{Dif}$$ Estas restricciones impiden que un mismo docente sea seleccionado para más de una sección de una misma oferta electiva o diferenciada $(a,\pi)$, cuando dichas secciones deben programarse simultáneamente por diseño institucional. *Observación*: si el establecimiento permite que secciones de una misma oferta se dicten en horarios distintos, estas restricciones serían demasiado fuertes; deben reemplazarse por una versión condicionada al grupo de simultaneidad de secciones: $\sum_{g\in G_{(o,h)}^{Sim}} z_{d,o,g} \le 1 \; \forall d,o,h$, donde $o$ representa una oferta $(c,a),(a,\pi)$, y $h$ representa un grupo de secciones que deben ejecutarse simultáneamente.

*Notas y observaciones*:
- En optativas, el "receptor" base es el nivel $c$, pero la unicidad docente se establece por sección $(c,a,g)$.
- En electivas/diferenciadas, el "receptor" base es el agrupamiento $\pi$, pero la unicidad se establece por sección $(a,\pi,g)$.
- Cuando las secciones se programan simultáneamente, las restricciones de selección por sección deben complementarse con no repetición docente entre secciones.
- Si una asignatura/oferta/sección no se abre, su conjunto de secciones queda vacío o se excluye del dominio (no se generan variables $z$ ni restricciones para secciones no abiertas).
- Compatibilidad total con RLE.01, RLE.07, RCP.03–RCP.05, y RLE.10.

#### 5.5.2 Restricciones relacionadas con el Currículum y Plan de Estudios – RCP (5)

---

**RCP.01 — Programación exacta de la carga semanal definida por asignatura, modalidad, agrupamiento y sección** · Tipo: Dura

*Descripción*: Garantiza que, para cada asignatura, modalidad, agrupamiento y sección, se programe exactamente la carga semanal definida exógenamente por la administración del establecimiento. Dicha carga se asume previamente validada respecto de los Planes de Estudio oficiales (DEx N.º 1264/2016 para 1°-2° medio; DEx N.º 876/2019 y DEx N.º 193/2019 para 3°-4° medio). Por tanto, **no verifica mínimos curriculares**, sino que asegura que la demanda curricular exacta entregada como dato de entrada sea ubicada completamente en la grilla horaria. Las cargas se expresan en horas pedagógicas y se traducen a minutos multiplicando por $\mathcal{t}$.

*Formulación algebraica*:

1. **Asignaturas regulares** indexadas por curso-paralelo $(c,r)$: $\sum_{d\in D}\sum_{s\in S}\sum_{p\in P^{Clases}} (x_{d,c,r,a,s,p}\cdot\delta_p) = L_{c,r,a}^{Reg}\cdot\mathcal{t} \quad \forall(c,r)\in R^{Med},\forall a\in A^{Reg}$ con $L_{c,r,a}^{Reg}>0$
2. **Optativas** (Música y Artes Visuales en 1°-2° medio): la carga semanal exacta se controla mediante la franja común $U_{\pi,s,p}^{Opt}$ (definida en RCP.03): $\sum_{s\in S}\sum_{p\in P^{Clases}} U_{\pi,s,p}^{Opt}\cdot\delta_p = L_\pi^{Opt}\cdot\mathcal{t} \quad \forall\pi\in\Pi^{Opt}$. Si se mantiene el parámetro $L_{c,a,g}^{Opt}$, debe verificarse que $L_{c,a,g}^{Opt}=L_c^{Opt} \; \forall(c,a,g)\in\Omega^{Opt}$. Alternativamente: $\sum_{d\in D}\sum_{s\in S}\sum_{p\in P^{Clases}} (x_{d,\pi,a,g,s,p}^{Opt}\cdot\delta_p) = L_{\pi,a,g}^{Opt}\cdot\mathcal{t} \quad \forall\pi\in\Pi^{Opt},\forall a\in A^{Opt},\forall g\in G_{\pi,a}^{Opt}$.
3. **Formación General Electiva** (3°-4° medio): si se ofrece mediante secciones $g$ en agrupamientos $\pi\in\Pi^{Elect}$, la carga se controla por sección de oferta $(a,\pi,g)$ mediante $L_{a,\pi,g}^{Elect}$ (programada una sola vez por sección, aunque reciba estudiantes de varios cursos-paralelos): $\sum_{d\in D}\sum_{s\in S}\sum_{p\in P^{Clases}} (x_{d,a,\pi,g,s,p}^{Elect}\cdot\delta_p) = L_{a,\pi,g}^{Elect}\cdot\mathcal{t} \quad \forall a\in A^{Elect},\forall\pi\in\Pi^{Elect},\forall g\in G_{a,\pi}^{Elect}$. La membresía $\zeta_{c,r,\pi}^{Elect}$ no se usa para multiplicar la carga, solo para identificar qué cursos-paralelos quedan ocupados/bloqueados por el agrupamiento.
4. **Formación Diferenciada** (3°-4° medio): análogo, con $L_{a,\pi,g}^{Dif}$: $\sum_{d\in D}\sum_{s\in S}\sum_{p\in P^{Clases}} (x_{d,a,\pi,g,s,p}^{Dif}\cdot\delta_p) = L_{a,\pi,g}^{Dif}\cdot\mathcal{t} \quad \forall a\in A^{Dif},\forall\pi\in\Pi^{Dif},\forall g\in G_{a,\pi}^{Dif}$

*Notas y observaciones*:
- Los parámetros $L_{c,r,a}^{Reg}, L_c^{Opt}, L_{a,\pi,g}^{Elect}, L_{a,\pi,g}^{Dif}$ y $L_{c,r}^{Tot}$ se definen exógenamente. Si una asignatura/oferta/sección no se abre, se excluye del dominio o se define con carga cero.
- En optativas, una franja activa cuenta como un único bloque ocupado para cada curso-paralelo del agrupamiento, aunque en esa franja se dicten simultáneamente varias asignaturas/secciones.
- En electivas/diferenciadas, las variables $x^{Elect}$/$x^{Dif}$ permiten asignar docentes y secciones, pero para la carga del curso-paralelo debe contarse la franja de simultaneidad ($U_{k,s,p}^{Elect}$/$U_{k,s,p}^{Dif}$ ponderada por $\chi^{Elect}$/$\chi^{Dif}$), no la suma directa de secciones.
- No debe sumarse en el lado derecho de RCP.01 la demanda horaria de todos los cursos-paralelos participantes en un agrupamiento; la demanda se modela por sección de oferta.
- Se combina con RLE.05 (clases solo en $P^{Clases}$) y RLE.07 (elegibilidad $Q_{d,a,c}$).

---

**RCP.02 — Programación exacta de la carga semanal total del curso-paralelo, incluyendo horas de libre disposición ya definidas** · Tipo: Dura

*Descripción*: Asegura que cada curso-paralelo $(c,r)$ reciba exactamente la carga semanal total ($L_{c,r}^{Tot}$) definida exógenamente, incorporando asignaturas obligatorias, optativas, electivas, diferenciadas y el uso ya decidido de horas de libre disposición. Para evitar sobreconteo, se calcula a partir de la variable de ocupación curricular $u_{c,r,s,p}$ (cuenta cada bloque ocupado una sola vez para el curso-paralelo, aunque existan varias secciones u ofertas simultáneas). No utiliza mínimos curriculares como lado derecho.

*Formulación algebraica*:

$$\sum_{s\in S}\sum_{p\in P^{Clases}} u_{c,r,s,p}\cdot\delta_p = L_{c,r}^{Tot}\cdot\mathcal{t} \qquad \forall(c,r)\in R^{Med}$$

*Notas y observaciones*:
- Se asume que las horas de libre disposición ya fueron distribuidas exógenamente e incorporadas en los parámetros de carga exacta.
- No cuenta recreos, colación ni actividades no lectivas; solo bloques curriculares ocupados por el curso-paralelo mediante $u_{c,r,s,p}$, contando cada bloque una sola vez.
- Combinada con RCP.01, asegura que la suma de bloques curriculares efectivamente ocupados coincida con $L_{c,r}^{Tot}$. El solver no decide excedentes sobre mínimos para cubrir horas de libre disposición (decisión exógena).
- $L_{c,r}^{Tot}$ debe ser cargado exógenamente, previamente validado respecto de mínimos curriculares, régimen JEC/no JEC, oferta efectiva y uso de horas de libre disposición.

---

**RCP.03 — Asignaturas Optativas (1° y 2° Medio). Simultaneidad completa de secciones abiertas por nivel y bloqueo del curso mediante $U_{\pi,s,p}^{Opt}$** · Tipo: Dura

*Descripción*: Hace operativo el funcionamiento de las optativas en 1°-2° medio: cuando un agrupamiento optativo $\pi$ activa su franja optativa en un período $(s,p)$, todos sus paralelos $(c,r)$ quedan ocupados en ese mismo bloque y todas las secciones optativas abiertas para ese nivel deben programarse simultáneamente. Si la franja de $\pi$ no está activa, no se puede programar ninguna sección optativa asociada.

*Formulación algebraica*:

1. Bloqueo de cursos-paralelos participantes cuando la franja está activa: $u_{c,r,s,p} \ge \zeta_{c,r,\pi}^{Opt}\cdot U_{\pi,s,p}^{Opt} \quad \forall(c,r)\in R^{Med},\forall\pi\in\Pi^{Opt},\forall s\in S,\forall p\in P^{Clases}$
2. Coherencia entre franja optativa y secciones abiertas: $\sum_{d\in D} x_{d,\pi,a,g,s,p}^{Opt} = U_{\pi,s,p}^{Opt} \quad \forall(\pi,a,g)\in\Omega^{Opt},\forall s\in S,\forall p\in P^{Clases}$
3. Carga semanal exacta de franjas optativas del nivel: $\sum_{s\in S}\sum_{p\in P^{Clases}} U_{\pi,s,p}^{Opt}\cdot\delta_p = L_\pi^{Opt}\cdot\mathcal{t} \quad \forall\pi\in\Pi^{Opt}$ *(si se mantiene carga por sección $L_{\pi,a,g}^{Opt}$, debe verificarse $L_{\pi,a,g}^{Opt}=L_\pi^{Opt}$ para toda sección abierta; puede omitirse si se mantiene exclusivamente RCP.01 como restricción de carga, pero es recomendable incluirla).*

*Notas y observaciones*:
- (1) fuerza el bloqueo simultáneo de todos los paralelos del nivel cuando se activa una franja optativa (enlaza con RLE.04).
- (2) asegura que si $U_{\pi,s,p}^{Opt}=1$, todas las secciones optativas abiertas del nivel se programan simultáneamente; si $=0$, ninguna puede programarse en ese bloque.
- (3) controla la carga semanal exacta de las franjas optativas del nivel.
- El modelo no asigna estudiantes individualmente a secciones ni modela capacidad/"seating"; la composición de cada sección se asume definida exógenamente.
- Si el establecimiento permite que distintas secciones optativas de un mismo nivel se programen en horarios diferentes, no debe usarse una única variable $U_{c,s,p}^{Opt}$ para todo el nivel; debe reemplazarse por variables de franja específicas (ej. $U_{c,a,g,s,p}^{Opt}$). En este modelamiento se asume simultaneidad estricta por nivel.

---

**RCP.04 — Asignaturas Electivas (3° y 4° Medio). Simultaneidad por grupos y bloqueo de cursos vía agrupamientos** · Tipo: Dura

*Descripción*: Implementa la operación de las electivas de 3°-4° medio cuando la administración define grupos de simultaneidad: si un grupo $k$ está activo en un bloque $(s,p)$, entonces cada oferta $(a,\pi)$ adscrita a ese grupo debe impartir todas sus secciones abiertas en ese bloque, y todos los curso-paralelos que forman parte de los agrupamientos involucrados quedan bloqueados (deben asistir a alguna electiva del grupo).

*Formulación algebraica*:

1. Coherencia "grupo activo → todas las secciones abiertas de la oferta se imparten": $\sum_{d\in D} x_{d,a,\pi,g,s,p}^{Elect} \ge U_{k,s,p}^{Elect} \quad \forall(k,a,\pi)\in\Omega^{Elect},\forall g\in G_{a,\pi}^{Elect},\forall s\in S,\forall p\in P^{Clases}$
2. Apagado de cada sección cuando el grupo no está activo: $\sum_{d\in D} x_{d,a,\pi,g,s,p}^{Elect} \le U_{k,s,p}^{Elect} \quad$ (mismos índices que (1)). *(De manera equivalente, (1) y (2) pueden leerse como una igualdad.)*
3. Bloqueo de todos los curso-paralelos cubiertos por el grupo (usando el parámetro derivado $\chi_{c,r,k}^{Elect}$): $u_{c,r,s,p} \ge \chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect} \quad \forall(c,r)\in R^{Med},\forall k\in K^{Elect},\forall s\in S,\forall p\in P^{Clases}$

*Notas y observaciones*:
- (1)-(2) implementan "si el grupo está encendido, todas las secciones abiertas de cada oferta activa del grupo se dictan simultáneamente en ese bloque", aplicándose únicamente a los triples $(k,a,\pi)\in\Omega^{Elect}$.
- (3) asegura, mediante $\chi_{c,r,k}^{Elect}$, que todos los cursos-paralelos de algún agrupamiento asociado al grupo $k$ queden bloqueados, aunque la elección específica de sección del estudiante no se modele.
- Se combina con RLE.05, RLE.06-RLE.07, RCP.01 y RCP.02.
- Si una oferta activa $(a,\pi)$ no pertenece a ningún grupo, no existe triple en $\Omega^{Elect}$ y no se aplican (1)-(2); puede programarse libremente o crearse un grupo *singleton* $k$ para forzar simultaneidad.
- Si se quiere evitar que una misma oferta aparezca en dos bloques distintos el mismo día, debe añadirse una cota diaria/semanal adicional (ej. máximo 1 bloque activo por día para cada $(a,\pi)$).
- La simultaneidad de RCP.04 no reemplaza la restricción de carga semanal por sección (RCP.01 mediante $L_{a,\pi,g}^{Elect}$); $U_{k,s,p}^{Elect}$ sincroniza en una franja común todas las secciones abiertas del grupo, mientras $L_{a,\pi,g}^{Elect}$ controla cuántos minutos semanales debe programarse cada sección.

---

**RCP.05 — Plan Diferenciado (3° y 4° Medio): simultaneidad por grupos y bloqueo de cursos vía agrupamientos** · Tipo: Dura

*Descripción*: Análoga a RCP.04, pero para el Plan Común de Formación Diferenciada: si un grupo $k\in K^{Dif}$ está activo en un bloque $(s,p)$, cada oferta $(a,\pi)$ adscrita a ese grupo debe impartir todas sus secciones abiertas en ese bloque, y todos los curso-paralelos pertenecientes a los agrupamientos involucrados quedan bloqueados.

*Formulación algebraica*:

1. Coherencia grupo activo → todas las secciones se imparten: $\sum_{d\in D} x_{d,a,\pi,g,s,p}^{Dif} \ge U_{k,s,p}^{Dif} \quad \forall(k,a,\pi)\in\Omega^{Dif},\forall g\in G_{a,\pi}^{Dif},\forall s\in S,\forall p\in P^{Clases}$
2. Apagado de cada sección cuando el grupo no está activo: $\sum_{d\in D} x_{d,a,\pi,g,s,p}^{Dif} \le U_{k,s,p}^{Dif}$ (mismos índices).
3. Bloqueo de curso-paralelo cubierto por el grupo (con $\chi_{c,r,k}^{Dif}$): $u_{c,r,s,p} \ge \chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif} \quad \forall(c,r)\in R^{Med},\forall k\in K^{Dif},\forall s\in S,\forall p\in P^{Clases}$

*Notas y observaciones*:
- (1)-(2) implementan la regla "si el grupo $k$ está encendido, todas las secciones abiertas de cada oferta activa del grupo se dictan simultáneamente en $(s,p)$", solo para $(k,a,\pi)\in\Omega^{Dif}$.
- (3) bloquea, mediante $\chi_{c,r,k}^{Dif}$, todos los cursos-paralelos que pertenecen a algún agrupamiento asociado a una oferta diferenciada activa del grupo $k$.
- Se combina con RCP.01, RCP.02, RLE.05, RLE.06 y RLE.07.
- Si alguna oferta del Plan Diferenciado no pertenece a ningún grupo, no le aplican (1)-(2); puede programarse libremente o asignarse a un grupo unitario $k$.
- La simultaneidad de RCP.05 no reemplaza la carga semanal por sección (RCP.01 mediante $L_{a,\pi,g}^{Dif}$).

#### 5.5.3 Restricciones relacionadas con la Jornada Escolar y organización diaria – RJE (3)

---

**RJE.01 — Topes diarios de bloques/clases por curso (según régimen JEC/no JEC)** · Tipo: Dura

*Descripción*: Acota, para cada curso-paralelo $(c,r)$ y día $s$, la cantidad de bloques curriculares ocupados a un máximo coherente con la organización interna de la jornada definida por el establecimiento y el régimen del curso ($\rho_c$: JEC/no JEC). No obedece a una exigencia legal específica; se modela como regla operativa interna calibrable por nivel y régimen. Para evitar sobreconteo, la carga diaria se calcula mediante $u_{c,r,s,p}$.

*Formulación algebraica*:

$$\sum_{p\in P^{Clases}} u_{c,r,s,p}\cdot\delta_p \le MaxDay_c^{\rho_c}\cdot\mathcal{t} \qquad \forall(c,r)\in R^{Med},\forall s\in S$$

*Notas y observaciones*:
- No considera recreos ni colación (RLE.05); solo bloques curriculares ocupados mediante $u_{c,r,s,p}$.
- El término de optativa se representa mediante $U_{\pi,s,p}^{Opt}$ y $\zeta_{c,r,\pi}^{Opt}$: una franja optativa activa cuenta como un solo bloque ocupado para cada curso-paralelo perteneciente al agrupamiento.
- Para electivas/diferenciadas, la carga diaria se activa mediante $\chi_{c,r,k}^{Elect}\cdot U_{k,s,p}^{Elect}$ y $\chi_{c,r,k}^{Dif}\cdot U_{k,s,p}^{Dif}$: un grupo simultáneo cuenta como un solo bloque ocupado, aunque contenga múltiples ofertas o secciones.
- Se coordina con RCP.02 (ambas usan $u_{c,r,s,p}$ como variable de ocupación curricular): RJE.01 limita la carga diaria y RCP.02 asegura la carga semanal total exacta, evitando el sobreconteo de bloques simultáneos.

---

**RJE.02 — Colación estudiantil por curso/día en franjas definidas por establecimiento** · Tipo: Dura

*Descripción*: Ordena la jornada diaria y coordina la franja de almuerzo con la malla de clases. Garantiza que cada curso-paralelo $(c,r)$ tome colación estudiantil solo en los bloques definidos por el establecimiento y, cuando corresponda, exactamente una vez por día. Impide que un curso tenga clase y colación simultáneas en el mismo bloque. Fuente: artículo 18 del D.S. N° 755 de Educación (Reglamento de la Ley 19.532): "el tiempo para la alimentación... será de 3 horas y 45 minutos cronológicas a la semana" para Educación Media. La distribución diaria es una regla operativa interna que decide el establecimiento.

*Ámbito/Índices*: $\forall(c,r)\in R^{Med}, \forall s\in S, \forall p\in P$. Conjunto $P^{Col-Est}\subseteq P^{Clases}$. Variable $Col_{c,r,s,p}^{Est}\in\{0,1\}$. Parámetro exógeno $ReqCol_{c,r,s}^{Est}\in\{0,1\}$ (vale 1 cuando el establecimiento requiere que $(c,r)$ almuerce el día $s$).

*Formulación algebraica*:

1. Permite colación solo en bloques institucionalizados: $Col_{c,r,s,p}^{Est} \le \mathbf{1}[p\in P^{Col-Est}] \quad \forall(c,r)\in R^{Med},\forall s\in S,\forall p\in P$
2. Cardinalidad diaria (exactamente una si se requiere; cero si no): $\sum_{p\in P^{Col-Est}} Col_{c,r,s,p}^{Est} = ReqCol_{c,r,s}^{Est} \quad \forall(c,r)\in R^{Med},\forall s\in S$
3. No simultaneidad "clase vs. colación" para el mismo curso/bloque: $u_{c,r,s,p} + Col_{c,r,s,p}^{Est} \le 1 \quad \forall(c,r)\in R^{Med},\forall s\in S,\forall p\in P^{Clases}$

*Notas y observaciones*:
- (1) aplica decisión institucional: $P^{Col-Est}$ y $ReqCol_{c,r,s}^{Est}$ son datos exógenos; el solver no decide si el curso debe almorzar ese día, solo en qué período habilitado se asigna la colación.
- (2) impone la cardinalidad diaria según el parámetro exógeno.
- (3) usa $u_{c,r,s,p}$ (no sumas directas de $x^{Opt}, x^{Elect}, x^{Dif}$, que podrían sobrecontar secciones simultáneas).
- Coherente con RLE.05, RCP.02 y RJE.01 (todas usan $u_{c,r,s,p}$ como indicador único de ocupación curricular).
- $ReqCol_{c,r,s}^{Est}$ se considera parámetro exógeno, no variable de decisión, en esta formulación.

---

**RJE.03 — Recreos estudiantiles: coherencia y bloqueo del curso. Redundancia de implementación frente a RLE.05 si las variables se crean solo en dominios válidos** · Tipo: Dura

*Descripción*: Garantiza explícitamente que no se programen clases en bloques de recreo y que el curso-paralelo no quede marcado como ocupado por actividad curricular durante dichos bloques. Si RLE.05 ya impide clases fuera de $P^{Clases}$, o si las variables de clase se crean solo para $p\in P^{Clases}$, la prohibición es redundante. Se mantiene como control de consistencia.

*Ámbito/Índices*: $\forall(c,r)\in R^{Med}, s\in S, p\in P^{Recr}$. Suman: $d\in D, a\in A, A^{Opt}, A^{Elect}, A^{Dif}, \pi\in\Pi^{Elect},\Pi^{Dif}, g\in G_{c,a}^{Opt}, G_{a,\pi}^{Elect}, G_{a,\pi}^{Dif}$. Conjuntos: $P^{Recr}\subset P$. Variables: $x_{d,c,r,a,g,s,p}, x_{d,c,a,g,s,p}^{Opt}, x_{d,a,\pi,g,s,p}^{Elect}, x_{d,a,\pi,g,s,p}^{Dif}, u_{c,r,s,p}$.

*Formulación algebraica*:

1. Cero clases en recreo — redundancia de implementación si las variables de clase solo se crean para $p\in P^{Clases}$:

$$\sum_{d\in D}\sum_{a\in A} x_{d,c,r,a,g,s,p} + \mathbf{1}[c\in C^{Opt}]\sum_{d}\sum_{a\in A^{Opt}}\sum_{g\in G_{c,a}^{Opt}} x_{d,c,a,g,s,p}^{Opt} + \sum_{d}\sum_{a\in A^{Elect}}\sum_{\pi\in\Pi^{Elect}}\sum_{g\in G_{a,\pi}^{Elect}} \left(x_{d,a,\pi,g,s,p}^{Elect}\cdot\zeta_{c,r,\pi}^{Elect}\right) + \sum_{d}\sum_{a\in A^{Dif}}\sum_{\pi\in\Pi^{Dif}}\sum_{g\in G_{a,\pi}^{Dif}} \left(x_{d,a,\pi,g,s,p}^{Dif}\cdot\zeta_{c,r,\pi}^{Dif}\right) = 0 \qquad \forall c,r,s; \forall p\in P^{Recr}$$

   Esta restricción no modifica el conjunto factible si RLE.05 está activa o si las variables $x, x^{Opt}, x^{Elect}$ y $x^{Dif}$ no existen para $p\in P^{Recr}$.

2. Curso no ocupado por actividad curricular en recreo — redundancia de implementación si $u$ solo se crea para $p\in P^{Clases}$:

$$u_{c,r,s,p} = 0 \qquad \forall(c,r)\in R^{Med},\forall s\in S; \forall p\in P^{Recr}$$

   Esta restricción es necesaria solo si $u_{c,r,s,p}$ se define para todo $p\in P$. Si $u_{c,r,s,p}$ se crea únicamente para $p\in P^{Clases}$, esta condición es redundante y puede omitirse en la implementación.

*Notas y observaciones*:
- RJE.03 repite explícitamente una condición ya cubierta por RLE.05: no puede haber clases en períodos de recreo. Por tanto, la parte de "cero clases en recreo" debe considerarse una redundancia de implementación. La condición $u_{c,r,s,p}=0$ también es redundante si $u$ solo se crea para períodos de clase; en cambio, es útil si $u$ se define sobre todo $P$, porque evita que otros módulos interpreten un recreo como ocupación curricular.
- La colación estudiantil no se programa en recreo (está restringida a $P^{Col-Est}\subset P^{Clases}$; ver RLE.05 y RJE.02).
- Si el establecimiento tuviera sistema de recreos diferenciados por nivel, se puede reemplazar $P^{Recr}$ por subconjuntos por nivel ($P_c^{Recr}$). En el presente modelamiento se asume que no hay sistema de recreos diferenciados.

#### 5.5.4 Restricciones relacionadas con la normativa laboral docente – RLD (7)

---

**RLD.01 — Jornada máxima semanal del Docente (límite contractual operativo)** · Tipo: Dura

*Descripción*: Asegura que, para cada docente $d$, la jornada laboral semanal programada (clases, actividades no lectivas programadas y recreos) no exceda su jornada contractual semanal $J_d^{Contr}$ (minutos). Regla operativa basada en el contrato de trabajo vigente.

*Formulación algebraica*:

$$J_d^{FxDoc} \le J_d^{Contr} \qquad \forall d\in D$$
$$J_d^{Contr} \le JMax_d^{Contr} \; (\text{con } JMax_d^{Contr} = 44\times 60 = 2640 \text{ minutos}) \qquad \forall d\in D$$

*Notas y observaciones*:
- El tiempo de colación $Col_{d,s,p}^{Doc}$ no se incluye en esta restricción.
- Se apoya en RLE.05 (dominios de períodos) y RLE.09 (semántica de presencia/actividades) para evitar doble conteo en un mismo bloque.

---

**RLD.02 — Límite de horas lectivas semanales del docente** · Tipo: Dura

*Descripción*: Acota el tiempo lectivo semanal de cada docente respecto del tiempo semanal total asignado a funciones docentes, mediante el factor $\psi$. Asegura que $T_d^L$ no supere la proporción máxima permitida de $J_d^{FxDoc}$ (artículo 4° transitorio Ley 20.903 y Resolución Exenta N.º 0187/2023 de la Superintendencia de Educación; por regla general $\psi=0.65$).

*Formulación algebraica*: $T_d^L \le \psi\cdot J_d^{FxDoc} \qquad \forall d\in D$

*Notas y observaciones*:
- El tiempo de colación $Col_{d,s,p}^{Doc}$ no se incluye en $J_d^{FxDoc}$, porque no forma parte de la jornada laboral.
- Complementa RLD.01 ($J_d^{FxDoc}\le J_d^{Contr}$) — en conjunto aseguran que el tiempo total no exceda la jornada contractual y que la proporción lectiva respete el máximo legal.
- No se define $JMin_d^{FxDoc}$ como variable del modelo; la condición normativa queda representada por $T_d^L\le\psi\cdot J_d^{FxDoc}$. Puede calcularse como indicador posterior a la optimización si se requiere informar una jornada mínima equivalente.

---

**RLD.03 — Colación docente diaria por continuidad laboral** · Tipo: Dura

*Descripción*: El artículo 34 del Código del Trabajo y la jurisprudencia de la Dirección del Trabajo (Ord. N° 5196, 2018) exigen interrumpir la jornada diaria cuando existe trabajo continuo igual o superior al umbral $\Theta=300$ minutos. Se representa verificando ventanas continuas de períodos $(p,q)\in W^{Doc}$. La colación docente no se activa por la suma total diaria de actividades, sino por la existencia de una secuencia continua de trabajo (lectivo + no lectivo programado + recreo docente asignado). También asegura que la colación ocurra únicamente en bloques definidos previamente ($P^{Col-Doc}$) y que no coincida con ninguna otra actividad.

*Ámbito/Índices*: $\forall d\in D, s\in S, p\in P$. Ventanas continuas $(p,q)\in W^{Doc}$. Períodos contenidos en cada ventana $h\in I_{p,q}$. Conjuntos: $P^{Col-Doc}\subseteq P^{Clases}$. Parámetros: $\delta_p$, $\Theta$ (umbral de continuidad, exógeno). Variables: $v_{d,s,p}, n_{d,s,p}, B_{d,s,p}, Col_{d,s,p}^{Doc}$. Variable auxiliar de activación por ventana: $NeedCol_{d,s,p,q}^{Doc}\in\{0,1\}$, definida para todo $d\in D, s\in S, (p,q)\in W^{Doc}$. Variable auxiliar endógena: $ReqCol_{d,s}^{Doc}\in\{0,1\}$ (es 1 si en el día $s$ existe al menos una ventana continua que justifica asignar colación docente al docente $d$).

*Formulación algebraica*:

1. Control de continuidad laboral docente mediante ventanas deslizantes:

$$\sum_{h\in I_{p,q}} (v_{d,s,h}+n_{d,s,h}+B_{d,s,h}) \le |I_{p,q}|-1+\sum_{h\in I_{p,q}} Col_{d,s,h}^{Doc} \qquad \forall d\in D,\forall s\in S,\forall(p,q)\in W^{Doc}$$

   Impide que el docente $d$ mantenga actividad laboral en todos los períodos de una ventana continua $(p,q)$ cuya duración acumulada sea $\ge\Theta$, salvo que exista una colación docente asignada dentro de esa misma ventana. Si dentro de la ventana existe al menos un período sin actividad laboral docente, la continuidad se interrumpe y no se exige colación dentro de esa ventana.

2. Detección de ventanas que justifican colación docente:

$$NeedCol_{d,s,p,q}^{Doc} \le v_{d,s,h}+n_{d,s,h}+B_{d,s,h}+Col_{d,s,h}^{Doc} \qquad \forall d\in D,\forall s\in S,\forall(p,q)\in W^{Doc},\forall h\in I_{p,q}$$
$$NeedCol_{d,s,p,q}^{Doc} \ge \sum_{h\in I_{p,q}}(v_{d,s,h}+n_{d,s,h}+B_{d,s,h}+Col_{d,s,h}^{Doc}) - |I_{p,q}| + 1 \qquad \forall d\in D,\forall s\in S,\forall(p,q)\in W^{Doc}$$

   Con estas dos restricciones, $NeedCol_{d,s,p,q}^{Doc}=1$ solo cuando todos los períodos de la ventana $(p,q)$ están cubiertos por actividad laboral docente o por colación docente. Si al menos un período de la ventana queda vacío, entonces $NeedCol_{d,s,p,q}^{Doc}=0$.

3. Activación estricta del requerimiento diario de colación:

$$ReqCol_{d,s}^{Doc} \ge NeedCol_{d,s,p,q}^{Doc} \qquad \forall d\in D,\forall s\in S,\forall(p,q)\in W^{Doc}$$
$$ReqCol_{d,s}^{Doc} \le \sum_{(p,q)\in W^{Doc}} NeedCol_{d,s,p,q}^{Doc} \qquad \forall d\in D,\forall s\in S$$

   Estas restricciones hacen que $ReqCol_{d,s}^{Doc}=1$ si y solo si existe al menos una ventana continua que justifica colación docente. Si ninguna ventana activa $NeedCol_{d,s,p,q}^{Doc}$, entonces $ReqCol_{d,s}^{Doc}=0$, y por tanto el solver no puede asignar colación docente en ese día.

4. Cardinalidad diaria de colación docente:

$$\sum_{p\in P^{Col-Doc}} Col_{d,s,p}^{Doc} = ReqCol_{d,s}^{Doc} \qquad \forall d\in D,\forall s\in S$$

   Asigna exactamente un bloque de colación docente si $ReqCol_{d,s}^{Doc}=1$, y prohíbe asignar colación si $ReqCol_{d,s}^{Doc}=0$.

5. Vinculación de la colación con una ventana que la justifica:

$$Col_{d,s,h}^{Doc} \le \sum_{\substack{(p,q)\in W^{Doc}\\ h\in I_{p,q}}} NeedCol_{d,s,p,q}^{Doc} \qquad \forall d\in D,\forall s\in S,\forall h\in P^{Col-Doc}$$

   Impide asignar colación en un período $h$ que no pertenezca a ninguna ventana continua que justifique colación docente, evitando que el solver use $Col_{d,s,h}^{Doc}=1$ para llenar un hueco interno no obligatorio y reducir artificialmente la penalización por huecos.

6. No simultaneidad de colación con otras actividades:

$$v_{d,s,p}+n_{d,s,p}+B_{d,s,p}+Col_{d,s,p}^{Doc} \le 1 \qquad \forall d\in D,\forall s\in S,\forall p\in P$$

   Coherente con RLE.10; puede mantenerse como redundancia útil para endurecer el modelo.

7. Ubicación en franjas institucionalizadas (ya cubierta por RLE.05; se deja explícita como refuerzo):

$$Col_{d,s,p}^{Doc} \le \mathbf{1}[p\in P^{Col-Doc}] \qquad \forall d\in D,\forall s\in S,\forall p\in P$$

*Notas y observaciones*:
- Si el colegio fija ventanas preferidas para colación docente, se debe restringir $P^{Col-Doc}$ a esos bloques o agregar una restricción blanda que penalice salirse de tales ventanas preferidas. En cualquier caso, dichas ventanas preferidas no deben reemplazar la condición principal de continuidad laboral representada mediante $W^{Doc}$.
- Es coherente con RLE.05 (dominio de períodos), RLE.09 (semántica de presencia/actividad), RLE.10 (una sola actividad por período y docente) y RLD.01–RLD.02. La diferencia central es que RLD.03 no opera sobre el total diario acumulado, sino sobre ventanas continuas $W^{Doc}$, evitando activar colación cuando la jornada del docente se encuentra efectivamente interrumpida.
- La formulación por ventanas continuas evita falsos positivos de colación. Por ejemplo, si un docente tiene 180 minutos de actividad en la mañana y 180 minutos en la tarde, separados por una interrupción sin actividad laboral, el total diario supera $\Theta$, pero no existe necesariamente una secuencia continua de trabajo de 300 minutos. En ese caso, no corresponde activar colación por acumulación diaria total.
- La activación estricta de $ReqCol_{d,s}^{Doc}$ impide que el solver asigne colación docente cuando no existe ninguna ventana continua que la justifique. Esto es relevante porque $Col_{d,s,p}^{Doc}$ activa presencia docente en $Y_{d,s,p}$; por tanto, una colación innecesaria podría transformar artificialmente un hueco interno en presencia registrada y reducir indebidamente la penalización por huecos.
- *Advertencia técnica para implementación*: la restricción de ventanas usa $|I_{p,q}|$, no $\sum\delta_h$, porque $W^{Doc}$ ya fue definido con ventanas cuya duración acumulada alcanza o supera $\Theta$. Así, cada ventana de $W^{Doc}$ es una ventana relevante desde el punto de vista legal; la restricción solo verifica si todos los períodos de esa ventana están ocupados laboralmente por el docente sin interrupción.
- *Advertencia técnica*: la restricción de ventanas usa $|I_{p,q}|$, no $\sum\delta_h$, porque $W^{Doc}$ ya fue definido con ventanas cuya duración acumulada alcanza o supera $\Theta$.

---

**RLD.04 — Registro, validación y cierre de presencia docente en Recreos** · Tipo: Dura

*Descripción*: Establece la coherencia de $B_{d,s,p}$ como presencia del docente durante períodos de recreo (solo en $P^{Recr}$, y requiere disponibilidad). Además, si un período de recreo queda entre dos períodos con presencia del docente, el modelo debe marcar dicho recreo como presencia docente ($B_{d,s,p}=1$), evitando una salida artificial del establecimiento durante un recreo intermedio.

*Formulación algebraica*:

1. Recreo docente solo en bloques de recreo (redundante si $B$ se crea solo para $p\in P^{Recr}$): $B_{d,s,p}\le\mathbf{1}[p\in P^{Recr}]$
2. Equivalencia presencia↔recreo en períodos de recreo: $Y_{d,s,p}\le B_{d,s,p} \quad \forall d,s,p\in P^{Recr}$ (junto con RLE.10, resulta $Y_{d,s,p}=B_{d,s,p}$ en $P^{Recr}$).
3. Disponibilidad como condición necesaria de presencia en recreo: $B_{d,s,p}\le Disp_{d,s,p} \quad \forall d,s,p\in P^{Recr}$
4. Cierre de presencia docente en recreos intermedios: $B_{d,s,p}\ge Y_{d,s,p^-}+Y_{d,s,p^+}-1 \quad \forall d\in D,\forall s\in S,\forall p\in P^{Recr-Int}$

*Notas y observaciones*:
- (1) refuerza RLE.05; redundancia si $B$ se crea únicamente para $p\in P^{Recr}$.
- (4) evita una inconsistencia operativa: si el docente tiene presencia antes y después de un recreo intermedio, se considera que permanece en el establecimiento durante dicho recreo, y este debe contabilizarse como presencia docente y como tiempo de recreo asignado. Incide en el cálculo de $T_d^R$, $J_d^{FxDoc}$ y en la permanencia semanal.

---

**RLD.05 — Límite diario de tiempo laboral asignado al docente** · Tipo: Dura

*Descripción*: Acota, para cada docente $d$ y día $s$, la permanencia laboral diaria a un máximo permitido, evitando jornadas diarias excesivas.

*Formulación algebraica*: $\sum_{p\in P}[(v_{d,s,p}+n_{d,s,p}+B_{d,s,p})\cdot\delta_p] \le MaxLabDay_d \qquad \forall d\in D,\forall s\in S$

*Notas y observaciones*:
- Se coordina con RLD.01 (tope semanal del contrato de trabajo).
- Este aspecto ya se controla parcialmente con la cota "largo del día" $U_s^{day}=\sum_{p\in P}\delta_p$, lo que hace que esta restricción sea en parte redundante; se incluye porque permite que el modelo tenga alcance en otros problemas de optimización que consideren tiempos destinados a funciones técnico-pedagógicas, docentes-directivas u otras.

---

**RLD.06 — Tiempo mínimo semanal de recreo del docente** · Tipo: Dura

*Descripción*: Asegura que cada docente $d$ cumpla el tiempo mínimo semanal de recreo exigido por la normativa: $\mathcal{r}=4$ minutos por cada hora pedagógica lectiva asignada. Se calcula a partir del tiempo lectivo semanal $T_d^L$ (Ley 20.903 y art. 129 del D.S. 453 MINEDUC).

*Formulación algebraica*: el mínimo semanal exigido: $TMin_d^R = \frac{\mathcal{r}}{\mathcal{t}}\cdot T_d^L \quad \forall d\in D$, donde $T_d^L=\sum_{s\in S}\sum_{p\in P^{Clases}} v_{d,s,p}\cdot\delta_p$. La restricción: $T_d^R \ge TMin_d^R \quad \forall d\in D$, donde $T_d^R=\sum_{s\in S}\sum_{p\in P^{Recreo}} B_{d,s,p}\cdot\delta_p$.

*Notas y observaciones*:
- $T_d^L$ usa $v_{d,s,p}$ para captar todo el tiempo lectivo (clases regulares, optativas, electivas y diferenciadas), gracias a RLE.03 y RLE.09.
- Coherente con RLD.04 (validación de $B_{d,s,p}$), RLE.10 (una sola actividad por período) y RLE.09 (semántica de $v_{d,s,p}$).
- El mínimo no debe calcularse contando simplemente la cantidad de períodos lectivos en que $v_{d,s,p}=1$; debe calcularse sobre el tiempo lectivo semanal en minutos, convertido a horas pedagógicas mediante $\mathcal{t}$.

---

**RLD.07 — Semántica y validación de "primer/último/huecos" (docente, por día)** · Tipo: Dura

*Descripción*: Define de forma operativa los indicadores por docente y día de: día activo, primer bloque con presencia registrada, último bloque con presencia registrada, huecos internos y permanencia física diaria. Con esto se calcula $Span_{d,s}$, componente diario de la permanencia física que se minimiza en la función objetivo.

*Formulación algebraica*:

0. Activación del día con presencia registrada: $Y_{d,s,p}\le ActDay_{d,s}$ y $ActDay_{d,s}\le\sum_{p\in P} Y_{d,s,p} \quad \forall d,s,p$
1. Primer bloque del día (activación mínima suficiente): $f_{d,s,p}\le Y_{d,s,p}$ y $f_{d,s,p}\ge Y_{d,s,p}-\sum_{q<p} Y_{d,s,q} \quad \forall d,s,p$
2. Último bloque del día: $\ell_{d,s,p}\le Y_{d,s,p}$ y $\ell_{d,s,p}\ge Y_{d,s,p}-\sum_{q>p} Y_{d,s,q} \quad \forall d,s,p$
2.1 Unicidad del primer y último bloque: $\sum_{p\in P} f_{d,s,p} = ActDay_{d,s}$ y $\sum_{p\in P} \ell_{d,s,p} = ActDay_{d,s} \quad \forall d,s$ (impide múltiples primeros/últimos bloques que manipulen artificialmente $Span_{d,s}$).
3. Huecos dentro del día (detección exacta mediante $Pre_{d,s,p}$ y $Post_{d,s,p}$):
   - 3.1 Activación de presencia anterior: $Pre_{d,s,p}\le\sum_{q<p} Y_{d,s,q}$ y $Pre_{d,s,p}\ge Y_{d,s,q} \; \forall q<p$
   - 3.2 Activación de presencia posterior: $Post_{d,s,p}\le\sum_{q>p} Y_{d,s,q}$ y $Post_{d,s,p}\ge Y_{d,s,q} \; \forall q>p$
   - 3.3 Detección exacta de hueco interno: $Huec_{d,s,p}\le 1-Y_{d,s,p}$; $Huec_{d,s,p}\le Pre_{d,s,p}$; $Huec_{d,s,p}\le Post_{d,s,p}$; $Huec_{d,s,p}\ge Pre_{d,s,p}+Post_{d,s,p}+(1-Y_{d,s,p})-2$
4. Cálculo de permanencia física diaria: $Span_{d,s} = \sum_{p\in P}\tau_p^{fin}\cdot\ell_{d,s,p} - \sum_{p\in P}\tau_p^{ini}\cdot f_{d,s,p} \quad \forall d,s$

*Notas y observaciones*:
- Estas definiciones se apoyan en RLE.10 (una sola actividad por período) y RLE.09 (presencia coherente con actividades).
- La detección de huecos debe formularse como equivalencia lógica (no solo cotas superiores): sin la cota inferior de 3.3, el solver podría dejar $Huec_{d,s,p}=0$ para evitar la penalización de RPE.01 aunque el bloque sea efectivamente un hueco interno.
- Con $f, \ell, \tau_p^{ini}, \tau_p^{fin}$ se calcula directamente $Span_{d,s}$, que representa la permanencia física diaria minimizada en la FO principal.
- El esquema actual cuenta cada período vacío entre presencias; existe la posibilidad de no contar múltiples huecos contiguos como un solo "bloque de hueco" agregando auxiliares adicionales para detectar inicios de hueco.

#### 5.5.5 Restricciones relacionadas con las políticas del establecimiento – RPE (5)

---

**RPE.01 — Compactación docente (penalización de huecos internos)** · Tipo: Blanda (Penalización)

*Descripción*: Desincentiva huecos internos dentro del tramo de permanencia física diaria del docente, penalizando los bloques sin actividad registrada que quedan entre el primer y el último bloque con presencia registrada del mismo día. Dado que la FO principal ya minimiza $Span_{d,s}$, RPE.01 opera como término secundario de compactación. No proviene de norma externa; es una política de calidad de horario del establecimiento.

*Formulación algebraica* (incorporación como término blando en la FO existente):

$$FO \leftarrow FO + \lambda^{Huec}\cdot\sum_{d\in D}\sum_{s\in S}\sum_{p\in P} (Huec_{d,s,p}\cdot\delta_p)$$

Este término no sustituye la minimización de permanencia física ($\sum_{d,s} Span_{d,s}$); solo actúa como penalización secundaria para compactar la estructura interna del span diario.

*Notas y observaciones*:
- No altera restricciones duras; solo rompe empates entre soluciones con igual permanencia, prefiriendo aquellas con menor número/duración de huecos.
- Es recomendable mantener $\lambda^{Huec}$ moderado para no forzar reordenamientos que entren en tensión con mínimos por asignatura, colación y recreos.

---

**RPE.02 — Ventanas preferidas para asignaturas de mayor carga cognitiva (preferencia en la mañana)** · Tipo: Blanda (Penalización)

*Descripción*: Desincentiva que ciertas asignaturas se programen en bloques de tarde, privilegiando su ubicación en la mañana (política pedagógica del establecimiento por mejor rendimiento cognitivo en primeras franjas; no proviene de norma externa).

*Formulación algebraica* (incorporación como término blando en la FO existente):

$$FO \leftarrow FO + \lambda^{LM,PM}\cdot\sum_{c}\sum_{r\in R(c)}\sum_{a}\sum_{d}\sum_{s}\sum_{p\in P^{Clases}} (x_{d,c,r,a,s,p}\cdot\delta_p)\cdot(LM_a\cdot PM_p)$$

En forma genérica: $\lambda^{LM,PM}\sum_{d,*,a,s,p} x_{d,*,a,s,p}\cdot\delta_p\cdot(LM_a\cdot PM_p)$, donde $*$ puede tomar la configuración de receptores de asignaturas regulares $(c,r)$, optativas $(c)$, o electivas/Plan Diferenciado $(\pi)$.

*Notas y observaciones*:
- La estructura del modelo no cambia; $LM_a$ y $PM_p$ son máscaras de datos que ya se cargan desde el calendario y la malla de asignaturas — no introducen nuevas variables ni restricciones duras.
- Si el establecimiento permite excepciones justificadas (ej. por disponibilidad docente), mantener esta preferencia como blanda es adecuado: el solver podrá ubicar alguna sesión en la tarde si el costo de hacerlo en la mañana es muy alto por otras restricciones.

---

**RPE.03 — Distribución semanal mínima por asignatura (evitar concentración)** · Tipo: Blanda (Penalización)

*Descripción*: Desincentiva que la carga semanal de una misma asignatura se concentre en 1 o 2 días, exigiendo su distribución en al menos un número configurable de días distintos. Política parametrizable por asignatura y nivel (ej. "si la carga semanal de $a$ en $c$ es ≥ 5 horas, debe programarse en ≥ 2 días").

Se contemplan tres casos: asignaturas regulares, optativas y ofertas electivas/diferenciadas (agrupadas bajo notación $Off$, dominio $\Omega^{Off}=\Omega^{Elect}\cup\Omega^{Dif}$).

*Parámetros*: $ReqDays_{c,a}^{Reg}, ReqDays_{\pi,a}^{Opt}, ReqDays_{a,\pi}^{Off} \in \mathbb{Z}_+$ (días mínimos exigidos), derivados exógenamente de las horas del Plan de Estudios MINEDUC u horas efectivamente abiertas.

*Variables auxiliares nuevas (binarias de activación por día)*: $\Gamma_{c,r,a,s}^{Reg}$ (regulares), $\Gamma_{\pi,a,s}^{Opt}$ (optativas), $\Gamma_{a,\pi,s}^{Off}$ (electivas/diferenciadas). Holguras no negativas: $\varsigma_{c,r,a}^{Reg}, \varsigma_{\pi,a}^{Opt}, \varsigma_{a,\pi}^{Off} \ge 0$ (independientes entre sí, sin relación de orden). Pesos: $\lambda_{days}^{Reg}, \lambda_{days}^{Opt}, \lambda_{days}^{Off} > 0$.

*Formulación algebraica*:

**A. Asignaturas regulares**: enlace "hay clase ese día" → activación de $\Gamma^{Reg}$ (con $M^{day}:=|D|\cdot|P^{Clases}|$):

$$\sum_{d\in D}\sum_{p\in P^{Clases}} x_{d,c,r,a,s,p} \ge \Gamma_{c,r,a,s}^{Reg} \quad \text{y} \quad \sum_{d\in D}\sum_{p\in P^{Clases}} x_{d,c,r,a,s,p} \le M^{day}\cdot\Gamma_{c,r,a,s}^{Reg} \qquad \forall c,r,a,s$$

Días mínimos (con holgura penalizada): $\sum_{s\in S} \Gamma_{c,r,a,s}^{Reg} + \varsigma_{c,r,a}^{Reg} \ge ReqDays_{c,a}^{Reg} \quad \forall c,r,a$

**B. Asignaturas Optativas** (nivel con franja común):

1. Enlace "hay clase ese día" → activación de $\Gamma^{Opt}$:

$$\sum_{d\in D}\sum_{g\in G_{\pi,a}^{Opt}}\sum_{p\in P^{Clases}} x_{d,\pi,a,g,s,p}^{Opt} \ge \Gamma_{\pi,a,s}^{Opt} \qquad \forall\pi\in\Pi^{Opt}, a\in A^{Opt}: |G_{\pi,a}^{Opt}|>0, \forall s\in S$$
$$\sum_{d\in D}\sum_{g\in G_{\pi,a}^{Opt}}\sum_{p\in P^{Clases}} x_{d,\pi,a,g,s,p}^{Opt} \le M_{day,\pi,a}^{Opt}\cdot\Gamma_{\pi,a,s}^{Opt} \qquad \forall\pi\in\Pi^{Opt}, a\in A^{Opt}: |G_{\pi,a}^{Opt}|>0, \forall s\in S$$

   donde $M_{day,\pi,a}^{Opt} = |G_{\pi,a}^{Opt}|\cdot|P^{Clases}|$.

2. Días mínimos (con holgura penalizada):

$$\sum_{s\in S} \Gamma_{\pi,a,s}^{Opt} + \varsigma_{\pi,a}^{Opt} \ge ReqDays_{\pi,a}^{Opt} \qquad \forall\pi\in\Pi^{Opt}, a\in A^{Opt}: |G_{\pi,a}^{Opt}|>0$$

   La distribución semanal mínima se evalúa por agrupamiento optativo, evitando que dos paralelos independientes sean tratados como si tuvieran necesariamente el mismo calendario de optativas.

**C. Electivas y Plan Diferenciado** (por oferta $(a,\pi)$):

1. Enlace "hay clase ese día" → activación de $\Gamma^{Off}$:

   *Electivas*:
   $$\sum_{d\in D}\sum_{g\in G_{a,\pi}^{Elect}}\sum_{p\in P^{Clases}} x_{d,a,\pi,g,s,p}^{Elect} \ge \Gamma_{a,\pi,s}^{Off} \qquad \forall a\in A^{Elect}, \pi\in\Pi^{Elect}, s\in S$$
   $$\sum_{d\in D}\sum_{g\in G_{a,\pi}^{Elect}}\sum_{p\in P^{Clases}} x_{d,a,\pi,g,s,p}^{Elect} \le M^{day}\cdot\Gamma_{a,\pi,s}^{Off} \qquad \forall a\in A^{Elect}, \forall\pi\in\Pi^{Elect}, s\in S$$

   *Plan Diferenciado*:
   $$\sum_{d\in D}\sum_{g\in G_{a,\pi}^{Dif}}\sum_{p\in P^{Clases}} x_{d,a,\pi,g,s,p}^{Dif} \ge \Gamma_{a,\pi,s}^{Off} \qquad \forall a\in A^{Dif}, \pi\in\Pi^{Dif}, s\in S$$
   $$\sum_{d\in D}\sum_{g\in G_{a,\pi}^{Dif}}\sum_{p\in P^{Clases}} x_{d,a,\pi,g,s,p}^{Dif} \le M^{day}\cdot\Gamma_{a,\pi,s}^{Off} \qquad \forall a\in A^{Dif}, \forall\pi\in\Pi^{Dif}, \forall s\in S$$

2. Días mínimos (con holgura penalizada):

$$\sum_{s\in S} \Gamma_{a,\pi,s}^{Off} + \varsigma_{a,\pi}^{Off} \ge ReqDays_{a,\pi}^{Off} \qquad \forall(a,\pi)\in\Omega^{Off}$$

**D. Penalización en la función objetivo**:

$$FO \leftarrow FO + \left[\lambda_{days}^{Reg}\cdot\left(\sum_{(c,r)\in R^{Med}}\sum_{a\in A^{Med}} \varsigma_{c,r,a}^{Reg}\right)\right] + \left[\lambda_{days}^{Opt}\cdot\left(\sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}} \varsigma_{\pi,a}^{Opt}\right)\right] + \left[\lambda_{days}^{Off}\cdot\left(\sum_{(a,\pi)\in\Omega^{Off}} \varsigma_{a,\pi}^{Off}\right)\right]$$

De forma genérica: $\sum_{m\in\{Reg,Opt,Off\}} \lambda_{days}^{m}\cdot\sum_{i\in\Omega^{m}} \varsigma_i^{m}$, donde $\Omega^{Reg}=\{(c,r,a):(c,r)\in R^{Med}, a\in A^{Reg}\}$, $\Omega^{Opt,Days}=\{(\pi,a):\pi\in\Pi^{Opt}, a\in A^{Opt}, |G_{\pi,a}^{Opt}|>0\}$, $\Omega^{Off}=\Omega^{Elect}\cup\Omega^{Dif}$. Esta expresión genérica indica que cada familia de holguras debe penalizarse con su propio peso: $\lambda_{days}^{Reg}, \lambda_{days}^{Opt}$ y $\lambda_{days}^{Off}$.

*Notas y observaciones*:
- La preferencia del colegio se captura mediante $ReqDays(*)$, calculado fuera del modelo a partir de la carga semanal exacta definida exógenamente. Por ejemplo, para asignaturas regulares, si $L_{c,r,a}^{Reg}\ge 5$, la política del colegio podría definir $ReqDays_{c,r,a}^{Reg}=2$; si $L_{c,r,a}^{Reg}\ge 8$, podría definir $ReqDays_{c,r,a}^{Reg}=3$. Para optativas y ofertas $Off$, el mismo criterio debe aplicarse sobre $L_c^{Opt}, L_{a,\pi,g}^{Elect}$ o $L_{a,\pi,g}^{Dif}$, según corresponda.
- El uso de holguras $\varsigma$ permite excepciones controladas. El costo en la función objetivo se calibra por familia de modalidad mediante $\lambda_{days}^{Reg}, \lambda_{days}^{Opt}$ y $\lambda_{days}^{Off}$. En particular, las holguras de electivas y diferenciadas $\varsigma_{a,\pi}^{Off}$ deben penalizarse con $\lambda_{days}^{Off}$.
- En caso de que alguna oferta/asignatura no se abra en una semana ($|G|=0$ o carga 0), se debe fijar $ReqDays=0$, para que la desigualdad quede automáticamente satisfecha.

---

**RPE.04 — Preferencias para asignación de bloques continuos para ciertas asignaturas** · Tipo: Blanda (preferencia con holguras penalizadas en la FO)

*Descripción*: Favorece configuraciones pedagógicas que regulan la continuidad de bloques en determinadas asignaturas, distinguiendo: (a) **continuidad mínima** — que una asignatura, una vez iniciada en un día, se imparta en al menos cierta cantidad de bloques consecutivos; y (b) **continuidad máxima** — que evita secuencias excesivamente largas. Ambas parametrizables por asignatura, curso-paralelo, nivel u oferta, según modalidad, implementadas con holguras penalizadas para permitir excepciones justificadas sin romper la factibilidad.

*Ámbito/Índices*: Docentes $d\in D$; secciones $g$ (según corresponda); asignaturas regulares $(c,r)\in R^{Med}, a\in A, s\in S, p\in P^{Clases}$ (ordenado temporalmente); asignaturas optativas $c\in C^{Opt}, a\in A^{Opt}, s,p$ (con franjas simultáneas); asignaturas Electivas/Plan Diferenciado $(a,\pi)\in\Omega^{Off}, s\in S, p\in P^{Clases}$.

*Parámetros de límite de continuidad* (reflejan políticas del establecimiento; pueden fijarse solo para las asignaturas de interés, dejando un valor grande para el resto): $MinRun_{c,a}^{Reg}\in\mathbb{Z}_{\ge 1}$ y $MaxRun_{c,a}^{Reg}\in\mathbb{Z}_{\ge MinRun_{c,a}^{Reg}}$ (regulares); $MinRun_{\pi,a}^{Opt}\in\mathbb{Z}_{\ge 1}$ y $MaxRun_{\pi,a}^{Opt}\in\mathbb{Z}_{\ge MinRun_{\pi,a}^{Opt}}$ (optativas); $MinRun_{a,\pi}^{Off}\in\mathbb{Z}_{\ge 1}$ y $MaxRun_{a,\pi}^{Off}\in\mathbb{Z}_{\ge MinRun_{a,\pi}^{Off}}$ (electivas/diferenciadas), donde $MinRun$ representa la cantidad mínima deseada de bloques consecutivos y $MaxRun$ el máximo de bloques consecutivos.

*Variables*: se define una variable auxiliar binaria $X$ que detecta si una asignatura u oferta se encuentra programada en el día $s$, período $p$:

- Regulares: $X_{c,r,a,s,p}^{Reg} = \sum_{d\in D} x_{d,c,r,a,s,p} \quad \forall(c,r)\in R^{Med},\forall a\in A^{Reg},\forall s\in S,\forall p\in P^{Clases}$
- Optativas: $X_{\pi,a,s,p}^{Opt}\in\{0,1\} = U_{\pi,s,p}^{Opt} \quad \forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}: |G_{\pi,a}^{Opt}|>0,\forall s\in S,\forall p\in P^{Clases}$
- Electivas/Diferenciadas: $X_{a,\pi,s,p}^{Off}\in\{0,1\} \quad \forall(a,\pi)\in\Omega^{Off},\forall s\in S,\forall p\in P^{Clases}$

Para formular continuidad mínima se define una variable auxiliar binaria que detecta el inicio de una secuencia de bloques consecutivos: $Start_{c,r,a,s,p}^{Reg}\in\{0,1\}$ (regulares), $Start_{\pi,a,s,p}^{Opt}\in\{0,1\}$ (optativas), $Start_{a,\pi,s,p}^{Off}\in\{0,1\}$ (electivas/diferenciadas). Estas variables toman valor 1 si en el período $p$ comienza una secuencia de bloques consecutivos de la asignatura u oferta correspondiente.

*Holguras*: por continuidad mínima $\varsigma_{c,r,a,s,p}^{Reg,Min}, \varsigma_{\pi,a,s,p}^{Opt,Min}, \varsigma_{a,\pi,s,p}^{Off,Min} \ge 0$; por continuidad máxima $\varsigma_{c,r,a,s,p}^{Reg,Max}, \varsigma_{\pi,a,s,p}^{Opt,Max}, \varsigma_{a,\pi,s,p}^{Off,Max} \ge 0$. Las holguras $Min$ penalizan interrupciones de secuencias que deberían ser más largas; las holguras $Max$ penalizan secuencias que exceden el máximo deseado.

*Pesos*: $\lambda_{run}^{Reg,Min}>0, \lambda_{run}^{Reg,Max}>0, \lambda_{run}^{Opt,Min}>0, \lambda_{run}^{Opt,Max}>0, \lambda_{run}^{Off,Min}>0, \lambda_{run}^{Off,Max}>0$. Estos pesos permiten calibrar separadamente la importancia de cumplir la continuidad mínima y la continuidad máxima.

*Formulación algebraica*:

**A. Asignaturas regulares**:

- Inicio de secuencia, primer período lectivo del día: $Start_{c,r,a,s,p}^{Reg} = X_{c,r,a,s,p}^{Reg} \quad \forall(c,r)\in R^{Med},\forall a\in A^{Reg},\forall s\in S,\forall p=p_1$
- Para períodos posteriores ($p^-$ = período lectivo inmediatamente anterior a $p$ dentro del día): $Start_{c,r,a,s,p}^{Reg} \ge X_{c,r,a,s,p}^{Reg} - X_{c,r,a,s,p^-}^{Reg}$; $Start_{c,r,a,s,p}^{Reg} \le X_{c,r,a,s,p}^{Reg}$; $Start_{c,r,a,s,p}^{Reg} \le 1 - X_{c,r,a,s,p^-}^{Reg}$ $\quad \forall(c,r)\in R^{Med},\forall a\in A^{Reg},\forall s\in S,\forall p\in P^{Clases}\setminus\{p_1\}$
- Continuidad mínima: si una secuencia de la asignatura $a$ inicia en el período $p$, se prefiere que alcance al menos $MinRun_{c,a}^{Reg}$ bloques consecutivos: $$\sum_{q=p}^{p+MinRun_{c,a}^{Reg}-1} X_{c,r,a,s,q}^{Reg} + \varsigma_{c,r,a,s,p}^{Reg,Min} \ge MinRun_{c,a}^{Reg}\cdot Start_{c,r,a,s,p}^{Reg}$$ $\forall(c,r)\in R^{Med},\forall a\in A^{Reg},\forall s\in S,\forall p: (p,\ldots,p+MinRun_{c,a}^{Reg}-1)\subseteq P^{Clases}$
- Continuidad máxima: para cada día $s$ y cada ventana deslizante de longitud $MaxRun_{c,a}^{Reg}+1$ sobre $P^{Clases}$: $$\sum_{q=p}^{p+MaxRun_{c,a}^{Reg}} X_{c,r,a,s,q}^{Reg} \le MaxRun_{c,a}^{Reg} + \varsigma_{c,r,a,s,p}^{Reg,Max}$$ $\forall(c,r)\in R^{Med},\forall a\in A^{Reg},\forall s\in S,\forall p: (p,\ldots,p+MaxRun_{c,a}^{Reg})\subseteq P^{Clases}$

**B. Asignaturas Optativas** (nivel con franja común):

- Inicio de secuencia: $Start_{\pi,a,s,p}^{Opt} = X_{\pi,a,s,p}^{Opt} \quad \forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}$ con $|G_{\pi,a}^{Opt}|>0,\forall s\in S,\forall p=p_1$
- Para períodos posteriores: $Start_{\pi,a,s,p}^{Opt}\ge X_{\pi,a,s,p}^{Opt}-X_{\pi,a,s,p^-}^{Opt}$; $Start_{\pi,a,s,p}^{Opt}\le X_{\pi,a,s,p}^{Opt}$; $Start_{\pi,a,s,p}^{Opt}\le 1-X_{\pi,a,s,p^-}^{Opt}$ $\quad \forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}$ con $|G_{\pi,a}^{Opt}|>0,\forall s\in S,\forall p\in P^{Clases}\setminus\{p_1\}$
- Continuidad mínima: $$\sum_{q=p}^{p+MinRun_{\pi,a}^{Opt}-1} X_{\pi,a,s,q}^{Opt} + \varsigma_{\pi,a,s,p}^{Opt,Min} \ge MinRun_{\pi,a}^{Opt}\cdot Start_{\pi,a,s,p}^{Opt}$$ $\forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}$ con $|G_{\pi,a}^{Opt}|>0,\forall s\in S,\forall p: (p,\ldots,p+MinRun_{\pi,a}^{Opt}-1)\subseteq P^{Clases}$
- Continuidad máxima: para cada día $s$ y cada ventana deslizante de longitud $MaxRun_{\pi,a}^{Opt}+1$: $$\sum_{q=p}^{p+MaxRun_{\pi,a}^{Opt}} X_{\pi,a,s,q}^{Opt} \le MaxRun_{\pi,a}^{Opt} + \varsigma_{\pi,a,s,p}^{Opt,Max}$$ $\forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}$ con $|G_{\pi,a}^{Opt}|>0,\forall s\in S,\forall p: (p,\ldots,p+MaxRun_{\pi,a}^{Opt})\subseteq P^{Clases}$
- Vinculación de $X^{Opt}$ con las variables de asignación optativa: $$X_{\pi,a,s,p}^{Opt} \le \sum_{d\in D}\sum_{g\in G_{\pi,a}^{Opt}} x_{d,\pi,a,g,s,p}^{Opt} \qquad \sum_{d\in D}\sum_{g\in G_{\pi,a}^{Opt}} x_{d,\pi,a,g,s,p}^{Opt} \le |G_{\pi,a}^{Opt}|\cdot X_{\pi,a,s,p}^{Opt}$$ $\forall\pi\in\Pi^{Opt},\forall a\in A^{Opt}$ con $|G_{\pi,a}^{Opt}|>0,\forall s\in S,\forall p\in P^{Clases}$. Con estas restricciones, $X_{\pi,a,s,p}^{Opt}=1$ si al menos una sección de la asignatura optativa $a$ del nivel $c$ está programada en $(s,p)$, y $=0$ si ninguna sección está programada.

**C. Asignaturas Electivas / Plan Diferenciado**:

- Inicio de secuencia: $Start_{a,\pi,s,p}^{Off} = X_{a,\pi,s,p}^{Off} \quad \forall(a,\pi)\in\Omega^{Off},\forall s\in S,\forall p=p_1$
- Para períodos posteriores: $Start_{a,\pi,s,p}^{Off}\ge X_{a,\pi,s,p}^{Off}-X_{a,\pi,s,p^-}^{Off}$; $Start_{a,\pi,s,p}^{Off}\le X_{a,\pi,s,p}^{Off}$; $Start_{a,\pi,s,p}^{Off}\le 1-X_{a,\pi,s,p^-}^{Off}$ $\quad \forall(a,\pi)\in\Omega^{Off},\forall s\in S,\forall p\in P^{Clases}\setminus\{p_1\}$
- Continuidad mínima: $$\sum_{q=p}^{p+MinRun_{a,\pi}^{Off}-1} X_{a,\pi,s,q}^{Off} + \varsigma_{a,\pi,s,p}^{Off,Min} \ge MinRun_{a,\pi}^{Off}\cdot Start_{a,\pi,s,p}^{Off}$$ $\forall(a,\pi)\in\Omega^{Off},\forall s\in S,\forall p: (p,\ldots,p+MinRun_{a,\pi}^{Off}-1)\subseteq P^{Clases}$
- Continuidad máxima: para cada día $s$ y cada ventana deslizante de longitud $MaxRun_{a,\pi}^{Off}+1$: $$\sum_{q=p}^{p+MaxRun_{a,\pi}^{Off}} X_{a,\pi,s,q}^{Off} \le MaxRun_{a,\pi}^{Off} + \varsigma_{a,\pi,s,p}^{Off,Max}$$ $\forall(a,\pi)\in\Omega^{Off},\forall s\in S,\forall p: (p,\ldots,p+MaxRun_{a,\pi}^{Off})\subseteq P^{Clases}$
- Vinculación de $X^{Off}$ con las variables de asignación de ofertas electivas y diferenciadas:

  *Para ofertas electivas*: $$X_{a,\pi,s,p}^{Off} \le \sum_{d\in D}\sum_{g\in G_{a,\pi}^{Elect}} x_{d,a,\pi,g,s,p}^{Elect} \qquad \sum_{d\in D}\sum_{g\in G_{a,\pi}^{Elect}} x_{d,a,\pi,g,s,p}^{Elect} \le |G_{a,\pi}^{Elect}|\cdot X_{a,\pi,s,p}^{Off}$$ $\forall(a,\pi)\in\Omega^{Elect,Off},\forall s\in S,\forall p\in P^{Clases}$

  *Para ofertas diferenciadas*: $$X_{a,\pi,s,p}^{Off} \le \sum_{d\in D}\sum_{g\in G_{a,\pi}^{Dif}} x_{d,a,\pi,g,s,p}^{Dif} \qquad \sum_{d\in D}\sum_{g\in G_{a,\pi}^{Dif}} x_{d,a,\pi,g,s,p}^{Dif} \le |G_{a,\pi}^{Dif}|\cdot X_{a,\pi,s,p}^{Off}$$ $\forall(a,\pi)\in\Omega^{Dif,Off},\forall s\in S,\forall p\in P^{Clases}$

  Con estas restricciones, $X_{a,\pi,s,p}^{Off}=1$ si al menos una sección de la oferta electiva o diferenciada $(a,\pi)$ está programada en $(s,p)$, y $=0$ si ninguna sección está programada.

**E. Penalización en la función objetivo**:

$$
\begin{aligned}
FO \leftarrow FO + \; & \left[\lambda_{run}^{Reg,Min}\cdot\left(\sum_{(c,r)\in R^{Med}}\sum_{a\in A^{Reg}}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{c,r,a,s,p}^{Reg,Min}\right)\right] + \left[\lambda_{run}^{Reg,Max}\cdot\left(\sum_{(c,r)\in R^{Med}}\sum_{a\in A^{Reg}}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{c,r,a,s,p}^{Reg,Max}\right)\right] \\
+\; & \left[\lambda_{run}^{Opt,Min}\cdot\left(\sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{\pi,a,s,p}^{Opt,Min}\right)\right] + \left[\lambda_{run}^{Opt,Max}\cdot\left(\sum_{\pi\in\Pi^{Opt}}\sum_{a\in A^{Opt}}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{\pi,a,s,p}^{Opt,Max}\right)\right] \\
+\; & \left[\lambda_{run}^{Off,Min}\cdot\left(\sum_{(a,\pi)\in\Omega^{Off}}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{a,\pi,s,p}^{Off,Min}\right)\right] + \left[\lambda_{run}^{Off,Max}\cdot\left(\sum_{(a,\pi)\in\Omega^{Off}}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{a,\pi,s,p}^{Off,Max}\right)\right]
\end{aligned}
$$

De forma genérica: $\sum \lambda^{run}\cdot\varsigma$

*Notas y observaciones*:
- La forma de ventanas deslizantes se usa para controlar secuencias de bloques. En continuidad máxima, impide secuencias mayores que $MaxRun$. En continuidad mínima, se utilizan variables $Start$ para detectar el inicio de una secuencia y exigir que, cuando una secuencia comienza, alcance al menos $MinRun$ bloques, salvo que se active una holgura penalizada.
- Si se busca que una asignatura se dicte exactamente en bloques dobles, se puede definir $MinRun=2$ y $MaxRun=2$ para esa asignatura. En ese caso, la formulación obliga preferentemente a que cada secuencia iniciada tenga al menos dos bloques y penaliza secuencias superiores a dos bloques.
- Puede aplicarse la política solo a asignaturas específicas fijando el parámetro $MaxRun$ para ellas y dejando un valor alto en el resto (o sin ventanas).
- Esta restricción es compatible con RLE.11 (unicidad de docente), RLE.01/RLE.02 (no solapamiento), RCP.01/RCP.02 (cargas semanales exactas), RLE.05 (dominio de períodos), RLD.03 (colación docente) y RLD.04/RLD.06 (recreos docentes).
- Calibración de $\lambda_{run}$: se sugiere iniciar con un valor moderado (por ejemplo, equivalente a 8–15 minutos por violación de ventana de 45 min), y ajustar en iteraciones siguientes según el impacto observado en la FO y la distribución resultante.
- Las variables $X$ deben conservar los índices necesarios para identificar la unidad curricular sobre la cual se evalúa la continuidad. En asignaturas regulares, la continuidad se evalúa por curso-paralelo y asignatura $(c,r,a)$; en optativas, por nivel y asignatura $(c,a)$; y en electivas/diferenciadas, por oferta $(a,\pi)$. Las variables $X$ no deben omitir índices de sección $g$ al vincularse con las variables $x$, ni deben usar variables $x$ agregadas que no estén definidas en el modelo.

---

**RPE.05 — Preferencia por bloques no lectivos docentes de duración mínima de 90 minutos** · Tipo: Blanda (Penalización)

*Descripción*: Penaliza la asignación de secuencias de tiempo no lectivo docente cuya duración acumulada sea inferior a 90 minutos. Se incorpora como restricción blanda porque el texto normativo (art. 9 inciso 7 del DFL N°1/1997 de Educación) señala que se debe *procurar* que los bloques de horas no lectivas no sean inferiores a 90 minutos: el incumplimiento no elimina la factibilidad del horario, pero sí genera penalización.

*Variables*: $n_{d,s,p}\in\{0,1\}$ (tiempo no lectivo asignado); $StartNL_{d,s,p}\in\{0,1\}$ (inicio de secuencia no lectiva); $\varsigma_{d,s,p}^{NL90}\ge 0$ (holgura de minutos faltantes para alcanzar $MinNL=90$).

*Formulación algebraica*:

1. Detección del inicio de una secuencia no lectiva: para el primer período de clase del día, $StartNL_{d,s,p}=n_{d,s,p}$ (cuando $p^{-Cl}=\emptyset$); para los demás, $StartNL_{d,s,p}\ge n_{d,s,p}-n_{d,s,p^{-Cl}}$, $StartNL_{d,s,p}\le n_{d,s,p}$, $StartNL_{d,s,p}\le 1-n_{d,s,p^{-Cl}}$ (cuando $p^{-Cl}\ne\emptyset$).
2. Penalización por secuencia no lectiva inferior a 90 minutos: $\sum_{q\in H_p^{NL90}} \delta_q\cdot n_{d,s,q} + \varsigma_{d,s,p}^{NL90} \ge MinNL\cdot StartNL_{d,s,p} \quad \forall d\in D,\forall s\in S,\forall p\in P^{Clases}$
3. Penalización en la función objetivo: $FO \leftarrow FO + \lambda_{NL90}\cdot\sum_{d\in D}\sum_{s\in S}\sum_{p\in P^{Clases}} \varsigma_{d,s,p}^{NL90}$

*Notas y observaciones*:
- No modifica la carga semanal no lectiva total del docente ni reemplaza RLD.01/RLD.02; $n_{d,s,p}$ sigue computando tiempo no lectivo dentro de $J_d^{FxDoc}$, mientras RPE.05 solo induce, mediante penalización, que dicho tiempo se agrupe preferentemente en secuencias de al menos 90 minutos.
- Compatible con RLE.10 (una sola actividad por período) y RLE.05 (dominio de $n_{d,s,p}$).
- La calibración de $\lambda_{NL90}$ debe ser moderada: si es demasiado alto, el solver podría extender innecesariamente la permanencia física del docente solo para agrupar tiempo no lectivo; si es demasiado bajo, la preferencia de 90 minutos no tendrá efecto práctico.

---

> **Nota técnica: Redundancias de implementación.** En este modelo, algunas restricciones se mantienen de forma explícita aunque puedan ser redundantes si las variables se crean solo sobre dominios válidos. Cumplen tres funciones: documentan reglas de dominio, sirven como validación defensiva de datos de entrada, y pueden fortalecer la propagación del solver. Para efectos de implementación, deben clasificarse como redundancias de implementación. El equipo programador podrá omitirlas cuando el dominio de creación de variables ya garantice la misma condición lógica, siempre que dicha omisión no altere el conjunto factible.


---

## Índice de notación de restricciones (referencia rápida)

| Familia | Rango | Tipo |
|---|---|---|
| RLE (Restricciones Lógicas Esenciales) | RLE.01 – RLE.11 | Dura |
| RCP (Currículum y Plan de Estudios) | RCP.01 – RCP.05 | Dura |
| RJE (Jornada Escolar y organización diaria) | RJE.01 – RJE.03 | Dura |
| RLD (Normativa laboral docente) | RLD.01 – RLD.07 | Dura |
| RPE (Políticas del establecimiento) | RPE.01 – RPE.05 | Blanda |

**Total**: 26 restricciones duras + 5 restricciones blandas = 31 familias de restricciones.

---

## 6. Supuestos considerados en el modelamiento

- La cantidad de paralelos por curso es una preferencia o decisión que toma la administración del colegio de manera exógena.
- Dotación docente es suficiente para las necesidades de dictación de clases en cada ciclo, nivel-curso, sus paralelos y/o secciones.
- Campus único.
- Ausencia de restricciones de capacidad y/o uso exclusivo de salas de clases, **para efectos de definir cantidad de secciones**.
- El calendario semanal estándar (5 días). La estructura con el inicio y término de cada bloque o período; número de recreos y política de colación estudiantil, es la misma para todos los días de la semana.
- Las horas de libre disposición se cubren exclusivamente aumentando la carga de una o varias asignaturas oficiales por sobre sus mínimos (sin modelar ACLE como asignatura separada).
- No se aborda en el modelamiento incorporar en la resolución las limitaciones derivadas de la capacidad o cupos por sección, sala, taller. Las decisiones en este sentido se consideran exógenas y son tomadas previamente por la administración del establecimiento.
- No hay sistema de recreos diferenciados.

---

## Índice de notación de restricciones (referencia rápida)

| Familia | Rango | Tipo |
|---|---|---|
| RLE (Restricciones Lógicas Esenciales) | RLE.01 – RLE.11 | Dura |
| RCP (Currículum y Plan de Estudios) | RCP.01 – RCP.05 | Dura |
| RJE (Jornada Escolar y organización diaria) | RJE.01 – RJE.03 | Dura |
| RLD (Normativa laboral docente) | RLD.01 – RLD.07 | Dura |
| RPE (Políticas del establecimiento) | RPE.01 – RPE.05 | Blanda |

**Total**: 26 restricciones duras + 5 restricciones blandas = 31 familias de restricciones.

---

# Parte III — Planteamiento de la solución

> **Naturaleza de este documento**: es un espacio de trabajo iterativo. No busca resolver el problema de programación de horarios ni definir todavía una entrada/salida formal para un solver. El objetivo es razonar, desde la teoría de optimización combinatoria, **qué significa una solución factible e infactible** para este modelo, y **qué estrategias existen para construir una** (aunque sea de mala calidad respecto de la función objetivo). Se irá refinando en varias iteraciones.
>
> Referencias: [Parte II — Modelo matemático completo](#parte-ii--modelo-matemático-completo) (modelo completo) y [Parte II, §5.5 — Restricciones](#55-restricciones) (las 26 restricciones duras + 5 blandas, ya validadas).
>
> **Estado de esta iteración**: (3.2) clasificación Grupo A/B/C verificada exhaustivamente contra las ~46 variables de la Parte II (Modelo matemático completo) de este documento §5.3, sin omisiones; y (6.10–6.12) tres piezas nuevas — qué tan difícil es cada restricción según el grupo que toca, la definición formal del espacio de búsqueda, y cómo se codificaría una solución por prioridades para que SBOA la busque sin tocar directamente las variables del modelo.

## Contenido

1. [Qué estamos planteando (y qué no)](#1-qué-estamos-planteando-y-qué-no)
2. [Clasificación teórica del problema](#2-clasificación-teórica-del-problema)
3. [¿Qué significa "factible" aquí?](#3-qué-significa-factible-aquí)
4. [¿Qué significa "infactible" aquí? — tipos de infactibilidad](#4-qué-significa-infactible-aquí--tipos-de-infactibilidad)
5. [Descomposición natural del problema](#5-descomposición-natural-del-problema)
6. [Cómo se podría construir una solución factible — mecánica concreta](#6-cómo-se-podría-construir-una-solución-factible--mecánica-concreta)
7. [Relación con el framework de metaheurísticas ya existente en el repositorio](#7-relación-con-el-framework-de-metaheurísticas-ya-existente-en-el-repositorio)
8. [Preguntas abiertas para la próxima iteración](#8-preguntas-abiertas-para-la-próxima-iteración)

---

## 1. Qué estamos planteando (y qué no)

- **No** estamos definiendo todavía el formato de datos de entrada (instancia concreta: cuántos docentes, cuántos cursos-paralelos, qué agrupamientos existen, etc.) ni el formato de salida (la grilla resultante).
- **No** estamos implementando ni corriendo un solver.
- **Sí** estamos discutiendo, a nivel conceptual/teórico:
  - Qué tipo de problema combinatorio es este (para saber qué familia de técnicas aplica).
  - Qué condiciones deben cumplirse para que exista *al menos una* solución factible (independientemente de qué tan buena sea respecto a la función objetivo).
  - Cómo se vería, en términos generales, un procedimiento (constructivo o de búsqueda) capaz de llegar a una solución factible.
  - Qué patrones de fallo llevan a la infactibilidad, para poder reconocerlos.

La idea es que este documento sirva de "mapa mental" antes de comprometernos a una arquitectura de solver concreta.

## 2. Clasificación teórica del problema

El modelo (ver la Parte II (Modelo matemático completo) de este documento sección 5) es una instancia de lo que la literatura llama **School Timetabling Problem (STP)** — específicamente un caso curricular-based course timetabling con:

- **Variables de decisión mixtas**: binarias de asignación temporal ($x, x^{Opt}, x^{Elect}, x^{Dif}$), binarias de asignación docente de nivel superior ($z$), y variables enteras acumuladoras derivadas ($Span$, $T_d^L$, etc.).
- **Función objetivo**: minimizar permanencia física semanal — un objetivo de *compactación de horario*, no de cobertura ni de costo. Esto lo acerca más a los problemas de "gap minimization" / "idle time minimization" en programación de horarios docentes que a los clásicos de cobertura de currícula.
- **Restricciones**: 26 familias duras + 5 blandas, que combinan:
  - Restricciones de **no solapamiento** (RLE.01, RLE.02, RLE.10) → estructuralmente equivalentes a restricciones de **coloreo de grafos** (cada docente y cada curso-paralelo son "vértices" que no pueden compartir el mismo "color" —bloque— para actividades en conflicto).
  - Restricciones de **cobertura exacta de carga** (RCP.01, RCP.02) → estructuralmente equivalentes a un problema de **transporte/asignación con demanda exacta** (cada asignatura-sección debe recibir *exactamente* $L$ minutos, ni más ni menos).
  - Restricciones de **simultaneidad forzada** (RCP.03, RCP.04, RCP.05) → agregan una capa de **acoplamiento entre bloques** (varios "colores" deben coincidir forzosamente entre sí).
  - Restricciones de **capacidad de recursos con topes normativos** (RLD.01, RLD.02, RLD.05, RLD.06) → estructuralmente similares a restricciones de **bin-packing** (la "jornada" del docente es el contenedor; lectivo + no lectivo + recreo deben caber dentro, con proporciones máximas).
  - Restricciones de **continuidad temporal** (RLD.03, RLD.07, RPE.04, RPE.05) → equivalentes a restricciones de **ventanas deslizantes / patrones de secuencia** sobre una línea de tiempo discreta.

En conjunto, esto es un problema de **satisfacción de restricciones (CSP) con función objetivo superpuesta**, de la familia NP-Hard (como ya indica el propio la Parte II (Modelo matemático completo) de este documento, sección 2). La literatura de timetabling (ej. la serie de competencias *International Timetabling Competition*, ITC-2007/2011) trata problemas de esta misma naturaleza y ofrece un consenso práctico relevante: **casi nunca se resuelve como un único modelo monolítico de punta a punta**; se descompone.

## 3. ¿Qué significa "factible" aquí?

### 3.1 Definición formal

Una solución es factible si existe una asignación completa de **todas** las variables de decisión del modelo que satisface **simultáneamente** las 26 familias de restricciones duras (RLE + RCP + RJE + RLD), para todo docente, curso-paralelo, asignatura, agrupamiento, sección, día y período del dominio de la instancia. Las 5 restricciones blandas (RPE) **no** afectan la factibilidad — solo penalizan la función objetivo una vez que ya existe una solución factible.

Dicho de otro modo: factibilidad = "¿existe al menos una grilla horaria completa que no viole ninguna regla dura?" — sin preguntarnos todavía si esa grilla es buena, compacta o eficiente.

Pero esta definición, tal como está, sugiere que "buscar una solución factible" significa buscar sobre **todas** las variables del modelo — y esa lectura es engañosa. No todas las variables listadas en la sección 5.3 de la Parte II (Modelo matemático completo) de este documento representan una decisión libre real. Para construir algo, primero hay que saber **dónde vive la combinatoria de verdad**.

### 3.2 Clasificación de variables por grado de libertad real

Revisando cada variable del modelo y cómo queda atada por las restricciones que la involucran, se distinguen tres grupos:

**Grupo A — Variables de decisión "duras" (la combinatoria real, requieren búsqueda)**

| Variable | Rol | Por qué es genuinamente libre |
|---|---|---|
| $z_{d,c,r,a}^{Reg}, z_{d,\pi,a,g}^{Opt}, z_{d,a,\pi,g}^{Elect}, z_{d,a,\pi,g}^{Dif}$ | Nivel 1 — quién dicta qué | RLE.07/08/11 acotan el conjunto de docentes elegibles, pero dentro de ese conjunto la elección es libre; no hay una fórmula que la determine. |
| $x_{d,c,r,a,s,p}$ (asignaturas **regulares**) | Nivel 2 — cuándo se dicta | No existe una capa intermedia que la fuerce: para cada bloque semanal exigido por $L_{c,r,a}^{Reg}$, hay que elegir libremente en qué $(s,p)$ va, sujeto solo a no-conflicto. |
| $U_{\pi,s,p}^{Opt}, U_{k,s,p}^{Elect}, U_{k,s,p}^{Dif}$ (franjas de simultaneidad) | Nivel 2 — cuándo ocurre la franja simultánea | Es la variable "maestra" real para optativas/electivas/diferenciadas (ver 3.3). |

**Grupo B — Variables con libertad acotada / bajo impacto combinatorio**

| Variable | Qué está forzado | Qué sigue siendo libre |
|---|---|---|
| $n_{d,s,p}$ (no lectivo) | Nada exige una cuota mínima de bloques no lectivos | Dónde, dentro de $P^{Clases}$ y sujeto a RLE.06/RLE.10, se ubican — solo importa para RPE.05 y para $Span$ |
| $B_{d,s,p}$ (recreo docente) | RLD.04(4) fuerza $B=1$ en recreos "intermedios" (con presencia antes **y** después) | En recreos no intermedios, $B$ es libre (0 o 1) — afecta el objetivo, no la factibilidad por sí solo |
| $Col_{d,s,p}^{Doc}$ (colación docente) | La **cantidad** (0 o 1 por día) la fuerza RLD.03 vía $ReqCol_{d,s}^{Doc}$ (derivado de las ventanas $W^{Doc}$) | El **período específico** dentro de $P^{Col-Doc}\cap$ ventana justificante, si hay más de una opción válida |
| $Col_{c,r,s,p}^{Est}$ (colación estudiantil) | La cantidad la fuerza $ReqCol_{c,r,s}^{Est}$ (dato exógeno, RJE.02) | El período específico dentro de $P^{Col-Est}$ |

**Grupo C — Variables 100% derivadas (cero grados de libertad; se calculan, no se buscan)**

Todas estas quedan **unívocamente determinadas** por ecuaciones/definiciones del modelo una vez fijos los Grupos A y B. Esta lista se verificó exhaustivamente contra **todas** las variables de 5.3.1–5.3.9 de la Parte II (Modelo matemático completo) de este documento (~46 en total, contando cada variante Reg/Opt/Elect/Dif por separado) — ninguna variable del modelo queda fuera de A, B o C:

- $v_{d,s,p}, u_{c,r,s,p}$ — definidas por igualdad a partir de $x$ (RLE.03, RLE.04).
- $Y_{d,s,p}$ — es el máximo lógico de $v, B, n, Col^{Doc}$ (RLE.09).
- $f_{d,s,p}, \ell_{d,s,p}, ActDay_{d,s}, Pre_{d,s,p}, Post_{d,s,p}, Huec_{d,s,p}$ — funciones de $Y$ (RLD.07).
- $Span_{d,s}$ — fórmula cerrada sobre $f, \ell, \tau^{ini}, \tau^{fin}$.
- $Perm_d^{Fis}$ — suma de $Span_{d,s}$ sobre $s \in S$ (5.3.1). Es, de hecho, $FO_{base}$ en sí misma: el término principal de la función objetivo tampoco es una variable de decisión, es la derivada final de toda la cadena.
- $x_{d,\pi,a,g,s,p}^{Opt}, x_{d,a,\pi,g,s,p}^{Elect}, x_{d,a,\pi,g,s,p}^{Dif}$ (5.3.2) — a diferencia de $x^{Reg}$, **no** son Grupo A. Quedan completamente determinadas al fijar $z$ (Nivel 1, Grupo A) y $U^{Opt}/U^{Elect}/U^{Dif}$ (Nivel 2, Grupo A): valen 1 para el docente ya seleccionado en el bloque $(s,p)$ activado por $U$, y 0 en el resto — ver 3.3, que ya describe esta mecánica pero no las nombraba explícitamente aquí.
- $T_d^L, T_d^{NL}, T_d^R, T_d^{Col}, J_d^{FxDoc}, TMin_d^R$ — sumas de $v, n, B, Col^{Doc}$.
- $TO_{d,s}$ — $Span_{d,s} - \sum_p \delta_p \cdot Y_{d,s,p}$ (5.3.9): minutos de hueco total en el día, fórmula cerrada sobre variables ya derivadas.
- $\Gamma^{Reg}, \Gamma^{Opt}, \Gamma^{Off}, X^{Reg}, X^{Opt}, X^{Off}, StartNL$ — *flags* derivados de $x$/$U$ para RPE.03/04/05.
- $\varsigma^{(*)}$ (todas las holguras) — siempre toman su valor óptimo $\max(0, \text{requisito} - \text{real})$; nunca hace falta "buscarlas", basta calcularlas una vez conocido el resto.
- $ReqCol_{d,s}^{Doc}$ — se activa únicamente si existe, en $v,n,B$ ya fijos, una ventana continua de trabajo $\ge\Theta$ (RLD.03) — cero libertad, es una condición lógica sobre lo ya decidido.
- $NeedCol_{d,s,p,q}^{Doc}$ — derivada de $v,n,B,Col^{Doc}$ sobre las ventanas $W^{Doc}$.

### 3.3 Un refinamiento importante: en optativas/electivas/diferenciadas, la variable libre real es $U$, no $x$

RCP.03(2) exige $\sum_{d} x_{d,\pi,a,g,s,p}^{Opt} = U_{\pi,s,p}^{Opt}$ para **cada** sección abierta del agrupamiento $\pi$. Leído como regla de construcción (no solo como ecuación de verificación), esto dice: **no se elige cada $x^{Opt}$ por separado** — se elige **una sola vez, por franja**, el bloque $(s,p)$ en que ocurre la optativa de ese agrupamiento (activando $U$), y automáticamente, dado que el docente de cada sección ya quedó fijo en el Nivel 1 ($z$), todas las $x^{Opt}$ de esa franja quedan determinadas (valen 1 en ese $(s,p)$ para el docente correspondiente, 0 en el resto). Lo mismo aplica a $U_{k,s,p}^{Elect}$ y $U_{k,s,p}^{Dif}$ vía RCP.04/RCP.05.

Esto **reduce drásticamente** la dimensión real del espacio de búsqueda para esas tres modalidades: en vez de decidir la ubicación de *cada sección* de cada optativa/electiva/diferenciada por separado, solo hay que decidir la ubicación de **una franja por agrupamiento/grupo de simultaneidad** ($|\Pi^{Opt}| + |K^{Elect}| + |K^{Dif}|$ decisiones "maestras" en vez de $\sum |G|$ decisiones individuales).

### 3.4 Consecuencia práctica: dónde vive la combinatoria real

Reformulando la factibilidad con esta clasificación: el verdadero **problema de búsqueda** consiste en encontrar una asignación para

$$\{z\} \;\cup\; \{x_{d,c,r,a,s,p} : \text{asignaturas regulares}\} \;\cup\; \{U_{\pi,s,p}^{Opt}, U_{k,s,p}^{Elect}, U_{k,s,p}^{Dif}\} \;\cup\; \{n, B, Col^{Doc}, Col^{Est}\}$$

que satisfaga las restricciones que involucran *solo* a estas variables (RLE.01/02/05/06/07/08/10/11, RCP.01/02/03/04/05, RJE.01/02/03, RLD.01/02/03/06). Todo lo demás (Grupo C) se **calcula**, no se busca — y por tanto nunca puede ser la causa de una infactibilidad si el Grupo A+B ya es consistente entre sí (es la garantía que dan las restricciones "definicionales": una vez fijado el input, tienen solución única).

Las únicas restricciones duras que "miran" variables derivadas del Grupo C sin volver a restringir el Grupo A+B directamente son RLD.01, RLD.02, RLD.05, RLD.06 (topes de jornada, proporción lectiva, tope diario, recreo mínimo) — estas actúan como **restricciones de verificación tardía**: solo se pueden comprobar después de fijar todo el Grupo A+B para un docente, pero si fallan, la causa siempre es rastreable a una decisión concreta del Grupo A+B (demasiadas horas asignadas a ese docente, mala distribución de $n$/$B$, etc.), lo que habilita reparación dirigida en vez de reconstrucción desde cero (ver 6.6).

### 3.5 Nota sobre redundancias de implementación

Vale la pena recordar (de la Parte II (Modelo matemático completo) de este documento) que varias restricciones son **redundancias de implementación** (RLE.05, partes de RLE.06, RJE.03) — no amplían ni restringen el conjunto factible si las variables se crean correctamente sobre sus dominios válidos desde el inicio. Si el generador de instancias/variables respeta los dominios ($x$ solo en $P^{Clases}$, $B$ solo en $P^{Recr}$, etc.), esas restricciones "desaparecen" de la búsqueda de factibilidad porque quedan satisfechas por construcción — un constructor bien diseñado nunca necesita "verificarlas", solo evitar generar variables fuera de dominio.

## 4. ¿Qué significa "infactible" aquí? — tipos de infactibilidad

Conviene distinguir **dos causas muy distintas** de infactibilidad, porque requieren diagnósticos y respuestas diferentes:

### 4.1 Infactibilidad estructural / de datos (la instancia en sí no tiene solución)

Ocurre quiéralo o no el algoritmo — es una propiedad de los datos de entrada, no del método de búsqueda. Ejemplos concretos derivables directamente de las restricciones:

- **Déficit agregado de horas-docente**: si la suma de $L_{c,r,a}^{Reg}$ (+ optativas + electivas + diferenciadas) excede la capacidad total lectiva disponible entre todos los docentes habilitados, considerando el tope $\psi=0.65$ de RLD.02 y $JMax^{Contr}=2640$ min de RLD.01, **no existe** asignación factible, sin importar cómo se ordenen los bloques. Esto es chequeable **antes** de intentar construir cualquier horario, mediante una verificación tipo *flujo máximo / cobertura de demanda* (análoga a un chequeo de factibilidad de un problema de transporte).
- **Déficit de habilitación por asignatura**: si una asignatura $a$ en un nivel $c$ no tiene ningún docente con $Q_{d,a,c}=1$ y disponibilidad suficiente, RLE.07 es imposible de satisfacer.
- **Sobre-restricción temporal**: si $|P^{Clases}|$ (bloques disponibles por día) es insuficiente para alojar la carga total exacta de un curso-paralelo respetando $MaxDay_c^{\rho_c}$ (RJE.01) y la carga semanal total $L_{c,r}^{Tot}$ (RCP.02), no hay forma de "encajar" el currículum en la semana.
- **Incompatibilidad de agrupamientos simultáneos**: si dos grupos de simultaneidad ($k\in K^{Elect}$ o $K^{Dif}$) comparten un curso-paralelo pero exigen bloques distintos con solapamiento imposible de evitar (dado el resto de la carga), RCP.04/RCP.05 puede ser insatisfacible.
- **Disponibilidad docente demasiado angosta**: si $Disp_{d,s,p}$ dado deja a un docente con menos ventanas horarias que las necesarias para cubrir su carga asignada + colación + recreo mínimo, RLE.06/RLD.03/RLD.06 pueden entrar en conflicto entre sí para ese docente específico.

Este tipo de infactibilidad se detecta con **chequeos de factibilidad necesarios (no suficientes)** aplicados *antes* de construir la grilla — son condiciones tipo "necessary conditions" de la teoría de scheduling (análogas a las condiciones de factibilidad de Hall en matching bipartito, o a las cotas de un *cutting-stock/bin-packing*). Pasarlos no garantiza que exista solución, pero fallarlos **prueba** que no existe.

### 4.2 Infactibilidad algorítmica (la instancia sí tiene solución, pero el método no la encuentra)

Ocurre cuando existe al menos una asignación factible, pero:

- Una heurística constructiva **golosa** (greedy) toma una decisión temprana subóptima que "atrapa" el resto del proceso en un callejón sin salida (ej.: asigna un bloque a una asignatura de baja restricción primero, dejando sin espacio a una asignatura de alta restricción que solo cabía ahí).
- Un solver exacto se detiene por límite de tiempo/nodos antes de encontrar la solución que sí existe (infactibilidad "aparente", no real).
- Una metaheurística de reparación no logra converger a una región factible del espacio de búsqueda (común cuando el espacio factible es una porción muy pequeña y "delgada" del espacio total — que es justamente el caso típico en timetabling con muchas restricciones de igualdad exacta, como RCP.01/RCP.02).

Este segundo tipo es el que más le importa a un solver metaheurístico como el de este repositorio: **el objetivo del "constructor" no es solo evitar la infactibilidad de datos, sino evitar quedar atrapado en infactibilidad algorítmica** eligiendo un buen orden/estrategia de construcción.

## 5. Descomposición natural del problema

Mirando la Sección 5.3.3 del modelo (variables $z$ de selección docente) versus la 5.3.2 (variables $x$ de asignación horaria), el propio modelo **ya sugiere una descomposición en dos niveles**, que la clasificación de la sección 3.2 permite ahora precisar en tres capas:

```
Nivel 1 — "¿QUIÉN dicta QUÉ?"      Nivel 2 — "¿CUÁNDO se dicta?"          Nivel 2.5 — "¿Qué más hace el
   (Grupo A: variables z)             (Grupo A: x regulares, U               docente mientras tanto?"
   ────────────────────────           franjas simultáneas)                  (Grupo B: n, B, Col^Doc/Est)
   Asignación docente ↔                ────────────────────────             ────────────────────────
   asignatura/sección/oferta           Ubicación temporal —                 Tiempo no lectivo, recreo y
   (RLE.07, RLE.08, RLE.11)            el núcleo NP-Hard                    colación docente/estudiantil
                                       (RLE.01/02/05/06, RJE.01-03,          (RLD.03/04/06, RJE.02, RLE.10)
                                       RCP.03-05)

                                              ↓ todo lo anterior determina ↓

                                     Nivel 3 — Grupo C: variables 100% derivadas
                                     (Y, v, u, f, ℓ, Span, Huec, T_d^L, T_d^R, J_d^FxDoc, Γ, X, ς, ...)
                                     — se calculan mecánicamente, no se buscan.
```

Esta separación es consistente con cómo la literatura de timetabling universitario resuelve el problema en la práctica (ej. *Curriculum-Based Course Timetabling*, ITC-2007 Track 3): primero se resuelve un problema de **asignación/matching** (quién enseña qué — más parecido a un problema de transporte/asignación bipartita, polinomial y "fácil"), y luego, con esa asignación fija, se resuelve el problema de **timetabling puro** (cuándo — la parte genuinamente NP-Hard, con solapamientos y simultaneidad). El Nivel 2.5 y el Nivel 3 son, en la práctica, mucho más baratos computacionalmente que el Nivel 2 — el esfuerzo de diseño debería concentrarse ahí.

## 6. Cómo se podría construir una solución factible — mecánica concreta

### 6.1 El grafo de conflicto del Nivel 2 (formalización precisa)

Para razonar constructivamente sobre el Nivel 2 conviene formalizarlo como un problema de **coloreo de grafos con nodos de demanda múltiple**:

- **Nodos**: uno por cada unidad curricular a ubicar en el tiempo.
  - Un nodo *regular* por cada $(c,r,a)$ con $a\in A^{Reg}$ y $L_{c,r,a}^{Reg}>0$, que exige colorear $L_{c,r,a}^{Reg}/\mathcal{t}$ períodos (no solo uno), ya con su docente fijado desde el Nivel 1 ($z_{d,c,r,a}^{Reg}=1$).
  - Un nodo *meta-franja* por cada agrupamiento optativo activo $\pi\in\Pi^{Opt}$, que exige colorear $L_\pi^{Opt}/\mathcal{t}$ períodos (representa a **todas** las secciones simultáneas de ese agrupamiento a la vez — ver 3.3).
  - Un nodo *meta-franja* por cada grupo de simultaneidad $k\in K^{Elect}$ y $k\in K^{Dif}$, análogamente.
- **Colores**: pares $(s,p)$ con $s\in S, p\in P^{Clases}$.
- **Aristas (conflictos que impiden compartir color)**:
  - Dos nodos comparten arista si comparten **docente** (mismo $d$ ya fijado por $z$ en ambos) — instancia directa de RLE.01.
  - Dos nodos comparten arista si comparten **curso-paralelo receptor** — un nodo regular $(c,r,a)$ conflictúa con un nodo meta-franja $\pi$/$k$ si $(c,r)$ pertenece al agrupamiento (vía $\zeta$), y dos meta-franjas conflictúan si comparten algún $(c,r)$ — instancia directa de RLE.02/RLE.04.
- **Restricción de patrón, no solo de color**: cada nodo no recibe un color sino un **conjunto** de colores (tantos como bloques exija su carga), y ese conjunto debe respetar $MaxDay_c^{\rho_c}$ (tope diario, RJE.01) y la disponibilidad docente $Disp_{d,s,p}$ (RLE.06). Agrupar esos colores en secuencias consecutivas "bonitas" (RPE.04, $MinRun$/$MaxRun$) y distribuirlas en varios días (RPE.03, $ReqDays$) son preferencias **blandas** — para la mera factibilidad basta con colocarlos sin conflicto y sin exceder los topes duros; el patrón se afina después, en la fase de mejora.
- Los bloques de **recreo estudiantil** ($P^{Recr}$) y **colación estudiantil** ($P^{Col-Est}$) no participan de este grafo: ocurren en subconjuntos de períodos disjuntos de $P^{Clases}$ (RLE.05), por lo que no compiten por los mismos "colores".

### 6.2 Chequeo de factibilidad necesaria (pre-vuelo)

Antes de construir nada: verificar las condiciones agregadas de la sección 4.1 (capacidad docente agregada, habilitación por asignatura, topes diarios vs. carga total, ventanas de disponibilidad). Es barato computacionalmente (recorridos lineales/sumas) y permite descartar instancias sin solución **antes** de gastar esfuerzo en construir una grilla.

### 6.3 Nivel 1 — Asignación docente como problema de asignación/transporte

El problema "¿quién dicta qué?" con las restricciones RLE.07 (habilitación), RLE.08 (jefatura → Orientación) y RLE.11 (unicidad) es estructuralmente un **problema de asignación generalizada** (generalized assignment problem, GAP) o de **flujo con costos** si se agrega como objetivo secundario equilibrar carga entre docentes. Es polinomial de resolver exactamente (o casi) con técnicas de flujo/matching, y no depende todavía de la dimensión temporal. Conviene resolverlo priorizando primero las asignaturas/ofertas con **menos** docentes habilitados (las más restringidas), dejando para el final las que cualquier docente disponible podría dictar.

### 6.4 Nivel 2 — Construcción tipo coloreo con grado de saturación (Dsatur)

Con $z$ fija y el grafo de conflicto de 6.1 ya construido, se ordenan y colocan los nodos siguiendo el principio de **grado de saturación** (Dsatur, adaptado de la literatura de exam timetabling):

1. **Primero, los nodos meta-franja** (optativas/electivas/diferenciadas): tienen más aristas (bloquean varios cursos-paralelos a la vez) y su disponibilidad conjunta —la intersección de $Disp_{d,s,p}$ de **todos** los docentes de las secciones simultáneas— suele ser más angosta. Colocarlos primero evita que una asignatura regular, ya ubicada, "robe" el único bloque en que una franja simultánea podía calzar.
2. **Luego, los nodos regulares**, ordenados por saturación descendente: primero los docentes con disponibilidad más angosta ($Disp$ restringida) o con más restricciones de continuidad exigente (RPE.04 con $MinRun$ alto), dejando para el final los bloques más "flexibles" (docentes con amplia disponibilidad, sin preferencias de continuidad fuertes).
3. Cada color candidato para un nodo se descarta si viola una arista (docente u ocupación de curso-paralelo ya usada), si excede $MaxDay_c^{\rho_c}$ para ese curso-paralelo ese día (RJE.01), o si el período no está en $Disp_{d,s,p}$ del docente (RLE.06).
4. Si un nodo se queda sin colores válidos (no por infactibilidad de datos, sino porque las elecciones previas los agotaron): aplicar un **movimiento de reparación local** — el análogo en timetabling de una *Kempe chain move* del coloreo de grafos: intercambiar el color de dos bloques ya colocados que no conflictúan entre sí, para liberar un color válido para el nodo atascado, en vez de reiniciar la construcción completa.

### 6.5 Nivel 2.5 — Completar $n$, $B$, $Col^{Doc}$, $Col^{Est}$ (Grupo B)

Con $x/U$ ya fijas (y por tanto $v, u$ ya derivables), se completan las variables de Grupo B, que tienen mucho menos margen combinatorio:

1. Derivar $v_{d,s,p}$ y $u_{c,r,s,p}$ (Grupo C, RLE.03/04) a partir de la grilla ya construida.
2. Para cada docente $d$ y día $s$: identificar las ventanas continuas $W^{Doc}$ de actividad (usando $v$ ya fijo) y determinar $ReqCol_{d,s}^{Doc}$ (RLD.03) — si hay una ventana $\ge\Theta$, **debe** insertarse exactamente un bloque de $Col_{d,s,p}^{Doc}=1$ dentro de esa ventana y dentro de $P^{Col-Doc}$; si hay más de un período candidato, la elección concreta es libre (Grupo B) y solo afecta el objetivo (vía $Span$/$Huec$).
3. Determinar $B_{d,s,p}$: forzar $B=1$ en los recreos "intermedios" (bracketed por presencia antes y después, RLD.04); en el resto, decidir libremente (por defecto, dejarlo en 0 minimiza permanencia, salvo que abra opciones mejores más adelante).
4. Completar $n_{d,s,p}$ en los períodos de $P^{Clases}$ donde el docente no tiene clase, no tiene recreo ni colación asignada — o simplemente dejarlo en 0 (docente ausente, $Y=0$) si eso no es requerido por ninguna restricción. Aquí es donde interviene la preferencia blanda RPE.05 (bloques no lectivos de ≥90 min): no se optimiza en esta fase, solo se evita fragmentar innecesariamente.
5. Asignar $Col_{c,r,s,p}^{Est}$ para cada curso-paralelo con $ReqCol_{c,r,s}^{Est}=1$, en un período de $P^{Col-Est}$ que no esté ya ocupado curricularmente (coherente con $u_{c,r,s,p}=0$ ahí).

### 6.6 Verificación global y reparación dirigida

Solo **después** de fijar Grupo A + Grupo B es posible calcular completamente el Grupo C ($Y, Span, T_d^L, T_d^R, J_d^{FxDoc}$, etc.) y verificar las restricciones que dependen de agregados por docente: RLD.01 (jornada máxima), RLD.02 (proporción lectiva $\le\psi$), RLD.05 (tope diario) y RLD.06 (recreo mínimo semanal). Si alguna falla para un docente $d$ específico:

- La causa es **rastreable**: por ejemplo, RLD.02 falla si a $d$ se le asignó demasiado tiempo lectivo relativo a su jornada total — la reparación no requiere reconstruir toda la grilla, solo revisar las decisiones de Nivel 1 (¿se le asignaron más asignaturas de las convenientes a $d$?) o de Nivel 2.5 (¿se le asignó muy poco tiempo no lectivo/recreo, inflando la proporción lectiva?) para ese docente puntual.
- Esto es lo que hace manejable el problema en la práctica: aunque el espacio de búsqueda es enorme, **las restricciones "tardías" (RLD.01/02/05/06) son diagnosticables por docente individual**, lo que permite una reparación localizada en vez de un backtracking global.

### 6.7 Programación por restricciones (CP) como generador de factibilidad

Un solver de **Programación por Restricciones** (ej. CP-SAT de Google OR-Tools) está diseñado específicamente para problemas de este tipo — con muchas restricciones lógicas de igualdad/desigualdad y poca estructura lineal "suave". A diferencia de un MIP puro, un CP-SAT puede ser mucho más eficiente para responder *"¿existe una asignación factible?"* sin necesitar aún optimizar el objetivo, y sirve como excelente punto de partida ("warm start") para luego pasar a una metaheurística que optimice la función objetivo real (permanencia física) desde una solución ya factible. Además, el propio grafo de conflicto de 6.1 se traduce casi directamente a restricciones `AllDifferent`/`NoOverlap` nativas de CP-SAT, lo que simplificaría mucho una eventual implementación exacta de esta fase.

### 6.8 Metaheurística con reparación (construcción + mejora), coherente con el enfoque del repositorio

Dado que el framework de este repositorio está orientado a metaheurísticas (SBOA, población de soluciones, discretización/binarización), el patrón natural sería:

1. **Construcción**: generar una población inicial de soluciones mediante el procedimiento de 6.2–6.6 (no aleatoriamente puro — un horario aleatorio casi con certeza es infactible dado el altísimo número de restricciones de igualdad exacta).
2. **Reparación**: cada individuo de la metaheurística necesita un **operador de reparación** que, dado un vector de decisión parcialmente inconsistente, lo proyecte de vuelta a una región factible (análogo a lo que hace `discretization.py`/`repair()` en el dominio SCP actual del framework, pero mucho más elaborado, porque aquí "reparar" no es solo binarizar sino re-secuenciar bloques en el tiempo, idealmente reutilizando los movimientos de Kempe-chain de 6.4).
3. **Evaluación y mejora**: solo sobre soluciones ya factibles se evalúa la función objetivo real ($Perm^{Fis}$) y se aplican las preferencias blandas (RPE) para guiar la búsqueda hacia mejores óptimos.

### 6.9 Procedimiento consolidado (borrador, a discutir)

Uniendo todo lo anterior en una única secuencia:

1. **Precómputo**: calcular $\chi^{Elect}, \chi^{Dif}, \Omega^{Elect}, \Omega^{Dif}, \Omega^{Opt}$, dominios de secciones $G$, y validar consistencia de datos de entrada (ej. cargas iguales entre secciones optativas simultáneas).
2. **Chequeo de factibilidad necesaria agregada** (6.2). Si falla, reportar infactibilidad de datos antes de seguir.
3. **Nivel 1 — Asignación docente** ($z$, sección 6.3).
4. **Construcción del grafo de conflicto** (6.1) a partir de $z$ ya fijo.
5. **Nivel 2 — Coloreo con Dsatur**: meta-franjas primero, regulares después, con reparación local tipo Kempe-chain si un nodo se atasca (6.4).
6. **Nivel 2.5 — Completar Grupo B** ($n, B, Col^{Doc}, Col^{Est}$, sección 6.5).
7. **Derivar Grupo C completo** y **verificar RLD.01/02/05/06** por docente; reparar dirigidamente si alguno falla (6.6).
8. Si todo pasa: **solución factible obtenida** (calidad aún desconocida respecto al objetivo).
9. Solo entonces: aplicar mejora local/metaheurística contra $Perm^{Fis}$ y las 5 preferencias blandas (RPE).

### 6.10 Restricciones ↔ variables: cuatro niveles de dificultad real

El grupo al que pertenece una variable determina cuánto riesgo de infactibilidad carga cada restricción que la toca. Reclasificando las 31 restricciones de la Parte II (Modelo matemático completo) de este documento según esto:

**Nivel 1 — Tocan Grupo A directamente (el núcleo NP-Hard real).** Se resuelven *mientras* se construye la solución (matching + Dsatur, 6.3–6.4): RLE.01, RLE.02, RLE.10 (no-solapamiento), RLE.06, RLE.07 (dominio de $x$/$z$), RLE.11 (unicidad), RCP.01–05 (cobertura curricular exacta), RJE.01 (tope diario).

**Nivel 2 — Tocan Grupo B (fáciles, casi nunca rompen factibilidad global).** La cantidad ya viene forzada; solo falta elegir el período exacto dentro de una ventana angosta, en una pasada local posterior a fijar Grupo A (6.5): RLD.03, RLD.04, RJE.02.

**Nivel 3 — Puramente definicionales sobre Grupo C (nunca pueden fallar por sí solas).** Son igualdades que *definen* una variable derivada, o redundancias de implementación que se satisfacen automáticamente si el generador de variables respeta los dominios: RLE.03, RLE.04, RLE.09, RLE.05, RLD.07, RJE.03.

**Nivel 4 — Verificación tardía sobre Grupo C profundo (pueden fallar, pero son rastreables).** Solo se pueden comprobar después de derivar agregados (sumas de $v,n,B,Col$, o el $Span$ diario). Si fallan, la causa siempre es una decisión concreta de Grupo A+B para ese docente, lo que habilita reparación dirigida en vez de reconstrucción completa (6.6): RLD.01 (jornada máxima), RLD.02 (proporción lectiva 65 %), RLD.05 (tope diario), RLD.06 (recreo mínimo semanal).

Las **blandas (RPE.01–05)** quedan fuera de esta escala por completo: siempre se evalúan sobre Grupo C y nunca vuelven infactible una solución — solo penalizan su calidad en la FO.

Esto da un orden de prioridad concreto para el diseño del solver: Nivel 1 debe resolverse en la construcción misma (no se puede "penalizar y esperar"), Nivel 2 con una pasada local trivial, Nivel 3 no requiere nada, y Nivel 4 con una verificación + reparación acotada al final.

### 6.11 Definición formal del espacio de búsqueda

El espacio de búsqueda real es el producto cartesiano de los dominios de las variables de Grupo A (más el resto de Grupo B):

$$\text{Espacio} = Dom(z) \times Dom(x^{Reg}) \times Dom(U^{Opt}) \times Dom(U^{Elect}) \times Dom(U^{Dif}) \times Dom(n, B, Col)$$

Seis dominios que se multiplican entre sí, no se suman — de ahí el crecimiento combinatorio. Dentro de Grupo A, no todas las variables pesan igual:

- **$z$ (Nivel 1) — combinatoria pero tratable.** Es un problema de asignación generalizada (GAP) / flujo con costos (6.3), resoluble casi exactamente con algoritmos de matching. No es donde vive la dificultad real.
- **$x^{Reg}, U$ (Nivel 2) — el núcleo NP-Hard.** Cada nodo del grafo de conflicto (6.1) elige un *subconjunto* de colores entre los disponibles, y esos subconjuntos compiten entre sí (aristas) — esa interdependencia es lo que impide una solución polinomial garantizada.

El tamaño del espacio varía según dos factores **independientes**:

1. **Amplitud** — cuántas opciones válidas hay por decisión (docentes habilitados por asignatura, disponibilidad horaria $Disp_{d,s,p}$). Más amplitud = espacio más grande, pero también más margen para encontrar buenas soluciones.
2. **Acoplamiento** — cuánto se estorban las decisiones entre sí: cuántos nodos del grafo de conflicto comparten el mismo docente o curso-paralelo. Determina la densidad de aristas, no el tamaño bruto — un docente que concentra varias asignaturas distintas para varios cursos genera un vecindario denso a su alrededor (el punto de mayor grado de saturación, el primero que Dsatur tendría que colocar), independientemente de qué tan grande sea el colegio en total.

Tamaño de instancia y dificultad de instancia son, por lo tanto, ejes distintos: un colegio grande con bajo acoplamiento puede ser fácil de colorear; uno chico con alto acoplamiento puede ser difícil pese a su tamaño.

### 6.12 Codificación por prioridades: cómo entra SBOA concretamente

SBOA es una metaheurística de **población continua** — cada agente es un vector de números reales que se mueve según fases de exploración/explotación. Un vector de números no es un horario, así que no puede reemplazar directamente a matching+Dsatur; necesita un traductor.

**Por qué no sirve la binarización de 2 pasos que usamos en SCP/KP.** En esos dominios cada bit es prácticamente independiente (incluir o no un ítem/conjunto no rompe estructuralmente a los demás; la reparación es local y barata). Acá no: los bits de $x$ están fuertemente acoplados por RLE.01/02 (mismo docente, mismo curso) y por RCP.01–05 (cobertura exacta, no solo suficiente). Binarizar cada coordenada de forma independiente produciría, casi con certeza, decenas de choques simultáneos — no un desajuste reparable localmente.

**La alternativa: codificación indirecta por prioridades (decoder-based encoding).** En vez de que el vector de SBOA represente directamente las variables del modelo, cada número del vector se convierte en una **prioridad** para uno de los puntos donde matching o Dsatur tienen que elegir entre varias opciones igual de válidas para la factibilidad:

- En el matching (Nivel 1): cuando una unidad curricular tiene más de un docente habilitado, un número de preferencia por cada par (docente, unidad) le dice al matching cuál conviene más.
- En Dsatur (Nivel 2), dos puntos: (a) desempate de orden cuando dos nodos empatan en grado de saturación, y (b) — el más importante — **cuál color, entre los válidos, conviene más** para compactar el horario (Dsatur "de libro" toma cualquiera; a nosotros nos importa cuál).

El ciclo completo:

1. SBOA genera una población de vectores de prioridad.
2. Cada vector se decodifica: matching (6.3) + Dsatur con esas prioridades (6.4) → una grilla **siempre factible** (la factibilidad la garantiza el constructor, no SBOA).
3. Se deriva Grupo C completo a partir de la grilla.
4. Se evalúa la FO real (una sola, la de 3.1/5.4 — nunca una "FO alternativa") → fitness del agente.
5. SBOA mueve su población según ese fitness (exploración/explotación propia del algoritmo).
6. Se repite desde 1.

Esto formaliza y concreta lo ya apuntado en la sección 7: el *encoding* natural no es "un bit por variable del modelo" sino uno centrado en las decisiones de Grupo A, con Grupo B y C derivándose en el propio operador de evaluación. El "dominio" nuevo del framework (`DomainManager`) implementaría exactamente este decodificador — SBOA en sí no cambia nada de su funcionamiento interno, solo cambia qué representa cada número de su vector.

## 7. Relación con el framework de metaheurísticas ya existente en el repositorio

El framework actual (`src/solver/universal_solver.py`, `metaheuristic_adapter.py`, `domain_managers/`) fue diseñado originalmente para dominios donde una solución es un vector (continuo o binario) de dimensión fija, evaluado directamente por una función objetivo y "reparado" con reglas simples (clip, binarización). Este problema de horarios es estructuralmente distinto: la dimensión de la solución no es un vector plano simple, sino un conjunto de asignaciones categóricas de alta dimensión (docente × curso × asignatura × día × período, más las variantes optativa/electiva/diferenciada) con **restricciones de igualdad exacta e interdependencias combinatorias fuertes** (simultaneidad, unicidad). Esto sugiere que, si se reutiliza el framework de metaheurísticas:

- El **encoding** de la solución (cómo se representa un horario como "individuo" de la metaheurística) y el **operador de reparación** son el verdadero desafío de diseño — mucho más que la elección de la metaheurística en sí (SBOA u otra).
- Es probable que el "dominio" nuevo (`DomainManager`) para este problema necesite una lógica de reparación sustancialmente más compleja que la de SCP/USCP, apoyada en las heurísticas de construcción de la sección 6 (grafo de conflicto + Dsatur + Kempe-chain) en vez de una reparación trivial.
- La clasificación de variables de la sección 3.2 sugiere además que el *encoding* más natural no es "un bit por variable del modelo", sino uno centrado en el Grupo A (las decisiones $z$, $x$-regulares y $U$), dejando que Grupos B y C se deriven en el propio operador de evaluación/reparación — reduciendo la dimensión real del cromosoma/individuo frente al tamaño aparente del modelo completo.
- Esto es coherente con la limpieza que hicimos previamente (retirar BEN/SCP/USCP y dejar solo SBOA): el terreno está despejado para diseñar este nuevo dominio desde cero, sin arrastrar supuestos de los dominios anteriores.

## 8. Preguntas abiertas para la próxima iteración

Para seguir avanzando en las próximas iteraciones de este documento, conviene que definamos juntos:

1. ¿Partimos asumiendo que **siempre existe** una solución factible dada una instancia razonable (como hacen muchos papers de timetabling, delegando la validación de datos a la administración), o queremos modelar explícitamente el chequeo de infactibilidad de datos (sección 4.1) como parte del sistema?
2. ¿La descomposición en niveles (docente↔asignatura, luego tiempo, luego Grupo B/C) te parece el camino correcto, o prefieres explorar una construcción conjunta (más fiel al modelo monolítico de la Parte II (Modelo matemático completo) de este documento, pero más difícil de construir)?
3. ¿Quieres que exploremos CP-SAT (Programación por Restricciones) como herramienta de factibilidad, aunque el framework final de optimización siga siendo metaheurístico? ¿O preferimos mantenernos 100% dentro del paradigma metaheurístico de principio a fin?
4. Sobre el Nivel 1 (asignación docente): ¿el establecimiento tiene alguna preferencia adicional sobre cómo repartir carga entre docentes (ej. equilibrar jornada, evitar concentrar muchas asignaturas distintas en un mismo profesor) que debiéramos incorporar como objetivo secundario de esa sub-etapa, o basta con cualquier asignación factible?
5. ¿Tienes ya una instancia de referencia (tamaño real: cuántos docentes, cursos-paralelos, asignaturas) que nos sirva para razonar con números concretos en la próxima iteración, en vez de solo en abstracto?

---

# Parte IV — Restricciones explicadas de forma simple

> Versión en texto plano del artifact interactivo "Restricciones, paso a paso" — para que quede guardado y no se pierda. Cada restricción se explica en 4 capas: palabras simples → pseudocódigo → ejemplo concreto → por qué importa. La fórmula formal completa está en [Parte II, §5.5 — Restricciones](#55-restricciones); el modelo completo en [Parte II — Modelo matemático completo](#parte-ii--modelo-matemático-completo).

## Nuestro colegio de ejemplo

Para tener siempre algo concreto en mente (no letras griegas sueltas):

- **Juan Pérez** — Profesor de Matemáticas
- **María Soto** — Profesora de Lenguaje, Profesora Jefe de 1°A
- Cursos: **1°A** y **1°B**
- Semana chica para los ejemplos: **Lunes** y **Martes**, con 3 períodos de clase por día (**P1, P2, P3**)

El colegio se va ampliando (más asignaturas, más profesores) solo cuando una restricción en particular lo necesita — se avisa cada vez que eso pasa.

---

## RLE — Restricciones lógicas esenciales (11)

Son las reglas de sentido común: nadie puede estar en dos partes a la vez, cada bloque se usa para lo que corresponde, y cada quien dicta solo lo que sabe dictar.

### RLE.01 — Un profesor no puede estar en dos clases al mismo tiempo

**En palabras simples**: si miras la agenda semanal de un solo profesor, en cada casillero (día + período) puede haber como máximo una clase agendada. Nunca dos.

**Pseudocódigo**:
```
para cada profesor:
  para cada dia:
    para cada periodo:
      clases_en_ese_momento = contar cuántas clases tiene el profesor
                              agendadas en (dia, periodo)
      asegurar que clases_en_ese_momento <= 1
```

**Ejemplo** — agenda de Juan Pérez:

| | Lunes | Martes |
|---|---|---|
| P1 | 1°A Matemáticas | libre |
| P2 | libre | 1°B Matemáticas |
| P3 | 1°B Matemáticas | 1°A Matemáticas |

✅ Válido: como máximo una clase por casillero.

❌ Inválido: si el Lunes P2 se intentara poner a Juan en **1°A y 1°B a la vez** — físicamente imposible.

**Por qué importa**: es la restricción más fundamental de todas. Casi todas las demás RLE son variaciones de esta misma idea, aplicadas a otras cosas.

---

### RLE.02 — Un curso tampoco puede tener dos clases al mismo tiempo

**En palabras simples**: la misma idea de RLE.01, pero mirada desde el otro lado: si miras la agenda de un curso (por ejemplo 1°A), en cada casillero puede haber como máximo una actividad, aunque sean dos profesores distintos los que se estén "peleando" ese bloque.

**Pseudocódigo**:
```
para cada curso:
  para cada dia:
    para cada periodo:
      actividades = contar cuántas asignaturas están programadas
                    para ese curso en (dia, periodo)
      asegurar que actividades <= 1
```

**Ejemplo** — agenda del curso 1°A:

| | Lunes | Martes |
|---|---|---|
| P1 | Juan — Matemáticas | libre |
| P2 | María — Lenguaje | Juan — Matemáticas |
| P3 | libre | María — Lenguaje |

❌ Inválido: si el Lunes P2 a 1°A le programaran Lenguaje **y** Matemáticas a la vez, con profesores distintos — los alumnos tampoco se pueden dividir.

**Por qué importa**: es la contraparte de RLE.01, ahora desde el punto de vista de los estudiantes.

---

### RLE.03 — Si el profesor tiene clase, automáticamente cuenta como "presente"

**En palabras simples**: no es una restricción que prohíbe algo — es una conexión automática. Si el profesor tiene cualquier clase agendada en un bloque, el sistema lo marca solo, sin que nadie lo decida aparte, como "dando clase" y como "presente en el colegio" en ese bloque.

**Pseudocódigo**:
```
para cada profesor, dia, periodo:
  si el profesor tiene alguna clase asignada ahí:
    marcar dando_clase = verdadero
    marcar presente    = verdadero
  si no:
    marcar dando_clase = falso
```

**Ejemplo**: Matemáticas 1°A asignada → automáticamente: ✓ dando clase, ✓ presente en el colegio.

**Por qué importa**: conecta la decisión concreta (qué clase dicta un profesor) con los indicadores generales que se usan más adelante para calcular cuánto tiempo pasa en el colegio. Sin esta conexión, el modelo no sabría "leer" el horario.

---

### RLE.04 — Lo mismo, pero para el curso: queda marcado como "ocupado"

**En palabras simples**: igual que RLE.03, pero mirado desde el curso: si a un curso se le asignó cualquier actividad —clase regular, o una franja de optativa/electiva/diferenciada con varias secciones simultáneas—, el sistema lo marca como "ocupado" en ese bloque **una sola vez**, aunque por dentro haya 3 secciones distintas ocurriendo a la vez.

**Pseudocódigo**:
```
para cada curso, dia, periodo:
  si el curso tiene clase regular o una franja
     simultánea activa ahí (sin importar cuántas secciones):
    marcar ocupado = verdadero  # una sola vez, no una por sección
```

**Ejemplo**: Martes P3 hay 3 secciones de Música ocurriendo a la vez para 1°A (distintos grupos, distintos profesores) → 1°A se marca "ocupado" **1 vez**, no 3.

**Por qué importa**: evita contar el mismo bloque como "ocupado" varias veces cuando hay secciones paralelas — clave para las reglas de carga horaria (RCP) y topes diarios (RJE).

---

### RLE.05 — Cada bloque se usa solo para lo que su etiqueta permite

**En palabras simples**: cada bloque horario tiene una etiqueta fija: de clases, de recreo, o de colación. Solo se puede usar para eso — no se puede poner una clase en un bloque marcado como recreo.

**Pseudocódigo**:
```
para cada bloque (dia, periodo):
  si el bloque está etiquetado "recreo":
    no permitir ninguna clase ahí
  si el bloque está etiquetado "colación":
    no permitir clase y colación al mismo tiempo
```

**Ejemplo** (Lunes, Juan Pérez):

✅ Válido: `P1 Matemáticas → Recreo → P2 Matemáticas` (cada bloque usado según su etiqueta)

❌ Inválido: `P1 Matemáticas → [Clase puesta en el recreo ⚠] → P2 Matemáticas`

**Por qué importa**: mantiene la grilla ordenada — evita que el horario "invente" usos raros de un bloque que la administración ya definió para otra cosa.

---

### RLE.06 — No se puede asignar nada fuera de la disponibilidad del profesor

**En palabras simples**: cada profesor declara en qué días/bloques puede trabajar (por ejemplo, si trabaja media jornada). No se le puede asignar nada —ni clase, ni recreo, ni tiempo no lectivo— fuera de esas ventanas.

**Pseudocódigo**:
```
para cada profesor, dia, periodo:
  si el profesor NO está disponible ahí:
    asegurar que no tiene ninguna actividad asignada
```

**Ejemplo**: María declaró que el Martes solo está disponible hasta P2 (se retira antes de P3).

✅ Válido: `P1 Lenguaje → P2 Lenguaje → P3 (no disponible, nada asignado)`

❌ Inválido: `P1 Lenguaje → P2 Lenguaje → P3 [Clase puesta igual ⚠]`

**Por qué importa**: respeta los contratos part-time y otros compromisos de cada profesor — el horario tiene que calzar con la realidad de cada persona.

---

### RLE.07 — Un profesor solo dicta lo que sabe dictar

**En palabras simples**: un profesor solo puede dictar las asignaturas para las que está habilitado según su formación. Juan (Matemáticas) no puede dictar Lenguaje, aunque tenga un bloque libre y esté disponible.

**Pseudocódigo**:
```
para cada asignación (profesor, asignatura, curso):
  asegurar que el profesor está habilitado
                para esa asignatura en ese nivel
```

**Ejemplo**:
- ✅ Juan Pérez → Matemáticas — permitido
- ❌ Juan Pérez → Lenguaje — no habilitado
- ✅ María Soto → Lenguaje — permitido
- ❌ María Soto → Matemáticas — no habilitada

**Por qué importa**: garantiza idoneidad pedagógica — nadie dicta clases fuera de su especialidad, sin importar cuán libre esté su agenda.

---

### RLE.08 — Solo el Profesor Jefe dicta "Orientación" de su curso

**En palabras simples**: la asignatura "Orientación" de un curso solo la puede dictar quien sea el Profesor Jefe de ese curso — nadie más, aunque otro profesor esté disponible y en teoría habilitado.

**Pseudocódigo**:
```
para la asignatura "Orientación" de un curso:
  asegurar que el profesor asignado == el Profesor Jefe
                de ese curso
```

**Ejemplo**: María Soto es la Profesora Jefe de 1°A.
- ✅ María Soto dicta Orientación de 1°A — permitido (es su jefatura)
- ❌ Juan Pérez dicta Orientación de 1°A — no permitido, aunque esté libre y disponible

**Por qué importa**: Orientación es un espacio de acompañamiento — se exige que sea el jefe de curso quien lo lidere, por el vínculo que ya tiene con sus estudiantes.

---

### RLE.09 — ¿Cuándo cuenta un profesor como "presente"?

**En palabras simples**: el profesor está "presente" en un bloque si tiene cualquiera de estas 4 cosas ahí: clase, recreo, tiempo no lectivo, o colación. Si no tiene ninguna, no está presente — se fue del colegio, o aún no ha llegado.

**Pseudocódigo**:
```
para cada profesor, dia, periodo:
  presente = tiene_clase o tiene_recreo
             o tiene_no_lectivo o tiene_colacion
```

**Ejemplo**: si ocurre cualquiera de {Clase, Recreo, No lectivo, Colación} → ✓ Presente en el colegio.

**Por qué importa**: es la variable que después se usa para calcular exactamente cuándo entra y cuándo sale el profesor del colegio cada día — la base de todo el cálculo de permanencia.

---

### RLE.10 — Un profesor solo puede hacer una cosa a la vez

**En palabras simples**: en un mismo bloque, el profesor solo puede tener una de estas 4 cosas — no puede, por ejemplo, tener clase y recreo al mismo tiempo.

**Pseudocódigo**:
```
para cada profesor, dia, periodo:
  actividades = contar cuántas de {clase, recreo,
                no_lectivo, colación} tiene activas ahí
  asegurar que actividades <= 1
```

**Ejemplo** (Lunes, Juan Pérez):

✅ Válido: `P1 Clase → P2 No lectivo`

❌ Inválido: `P1 Clase → P2 [Clase + Recreo a la vez ⚠]`

**Por qué importa**: es otra variante de la idea de no-solapamiento, esta vez entre **tipos** de actividad, no entre cursos.

---

### RLE.11 — Una asignatura no se reparte entre profesores a mitad de semana

**En palabras simples**: una vez que se decide qué profesor dicta una asignatura para un curso durante la semana, es ese mismo profesor el que aparece en todos los bloques de esa asignatura esa semana — no se puede partir entre dos profesores distintos de un día para otro.

**Pseudocódigo**:
```
para cada (curso, asignatura):
  elegir EXACTAMENTE un profesor responsable
        para toda la semana
  asegurar que todas las clases de esa asignatura,
                cualquier día, las dicte ese mismo profesor
```

**Ejemplo** — Matemáticas de 1°A durante la semana:

✅ Válido: `Lunes P1 → Juan Pérez` · `Martes P3 → Juan Pérez`

❌ Inválido: `Lunes P1 → Juan Pérez` · `Martes P3 → Pedro Ruiz ⚠` (un segundo profesor apareció a mitad de semana)

**Por qué importa**: da continuidad pedagógica — los alumnos tienen un profesor estable por asignatura durante toda la semana.

---

## RCP — Currículum y Plan de Estudios (5)

Estas reglas aseguran que se dicten exactamente las horas que exige el Ministerio de Educación —ni de más ni de menos— y que las asignaturas de libre elección (optativas, electivas, Plan Diferenciado) se organicen de forma coherente.

### RCP.01 — Cada asignatura se dicta la cantidad exacta de horas

**En palabras simples**: cada asignatura tiene una cantidad exacta de horas pedagógicas que debe dictarse a la semana. Si Matemáticas de 1°A son 6 horas semanales, el horario final debe tener **exactamente** 6 bloques — ni 5, ni 7.

**Pseudocódigo**:
```
para cada (curso, asignatura):
  horas_programadas = contar bloques asignados en toda la semana
  asegurar que horas_programadas == horas_requeridas
```

**Ejemplo**: Matemáticas 1°A requiere 3 bloques semanales (en nuestra semana chica).
- ✅ Programado 3/3
- ❌ Programado 2/3 — faltó un bloque, currículum incompleto

**Por qué importa**: asegura que el currículum oficial se cumpla al pie de la letra — ni recortado ni inflado.

---

### RCP.02 — El curso completo también debe cuadrar en su total semanal

**En palabras simples**: además de cuadrar cada asignatura por separado (RCP.01), el curso completo —sumando todas sus asignaturas, incluidas optativas, electivas y horas de libre disposición— también debe sumar exactamente el total de horas que le corresponde a la semana.

**Pseudocódigo**:
```
para cada curso:
  total_programado = contar TODOS los bloques ocupados
                      del curso en la semana (sin repetir
                      los que tienen secciones simultáneas)
  asegurar que total_programado == total_requerido_del_curso
```

**Ejemplo**: 1°A — total semanal 6/6 bloques (Matemáticas 3 + Lenguaje 3 = 6, coincide con lo requerido).

**Por qué importa**: verifica el cuadre "de arriba hacia abajo" del curso completo, no solo asignatura por asignatura, evitando que sobre o falte tiempo en la grilla del curso.

---

### RCP.03 — Música y Artes Visuales se dictan siempre al mismo tiempo

> 📎 **Ampliamos el colegio**: en 1° y 2° medio, los alumnos eligen entre Música o Artes Visuales. Ambas deben coincidir siempre en el mismo bloque, para que los alumnos puedan elegir sin chocar con otra clase.

**En palabras simples**: si hay una franja de optativas el Martes P3, ese es el momento en que **todas** las secciones de Música y de Artes Visuales de ese nivel ocurren — no antes, no después — y ningún otro curso puede tener clase regular ahí tampoco.

**Pseudocódigo**:
```
para cada nivel con optativas:
  elegir UN bloque para toda la franja de optativas
  asegurar que Música y Artes Visuales (y todas
                sus secciones) ocurren EXACTAMENTE en ese bloque
```

**Ejemplo**:

✅ Válido: Martes P3 → 1°A: Música · 1°B: Artes Visuales (mismo bloque para todo el nivel)

❌ Inválido: Artes Visuales en Martes P2 mientras Música ocurre en Martes P3 — un alumno no podría elegir entre ambas sin perderse una.

**Por qué importa**: refleja cómo los alumnos se dividen para elegir su optativa — todos deben estar libres al mismo tiempo para poder optar sin chocar con otra actividad.

---

### RCP.04 — Las electivas de 3°/4° medio, por grupos simultáneos

> 📎 **Ampliamos el colegio**: en 3° y 4° medio existen 4 asignaturas electivas —Religión, Historia, Artes y Educación Física— y aquí se pueden mezclar alumnos de distintos niveles, no solo paralelos.

**En palabras simples**: igual que RCP.03, pero con más flexibilidad: el colegio arma "grupos" de asignaturas electivas que deben dictarse simultáneamente, y esos grupos pueden mezclar 3° y 4° medio si así se decide.

**Pseudocódigo**:
```
para cada grupo de electivas simultáneas:
  elegir UN bloque para todo el grupo
  asegurar que todas las asignaturas de ese grupo
                se dicten exactamente en ese bloque
```

**Ejemplo**:

✅ Válido: Lunes P2 → Religión + Educación Física, mismo bloque, mismo grupo.

❌ Inválido: Religión en Lunes P2 pero Educación Física en Lunes P3 — el grupo quedó partido.

**Por qué importa**: permite que alumnos de distintos cursos y niveles se junten a elegir electivas, siempre que el bloque de tiempo sea el mismo para todo el grupo.

---

### RCP.05 — El Plan Diferenciado, con el mismo mecanismo

> 📎 **Ampliamos el colegio**: cada alumno de 3°/4° medio elige 3 asignaturas de un catálogo de 27 (ej. Filosofía, Programación, Diseño), agrupadas por el colegio en bloques simultáneos.

**En palabras simples**: exactamente la misma idea que RCP.04, pero aplicada a una oferta mucho más grande: hasta 27 asignaturas posibles, de las cuales cada alumno elige 3, agrupadas en franjas simultáneas por el colegio.

**Pseudocódigo**:
```
para cada grupo del Plan Diferenciado:
  elegir UN bloque para todo el grupo
  asegurar que todas las asignaturas de ese grupo
                se dicten exactamente en ese bloque
```

**Ejemplo**: Martes P1 — Grupo 1 simultáneo: Geometría 3D + Taller de Literatura + Ciencias del Ejercicio. Un alumno elige una de las tres — todas ocurren en el mismo bloque, así que nunca choca con las otras.

**Por qué importa**: da flexibilidad real de elección a los alumnos: mientras más asignaturas coincidan en el mismo bloque, más libertad tienen para armar su propia combinación.

---

## RJE — Jornada Escolar y organización diaria (3)

Reglas sobre cómo se reparte el día de los estudiantes: cuántas clases como máximo, y cuándo almuerzan y descansan.

### RJE.01 — Un curso no puede tener más clases que el tope diario

**En palabras simples**: el colegio define un máximo de bloques de clase por día para cada curso. Ningún día puede superar ese máximo.

**Pseudocódigo**:
```
para cada curso, dia:
  bloques_de_clase = contar bloques ocupados ese día
  asegurar que bloques_de_clase <= tope_diario_del_curso
```

**Ejemplo** (tope diario de 1°A = 6 bloques): ✅ Lunes 6/6 · ❌ Lunes 7/6 (se pasó del tope)

**Por qué importa**: evita días sobrecargados para los estudiantes, sin importar cuánta carga total tenga la semana.

---

### RJE.02 — La colación de los estudiantes no puede chocar con una clase

**En palabras simples**: si el curso tiene Jornada Escolar Completa, debe tener un bloque de colación al día, en algún período designado para eso — y ese bloque no puede coincidir con una clase.

**Pseudocódigo**:
```
para cada curso, dia (si requiere colación ese día):
  asegurar que existe EXACTAMENTE un bloque de colación,
                dentro de los períodos habilitados para eso
  asegurar que ese bloque no tiene clase asignada
```

**Ejemplo** (Lunes, curso 1°A):

✅ Válido: `P1-P3 Clases → Colación → P4 Clase`

❌ Inválido: `P1-P3 Clases → [Clase puesta en el bloque de colación ⚠]`

**Por qué importa**: garantiza el derecho a almuerzo de los estudiantes, sin que se cruce con actividades curriculares.

---

### RJE.03 — En los recreos, ningún curso tiene clase

**En palabras simples**: refuerza, esta vez mirando específicamente los recreos de los estudiantes: en los bloques marcados como recreo, no puede haber clases de ningún tipo, para ningún curso.

**Pseudocódigo**:
```
para cada curso, bloque marcado "recreo":
  asegurar que ningún curso tiene clase ahí
```

**Ejemplo**: `Clase → Recreo (todos los cursos libres de clase)`

**Por qué importa**: es un refuerzo (explícitamente redundante con RLE.05) que deja clarísimo que los recreos son intocables — nadie hace clases ahí, ni por error de programación.

---

## RLD — Normativa laboral docente (7)

Los derechos laborales de cada profesor: cuántas horas puede trabajar, cuánto de eso puede ser clases, y cuándo tiene derecho a colación y recreo.

### RLD.01 — Nadie trabaja más de lo que dice su contrato (y nunca más de 44h)

**En palabras simples**: cada profesor tiene una jornada contratada (por ejemplo, 30 horas semanales). El horario asignado no puede sumar más minutos que esa jornada contratada — y por ley, ningún contrato puede superar las 44 horas semanales.

**Pseudocódigo**:
```
para cada profesor:
  tiempo_asignado = clases + no_lectivo + recreo (toda la semana)
  asegurar que tiempo_asignado <= jornada_contratada
  asegurar que jornada_contratada <= 44 horas
```

**Ejemplo** (Juan, contrato de 30 horas semanales): ✅ Asignado 28h/30h · ❌ Asignado 33h/30h (3 horas de más)

**Por qué importa**: protege el derecho laboral del profesor a no trabajar más de lo pactado.

---

### RLD.02 — Como máximo el 65% de la jornada puede ser clases

**En palabras simples**: de toda la jornada de un profesor, como máximo el 65% puede ser clases frente a los alumnos. El resto tiene que ser tiempo no lectivo —preparación, corrección de pruebas, etc.— así lo exige la ley.

**Pseudocódigo**:
```
para cada profesor:
  proporcion_lectiva = horas_de_clase / horas_totales_asignadas
  asegurar que proporcion_lectiva <= 0.65
```

**Ejemplo**: ✅ Lectivo/Total = 60% (bajo el límite) · ❌ Lectivo/Total = 78% (casi todo es clase, sin espacio real para preparar nada)

**Por qué importa**: protege el tiempo de preparación de clases, no solo el tiempo frente a los alumnos.

---

### RLD.03 — Después de 5 horas seguidas trabajando, toca colación obligatoria

**En palabras simples**: si un profesor trabaja de forma continua por 5 horas o más (300 minutos), sin ninguna pausa, hay que darle obligatoriamente un bloque de colación en algún punto de ese tramo.

**Pseudocódigo**:
```
para cada profesor, dia:
  si existe un tramo continuo de trabajo >= 300 minutos
     sin ninguna colación en el medio:
    asegurar que se inserte un bloque de colación
                  dentro de ese tramo
```

**Ejemplo** (Lunes, Juan, jornada larga):

✅ Válido: `2h clase → 2h clase → Colación → 1.5h clase`

❌ Inválido: `2h clase → 2h clase → 1.5h más sin parar` (5.5 horas seguidas sin pausa)

**Por qué importa**: por ley, nadie puede trabajar tan seguido sin parar a comer/descansar.

---

### RLD.04 — El recreo "encerrado" entre dos clases cuenta como presencia

**En palabras simples**: si un profesor tiene clase justo antes y justo después de un recreo, ese recreo cuenta como tiempo en que el profesor está presente en el colegio — obviamente no se fue a ninguna parte en esos 15 minutos.

**Pseudocódigo**:
```
para cada profesor, recreo:
  si tiene clase justo antes Y justo después:
    marcar ese recreo como "presente" automáticamente
```

**Ejemplo**: `Clase → Recreo → Clase` → el recreo del medio se marca **presente** automáticamente, aunque el profesor no tenga "actividad" formal ahí.

**Por qué importa**: evita "fugas" artificiales en el cálculo de permanencia — si el profesor claramente se quedó en el colegio entre dos clases, ese recreo debe contarse.

---

### RLD.05 — Máximo 10 horas al día dentro del colegio

**En palabras simples**: un profesor no puede estar más de 10 horas seguidas (600 minutos) en el colegio en un solo día, contando clases, no lectivo y recreos.

**Pseudocódigo**:
```
para cada profesor, dia:
  tiempo_total_del_dia = clases + no_lectivo + recreos
  asegurar que tiempo_total_del_dia <= 10 horas
```

**Ejemplo**: ✅ Martes 7h/10h · ❌ Martes 11h/10h

**Por qué importa**: protege contra jornadas diarias excesivamente largas, más allá del límite semanal de RLD.01.

---

### RLD.06 — El recreo mínimo semanal escala con las horas de clase

**En palabras simples**: por cada hora pedagógica de clase que dicta un profesor, la ley exige un mínimo de 4 minutos de recreo a la semana. Si Juan hace 20 horas de clase, necesita al menos 80 minutos de recreo esa semana.

**Pseudocódigo**:
```
para cada profesor:
  recreo_minimo = horas_de_clase_semanales * 4 minutos
  asegurar que recreo_asignado >= recreo_minimo
```

**Ejemplo**: con 20 horas de clase, Juan necesita ≥80 minutos de recreo — se le asignaron 95, así que cumple (95/80 ✅).

**Por qué importa**: asegura que el descanso semanal escale con la carga de clases, en vez de ser un número fijo arbitrario para todos.

---

### RLD.07 — Primero, último y huecos: cómo se mide la permanencia

**En palabras simples**: para cada profesor y cada día, hay que identificar cuál es su primer bloque de presencia y cuál el último. La diferencia entre esos dos momentos es su "permanencia física" ese día — lo que el modelo intenta minimizar. Los bloques vacíos entre el primero y el último se llaman **huecos**.

**Pseudocódigo**:
```
para cada profesor, dia:
  primero = el bloque más temprano con presencia
  ultimo  = el bloque más tardío con presencia
  permanencia = tiempo_entre(primero, ultimo)
  huecos = bloques SIN presencia que quedan
           ENTRE primero y ultimo
```

**Ejemplo** (Lunes, Juan): `P1 (primero) → P2 Hueco → P3 (último)` — la permanencia va desde el inicio de P1 hasta el fin de P3, e **incluye** el hueco de P2, aunque ahí no tenga nada asignado.

**Por qué importa**: es la base para calcular exactamente qué se está minimizando (la permanencia) y para detectar los huecos que se penalizan más adelante en RPE.01.

---

## RPE — Políticas del establecimiento (5, blandas)

A diferencia de todo lo anterior, estas **no son obligatorias**: un horario que las incumple sigue siendo válido. Solo se penaliza, prefiriendo horarios que sí las cumplan cuando sea posible.

### RPE.01 — Se prefieren los horarios con menos huecos

**En palabras simples**: no es obligatorio, pero se prefiere que el profesor tenga la menor cantidad de huecos posible en su día. Cada hueco resta puntos a la calidad del horario, aunque no lo hace inválido.

**Pseudocódigo**:
```
# No es "asegurar que", es "preferir que" — penaliza, no prohíbe
para cada profesor, dia:
  huecos = contar bloques vacíos entre el primero y el último
  penalizacion += huecos * peso_de_penalizacion
```

**Ejemplo**: 🏆 preferido `P1 → P2 → P3` (todo clase, compacto) vs. 🆗 válido pero penalizado `P1 → P2 Hueco → P3`. Ambos son válidos — ninguna regla dura se rompe — pero el segundo suma penalización.

**Por qué importa**: es una preferencia de calidad, no una regla dura.

---

### RPE.02 — Se prefieren las asignaturas "exigentes" en la mañana

**En palabras simples**: se prefiere que asignaturas de mayor exigencia cognitiva, como Matemáticas, se dicten en la mañana en vez de en la tarde. No es obligatorio, pero se premia si se logra.

**Pseudocódigo**:
```
para cada asignatura marcada "prefiere mañana":
  si quedó programada en la tarde:
    penalizacion += peso_de_penalizacion
```

**Ejemplo**: 🏆 Matemáticas en P1 (mañana) vs. 🆗 Matemáticas en P8 (tarde) — válido, pero penalizado.

**Por qué importa**: refleja evidencia pedagógica sobre mejor rendimiento cognitivo en la mañana — el colegio puede priorizarlo sin que sea obligatorio.

---

### RPE.03 — Se prefiere no concentrar una asignatura en 1 o 2 días

**En palabras simples**: se prefiere que las horas de una asignatura no se concentren todas en 1 o 2 días — por ejemplo, que las 6 horas semanales de Matemáticas se repartan en al menos 3 días distintos, no todas juntas el mismo día.

**Pseudocódigo**:
```
para cada asignatura:
  dias_usados = contar en cuántos días distintos se dictó
  si dias_usados < dias_minimos_deseados:
    penalizacion += (dias_minimos_deseados - dias_usados) * peso
```

**Ejemplo**: 🏆 Lunes 2h + Martes 1h (distribuido) vs. 🆗 Lunes 3h seguidas, Martes nada (concentrado, penalizado).

**Por qué importa**: evita la fatiga de "todo Matemáticas en un solo día" y favorece el repaso espaciado a lo largo de la semana.

---

### RPE.04 — Se prefieren bloques seguidos para ciertas asignaturas

**En palabras simples**: para ciertas asignaturas, se prefiere que las horas se dicten en bloques seguidos (por ejemplo, 2 horas pedagógicas juntas) en vez de sueltas una por una en momentos distintos del día.

**Pseudocódigo**:
```
para cada secuencia de bloques de una asignatura:
  si la secuencia es más corta que el mínimo preferido:
    penalizacion += peso
  si la secuencia es más larga que el máximo preferido:
    penalizacion += peso
```

**Ejemplo**: 🏆 Matemáticas P1+P2 seguidas vs. 🆗 Matemáticas P1, Lenguaje P2, Matemáticas P3 (partida por otra clase en el medio, penalizada).

**Por qué importa**: para ciertos contenidos, dictar la clase en un bloque continuo facilita el trabajo pedagógico — se pierde menos tiempo retomando el hilo.

---

### RPE.05 — Se prefiere tiempo no lectivo en bloques de 90 minutos o más

**En palabras simples**: se prefiere que el tiempo no lectivo del profesor (para preparar clases, corregir pruebas, etc.) venga en tramos de al menos 90 minutos seguidos — no fragmentado en pedacitos de 15-20 minutos que en la práctica no alcanzan para nada útil.

**Pseudocódigo**:
```
para cada secuencia de tiempo no lectivo:
  si dura menos de 90 minutos:
    penalizacion += (90 - duracion) * peso
```

**Ejemplo**: 🏆 90 min seguidos de no lectivo vs. 🆗 dos tramos de 20 min separados por una clase (en la práctica no alcanza para preparar nada, penalizado).

**Por qué importa**: un profesor con 20 minutos sueltos entre dos clases realmente no alcanza a hacer nada productivo — se prefiere concentrar ese tiempo en tramos útiles.

---

## Resumen

Ya vimos las 31: **11 lógicas esenciales (RLE)**, **5 de currículum (RCP)**, **3 de jornada escolar (RJE)**, **7 laborales (RLD)**, y **5 preferencias blandas (RPE)**. La versión visual e interactiva (con horarios de ejemplo coloreados) sigue disponible como artifact — este `.md` es la versión de respaldo en texto, para no perder el contenido.
