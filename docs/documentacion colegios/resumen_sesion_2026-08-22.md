# Resumen de sesión — 22 agosto 2026

Documento de traspaso para continuar esta conversación en otra sesión de
Claude. Resume todo lo que se habló, decidió y corrigió hoy sobre
`Solver-Colegios` (dominio `H_E`, timetabling de colegio chileno). Si estás
retomando esto en una sesión nueva: lee primero este documento completo, y
después los 3 documentos que ya existen en esta misma carpeta (linkeados
abajo) — no hace falta releer todo el código desde cero.

---

## 1. Qué es este proyecto (contexto mínimo)

- Framework de metaheurística SBOA (Secretary Bird Optimization Algorithm)
  aplicado a un dominio de horarios escolares chilenos: `DOMAIN_TYPE = "H_E"`
  (`src/solver/domain_managers/horarios_escolares.py`).
- Codificación indirecta: un vector de prioridades en `[0,1]^dim` se
  traduce, vía un decoder constructivo (matching + coloreo de grafos
  Dsatur), a un horario completo. El vector NUNCA es inválido
  sintácticamente — la infactibilidad se manifiesta como penalización
  fuerte en la función objetivo, no como un horario que "no se puede
  construir".
- Pipeline (`src/problem/horarios_escolares/nucleo/`):
  Nivel 1 `asignar_docentes` (matching greedy) → Nivel 1.5
  `construir_nodos_franja` → Nivel 2 `colorear_dsatur` (Dsatur + reparación
  local) → Nivel 2.5 `completar_grupo_b` (recreo/colación docente/colación
  estudiantil) → Nivel 3 `evaluar` (Grupo C + función objetivo).
- 31 restricciones en 5 familias, extraídas del documento crudo de Notion
  **"Restricciones a detalle"** (formulación algebraica completa, trabajo de
  Henry Segovia Embry): RLE (11, esenciales), RCP (5, currículum), RJE (3,
  jornada escolar), RLD (7, normativa laboral), RPE (5, blandas).
- Estructura curricular chilena real en los datos: 1°/2° medio ("Plan
  General") vs. 3°/4° medio ("Formación Diferenciada").
- La carpeta `src/problem/horarios_escolares/` está reorganizada en
  subcarpetas (`nucleo/`, `io/`, etc.) para que un profesor externo pueda
  entender la estructura sin perderse en 18 archivos sueltos.

## 2. Documentos ya producidos (léelos para el detalle técnico)

1. **[`sugerencias_y_cambios.md`](sugerencias_y_cambios.md)** — el más
   importante. Registro completo, restricción por restricción, de: qué se
   corrigió (con evidencia antes/después), qué se investigó y se decidió
   dejar tal cual (con la razón), y qué queda como sugerencia. Todo lo del
   §3 de este resumen está documentado ahí con más detalle y código.
2. **`mapa_restricciones.md`** — publicado como Artifact
   (`https://claude.ai/code/artifact/f67eca3e-5a88-4a4f-b61c-0a2b2e348c58`).
   Mapa visual de las 31 restricciones con estado (✅/⚠️/🔴) y plan concreto
   para llegar al 100%. **Nota**: el conteo ahí (21✅/8⚠️/2🔴) ya estaba
   corregido a la fecha de esta sesión, pero el fix de §3.5 más abajo
   (Electivas fuera de alcance) todavía no está reflejado en ese artifact —
   pendiente de republicar si se quiere que quede al día.
3. **`mecanica_del_solver.md`** — publicado
   (`https://claude.ai/code/artifact/99911c17-4d83-4cc2-b253-dd97877af514`).
   Explica el decoder + SBOA: espacio de búsqueda, cómo se mueve la
   población, cómo el vector de prioridades se traduce en horario.
4. `tests/README.md` — explica para qué sirve la carpeta `tests/`.

Hubo también un artifact HTML (`del_modelo_al_codigo.html`) con el mismo
estilo visual de un artifact previo del usuario ("Restricciones paso a
paso") — el usuario borró el archivo local; el artifact publicado
(`https://claude.ai/code/artifact/a3399373-4659-4647-9e33-61b825d68d37`)
sigue existiendo pero con conteos desactualizados (24/5/2 en vez de
21/8/2) porque nunca se reconstruyó tras la corrección del conteo.

## 3. Qué se hizo en esta sesión (cronológico)

### 3.1 Renombre de dominio
`HORARIOS_ESCOLARES` → `H_E` (solo `DOMAIN_TYPE` y las claves de
`experiments_config.json`; NO se tocaron carpetas ni imports; la BD se
resetea desde cero, sin migración).

### 3.2 Auditoría completa de las 31 restricciones
Se revisó cada una contra el documento crudo de Notion. Encontrados y
corregidos 4 bugs reales (detalle completo en `sugerencias_y_cambios.md`):

- **RLD.03 (colación docente)**: la búsqueda del hueco libre para colación
  buscaba dentro de una "ventana continua" que, por construcción, nunca
  podía contener un período libre — 0 colaciones docentes se asignaban
  nunca. Corregido buscando en el tramo completo `[primer activo, último
  activo]`. Resultado: 0→40 éxitos sobre datos reales.
- **RLE.07 (habilitación docente en franjas)**: no se validaba habilitación
  para Optativa/Electiva/Plan Diferenciado, aunque el Excel real sí trae
  ese dato. Corregido en el conversor + chequeo pre-vuelo.
- **RLD.02 (proporción lectiva ≤ 65%)**: el documento la define **dura**,
  el código la tenía **blanda** porque el modelo dejaba "horas no lectivas
  programadas" (`n`) siempre en 0. Se corrigió en dos pasos: (1) agregar
  `Docente.horas_no_lectivas_semanales_min` desde el dato real "Total horas
  equivalentes" (insuficiente solo, 29/30 seguían violando); (2) la
  corrección real fue comparar contra el **techo contractual** (`ψ ×
  min(jornada_contractual, jornada_max_legal)`) en vez de contra lo
  efectivamente agendado — baja las violaciones a 2/30, que son sobrecarga
  real (no arreglable sin bajarle horas a esos 2 docentes).
- **RJE.02 (colación estudiantil)**: el conversor confundía la numeración
  "Bloque N" propia del colegio (solo cuenta períodos de clase) con el
  `orden` interno (que también numera Jefatura y recreos) — la colación
  estudiantil terminaba apuntando a un recreo real (11:15) en vez del
  almuerzo real (13:00). Confirmado con una imagen real de horario que
  subió el usuario y con la Observación del propio Excel ("Posible
  colación de lunes a jueves"). Corregido traduciendo "Bloque N"→`orden`
  real vía un mapa `orden_por_nombre_bloque`. **Importante**: el usuario
  pidió explícitamente que el fix fuera "al momento de asignar los
  bloques", no un parche de exportación a Excel — por eso además se agregó
  un chequeo defensivo nuevo en `chequeo_factibilidad_necesaria` (RLE.05)
  que valida que `periodos_colacion_est/doc` solo apunten a períodos tipo
  `"clase"`, para atrapar esta clase de bug de origen sin importar qué
  conversor traiga el dato. Ese chequeo ya atrapó un `he09.json` con datos
  obsoletos, que se regeneró.

Cosas investigadas y dejadas **tal cual** (con razón documentada en
`sugerencias_y_cambios.md` §2): RLD.06 (topología del horario construido,
no dato faltante), RLE.08 (el mecanismo "Jefatura/Bloque 0" es una
extensión razonada del equipo, no está en el documento crudo — se mantiene
porque sin él `colegio_real.json` no tendría RLE.08 funcionando), RLE.06 no
aplicado a recreo/colación docente (no hay dato real contra el cual
validarlo), hoja "Colación docente" sin usar (cambiaría la semántica del
modelo — se sugiere como validación cruzada, no reemplazo), código muerto
cosmético en `_sellaria_racha_sin_colacion`.

### 3.3 Sesión con el profesor — RCP.02 y RLD.06
El usuario tuvo reunión con su profesor guía y trajo sugerencias. Se
analizaron (sin código, por pedido explícito) las 2 restricciones críticas
pendientes:

- **RLD.06**: confirmado que es fundamentalmente distinta a RLD.02 — no es
  un dato faltante, es que la construcción (`colorear_dsatur`) no tiene
  ningún criterio que prefiera bloques pegados a un recreo. Forzarla dura
  ahora volvería la instancia casi siempre infactible. Sugerencia
  documentada: agregar "distancia a un recreo" como criterio secundario en
  `_elegir_color` (mismo patrón que ya usa para compactación) — es un
  cambio de heurística de construcción, no de datos.
- **RCP.02**: el profesor sugirió la igualdad `demanda_regular +
  demanda_franjas + libre_disposición == bloques_habilitados`. Se investigó
  si eso crea infactibilidades nuevas. En el camino se descubrió que
  1°/2° medio tenía una demanda de 46 bloques/semana contra un tope de 42
  — un sobrecupo real, uniforme en los 4 cursos (1MA/1MB/2MA/2MB).

### 3.4 Investigación del sobrecupo 46 vs 42 — hallazgo del "Minor"/Electiva
Al indagar el origen del sobrecupo, el usuario preguntó explícitamente si
el documento original de restricciones menciona los "Minor" (Electivas) o
solo los Optativos. Se cruzó la hoja "Agrupamientos" contra "Cursos"
(normalizando 'º'/'°', que venían inconsistentes entre hojas) y se confirmó:

| Modalidad | Agrupamiento | Nivel real | ¿Documento lo contempla ahí? |
|---|---|---|---|
| Optativa | 1MA, 1MB, 2MA, 2MB | 1°/2° medio | ✅ RCP.03 = 1°/2° medio |
| **Electiva** | **1MA-1MB, 2MA-2MB** | **1°/2° medio** | ❌ RCP.04 exige 3°/4° medio |
| Plan diferenciado | 3M-4M | 3°/4° medio | ✅ RCP.05 = 3°/4° medio |

Es decir: la modalidad "Electiva" (6 ofertas "Minor - G1/G2/G3 - ...") se
usa en el Excel real **exclusivamente** en 1°/2° medio — nunca una sola vez
en 3°/4° medio, nivel al que el documento la restringe formalmente.

### 3.5 Decisión del usuario (textual) y corrección aplicada

> "si los minors no se mencionan en lo que son las restricciones, no se
> incluye y punto, nos regimos solamente por eso"

Decisión cerrada, sin ambigüedad: **si una modalidad no está mencionada en
el documento de restricciones para ese nivel, la oferta se excluye del
problema — no se modela, no se inventa una regla nueva para acomodarla.**

**Implementado** en `src/problem/horarios_escolares/convertir_excel_fases.py`:
cada oferta no regular ahora valida que el nivel de sus cursos
participantes calce con el rango que el documento fija para su modalidad
(`Optativa`→1°/2°, `Electiva`→3°/4°, `Plan diferenciado`→3°/4°). Si no
calza, se omite con un aviso explicando el motivo, en vez de colarse como
demanda que ninguna restricción valida.

**Resultado verificado** al regenerar `colegio_real.json`:
- Las 6 ofertas "Minor" salen, cada una con aviso explícito.
- 1°/2° medio pasa de 46 a **exactamente 42** bloques/semana (38 regular +
  4 de la Optativa real), calzando al bloque con `max_bloques_dia`
  (9+9+9+9+6=42) — **sin necesidad de ningún concepto de "libre
  disposición" para este nivel**, era enteramente la Electiva mal aplicada.
- 289 tests siguen pasando. `chequeo_factibilidad_necesaria`: OK.

Todo esto quedó documentado en `sugerencias_y_cambios.md` §1.5 (el cambio)
y §2.2 actualizado (RCP.02: ya no hay sobrecupo en 1°/2°, sigue abierta la
pregunta de si 3°/4° medio necesita su propia versión de RCP.02 por la
mecánica de `grupo_simultaneidad` de Plan Diferenciado).

## 4. Estado actual — qué queda pendiente

En orden de lo último discutido:

1. **RCP.02 en 3°/4° medio**: `demanda_franjas` ahí sigue muy por sobre el
   tope semanal (126 vs 42), pero es esperable — Plan Diferenciado suma los
   3 grupos G1/G2/G3 completos aunque el estudiante solo cursa uno de cada
   grupo (mecánica de `grupo_simultaneidad`, no una demanda real por
   estudiante). Falta decidir si RCP.02 necesita una fórmula distinta para
   3°/4° medio (demanda "ajustada por simultaneidad" en vez de suma cruda),
   y si vale la pena usar el dato sin usar "Bloques habilitados para
   clases" (columna real, distinta de "Máximo de bloques de clases", que
   ya se usa para RJE.01) para esto. **Sigue sin implementarse código** —
   todo este hilo fue análisis puro, por pedido explícito del usuario
   ("hagamos un análisis, sin código").
2. **RLD.06** sigue blanda — sugerencia documentada (agregar "distancia a
   un recreo" como criterio secundario en `_elegir_color`), no implementada.
3. **Bug cosmético "(en blanco)" en Sección** de ofertas no regulares —
   confirmado sin impacto funcional, prioridad baja, no abordado.
4. **`del_modelo_al_codigo.html`** — artifact publicado con conteos
   desactualizados (24/5/2), archivo local borrado por el usuario. No se ha
   pedido reconstruirlo/republicarlo.
5. Verificar con el colegio/profesor si conviene completar las 3 filas de
   Habilitaciones que faltan (2 ofertas "Minor" que salieron del problema
   igual las tenían incompletas, y "Plan diferenciado G3 - Física") — dato
   menor, no bloqueante.

## 5. Cómo verificar el estado actual

```bash
cd src
python -m pytest ../tests/ -q                                    # 289 tests, deberían pasar todos
python -m problem.horarios_escolares.convertir_excel_fases       # regenera colegio_real.json con todos los fixes
```

## 6. Estilo de trabajo acordado en esta sesión (para la próxima)

- La meta es cumplir el documento de restricciones **tal cual está
  escrito**. Cuando el dato real no calza con lo que el documento define,
  se ajusta el **dato de entrada** (excluir/filtrar), no se estira la
  restricción para acomodar el dato.
- Cambios de código solo tras **evidencia real** sobre `colegio_real.json`
  (no solo el toy `instancia_ejemplo()`) — varias veces un fix que se veía
  suficiente en el ejemplo pequeño resultó insuficiente contra el dato real
  completo (ej. RLD.02 paso 1).
- Cuando algo es una decisión de diseño/semántica (no una lectura directa
  de dato), se para y se pregunta antes de escribir código — no se inventa
  una regla nueva.
- Todo cambio y toda sugerencia quedan documentados en
  `sugerencias_y_cambios.md`, con evidencia antes/después, no solo la
  afirmación de que se arregló.
