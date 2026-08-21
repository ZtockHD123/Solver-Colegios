# Mecánica del solver — de un vector a un horario

Complementa a [`mapa_restricciones.md`](./mapa_restricciones.md) (qué
restricción vive en qué archivo) y a
[`sugerencias_y_cambios.md`](./sugerencias_y_cambios.md) (qué se corrigió y
qué queda pendiente). Acá el foco es distinto: **cómo es que un número
entre 0 y 1, multiplicado por 131, termina siendo un horario real** — el
mecanismo que hace posible usar una metaheurística continua (SBOA) sobre
un problema que es, en el fondo, completamente discreto (qué docente, en
qué bloque, de qué curso).

---

## 1. El truco central: no se codifica el horario, se codifica una prioridad

La forma "obvia" de codificar este problema sería una variable binaria por
cada `(docente, curso, asignatura, día, bloque)` posible — literalmente
las variables `x` del modelo matemático (`Documentacion_Proyecto.md`). El
problema: con 30 docentes × 8 cursos × ~15 asignaturas × 5 días × 13
bloques, eso son cientos de miles de variables, y la inmensa mayoría de
las combinaciones al azar de esas variables **ni siquiera son un horario
válido** (dos clases del mismo docente a la vez, etc.). Una metaheurística
que explorara ese espacio directamente pasaría casi toda su búsqueda
descartando basura.

Este solver hace otra cosa: el vector que mueve la metaheurística **no es
el horario** — son *prioridades* que un algoritmo constructivo (Dsatur +
matching) traduce en un horario **siempre ejecutable**, nunca "inválido
sintácticamente". No hay que reparar variables binarias rotas; hay que
decidir, con las prioridades como guía, en qué orden y con qué preferencia
se van llenando los bloques.

```mermaid
flowchart LR
    V["vector x ∈ [0,1]^dim<br/>(lo que mueve SBOA)"] --> DEC["decoder.decodificar(instancia, x)<br/>Nivel 1 → 1.5 → 2 → 2.5 → 3"]
    DEC --> G["grilla + Diagnostico<br/>(SIEMPRE se produce algo,<br/>nunca 'inválido')"]
    G --> FIT["fitness = Perm_Fis<br/>+ penalización dura si algo faltó<br/>+ penalización blanda (preferencias)"]
    FIT -.->|"guía la siguiente<br/>posición de x"| V

    classDef space fill:#eef2ff,stroke:#6366f1,color:#1e1b4b
    classDef out fill:#f0fdf4,stroke:#16a34a,color:#14532d
    class V space
    class G,FIT out
```

`dim` no es arbitrario: para `colegio_real.json` es **131** = 30 (una
prioridad por docente, Nivel 1) + 88 (una por carga regular, Nivel 2) + 13
(una por grupo de simultaneidad Optativa/Electiva/Diferenciado, Nivel 2) —
ver `nucleo/decoder.py` → `dimension()`.

---

## 2. Cómo una prioridad se vuelve una decisión — dos mecanismos distintos

Esto es lo que hace que mover el vector *un poquito* produzca horarios
*parecidos* (no un horario completamente distinto cada vez) — la
propiedad que necesita cualquier metaheurística continua para poder
aprender algo de la búsqueda.

### Nivel 1 — la prioridad es un desempate ponderado

`construccion.asignar_docentes` recorre las cargas (las más restringidas
primero) y para cada una elige, entre los docentes habilitados, el de
mayor puntaje:

```
score = prioridad_docente[d] − 0.15 × bloques_ya_asignados[d]
```

La prioridad dice "qué tanto preferir a este docente"; el término de carga
ya asignada empuja a repartir el trabajo en vez de saturar a uno solo. Un
vector `x` con `prioridad_docente["Juan Pérez"] = 0.9` va a preferirlo
fuerte mientras tenga hueco; si ya está cargado, otro docente empieza a
ganarle aunque tenga menor prioridad nominal.

### Nivel 2 — la prioridad es un índice sobre una lista ordenada

Acá está el mecanismo más importante para entender el espacio de búsqueda.
`construccion._elegir_color` arma la lista de bloques candidatos válidos
para un nodo, la **ordena** por compactación (qué tan cerca queda de otros
bloques ya asignados del mismo docente), y usa la prioridad como **índice**
sobre esa lista ya ordenada:

```python
candidatos_ordenados = sorted(candidatos, key=...)  # mejor primero
idx = min(n - 1, int(prioridad * n))
return candidatos_ordenados[idx]
```

`prioridad=0.0` → el candidato más compacto (bueno para minimizar
`Perm_Fis`). `prioridad=1.0` → el peor de los válidos, pero **igual
válido** — nunca un bloque que rompa RLE.01/02/06 o RJE.01, esos ya fueron
filtrados antes por `_candidatos_validos`. Mover la prioridad de 0.85 a
0.87 puede no cambiar nada (mismo índice); moverla de 0.85 a 0.3 sí cambia
qué bloque se elige, pero el resultado sigue siendo una grilla 100%
consistente.

Esto es lo que hace que el espacio de búsqueda, aunque el resultado final
sea discreto (una grilla), se comporte "suave" para una metaheurística
continua: vectores cercanos tienden a producir horarios parecidos, no
completamente distintos al azar.

---

## 3. El espacio de búsqueda

- **Dominio**: el hipercubo `[0,1]^dim` — para `colegio_real`, `[0,1]^131`.
- **Cada punto del hipercubo es válido como ENTRADA** — no hay puntos
  "prohibidos"; `repair()` (heredado de `BaseDomainManager`) es solo un
  `clip` a `[0,1]`, nada más — ver `base_domain.py`.
- **No todo punto produce un horario 100% factible** — la construcción es
  heurística (Dsatur + matching + reparación local), no un solver exacto.
  Si un nodo se queda sin candidatos válidos, ese bloque queda
  `bloques_sin_ubicar` y se penaliza fuerte
  (`PENALIZACION_BLOQUE_SIN_UBICAR = 10_000` en `nucleo/objetivo.py`) —
  pero el decoder **igual termina** y devuelve un `Diagnostico` completo.
- **Consecuencia clave**: la infactibilidad no es una pared que corta la
  búsqueda — es una **pendiente empinada** en el fitness. La
  metaheurística no "rechaza" vectores infactibles, los ve simplemente
  como puntos con fitness muy alto (malo) y, con las iteraciones, tiende a
  alejarse de esas zonas — por eso instancias grandes/ajustadas
  (`colegio_real`) necesitan más iteraciones: no porque el espacio tenga
  paredes, sino porque la "cuesta" hacia una región factible es larga.

---

## 4. Movimiento de la población — SBOA paso a paso

`solver/metaheuristics/Codes/SBOA.py` (`iterarSBOA`) — Secretary Bird
Optimization Algorithm. Cada iteración tiene 3 fases posibles según en qué
tercio del total de iteraciones esté parada, más un paso de "escape" que
corre siempre:

```mermaid
flowchart TD
    P["población actual<br/>(pop_size × dim)"] --> PHASE{"¿en qué tercio<br/>va la iteración?"}
    PHASE -->|"iter < maxIter/3<br/>(primer tercio)"| S1["🔎 Búsqueda de presas<br/>X = pop + (pop_a − pop_b) · R<br/>— exploración amplia"]
    PHASE -->|"maxIter/3 ≤ iter < 2·maxIter/3<br/>(tercio medio)"| S2["🎯 Aproximación<br/>X = mejor + exp((iter/maxIter)⁴) · (RB−0.5) · (mejor−pop)<br/>— se acerca al mejor, cada vez más fuerte"]
    PHASE -->|"iter ≥ 2·maxIter/3<br/>(último tercio)"| S3["⚡ Ataque (vuelo de Lévy)<br/>X = mejor + CF · pop · Lévy(dim)<br/>— ajuste fino, pasos largos ocasionales"]
    S1 --> DEC["fo(X) = decodificar(instancia, X)<br/>— pipeline COMPLETO Nivel 1→3, por cada individuo"]
    S2 --> DEC
    S3 --> DEC
    DEC --> CMP{"¿fitness nuevo ≤<br/>fitness actual del individuo?"}
    CMP -->|sí| KEEP["se queda con la posición nueva"]
    CMP -->|no| DISCARD["se queda como estaba<br/>(nunca empeora)"]
    KEEP --> ESC["+ paso de escape<br/>(mismo patrón greedy,<br/>corre SIEMPRE, toda iteración)"]
    DISCARD --> ESC
    ESC --> NEWPOP["población actualizada<br/>→ siguiente iteración"]

    classDef explore fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef exploit fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef refine fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    class S1 explore
    class S2 exploit
    class S3 refine
```

**Lectura en criollo, sin la fórmula:**

| Fase | Qué hace | Intención |
|---|---|---|
| 🔎 Búsqueda de presas | cada individuo salta hacia una combinación aleatoria de otros dos individuos de la población | explorar — recorrer el hipercubo ampliamente, sin foco todavía |
| 🎯 Aproximación | cada individuo se acerca al mejor encontrado hasta ahora, con un paso que crece con las iteraciones | convergencia — cada vez confía más en la mejor zona encontrada |
| ⚡ Ataque | pasos tipo "vuelo de Lévy" (mayormente cortos, ocasionalmente largos) alrededor del mejor, con un factor `CF` que se enfría con las iteraciones | afinar — refina cerca del óptimo sin quedar 100% estancado |
| 🛡️ Escape (toda iteración) | con 50% de probabilidad, o se acerca al mejor con un coeficiente que decae, o se aleja hacia un individuo al azar | evita que TODA la población colapse prematuro sobre un óptimo local |

**Detalle importante que no es obvio leyendo solo la fórmula**: cada
candidato `X[i]` se acepta o descarta **individuo por individuo**, greedy
(`if fitness_nuevo <= fitness[i]: population[i] = X[i]`) — nunca se
acepta un movimiento que empeore a ESE individuo puntual, aunque el resto
de la población sí pueda estar explorando zonas peores. Esto es lo que
hace que el fitness de la población, en conjunto, nunca "retroceda".

**Costo computacional, en concreto**: cada fase evalúa TODA la población
(`fo(X[i])` para cada `i`), y hay 2 fases por iteración (la de turno + el
escape) — eso son hasta `2 × pop_size` decodificaciones completas por
iteración. Con `pop=40` y `dim=131` (`colegio_real`), cada iteración
decodifica el pipeline completo hasta 80 veces — por eso el presupuesto
`iter × pop` importa tanto en instancias grandes (ver
`sugerencias_y_cambios.md` — el experimento real corrido con
`iter:100,pop:20` no alcanzó a converger del todo).

---

## 5. `best` no es lo mismo que "la mejor factible"

Ojo con esta distinción, porque confunde si no se aclara:

- **`best`** (el que usan las fórmulas de arriba como imán) es, en cada
  momento, simplemente el individuo con **menor fitness dentro de la
  población que se está siguiendo** — `domain.update_best()` en el loop
  de `demo.py`. Puede no ser factible todavía; es solo "el menos malo
  hasta ahora". SBOA lo persigue igual porque el fitness ya incorpora las
  penalizaciones duras, así que "menos malo" tiende hacia "más factible"
  con las iteraciones.
- **La mejor solución FACTIBLE** se rastrea aparte, dentro del propio
  dominio: `HorariosEscolaresDomainManager.evaluate()` guarda
  `_mejor_grilla`/`_mejor_diagnostico` únicamente cuando
  `resultado.diagnostico.factible` es `True` — es lo que
  `mejor_grilla_encontrada()` devuelve al final, y lo que realmente se
  exporta a Excel. Si ninguna evaluación en toda la corrida fue factible,
  esto queda en `None` — por eso `demo.py` avisa "ninguna solución
  factible encontrada" en vez de mostrar la mejor infactible.

```mermaid
flowchart LR
    subgraph LOOP["cada iteración"]
        EV["evaluate(x)<br/>decodifica x"] --> CHK{"¿factible?"}
        CHK -->|sí| GUARDA["¿mejor que la factible<br/>guardada hasta ahora?"] -->|sí| SAVE["guarda grilla/diagnóstico<br/>(esto es lo que se exporta)"]
        CHK -->|no| DESCARTA["fitness se reporta igual<br/>(con penalización),<br/>pero NO se guarda como resultado"]
    end
```

---

## 6. Qué falta para cumplir las 31 restricciones tal cual el documento

Resumen accionable — el detalle completo, con números y el porqué de cada
decisión, está en `sugerencias_y_cambios.md`. Orden sugerido si se retoma:

| Prioridad | Restricción | Qué falta | Esfuerzo estimado |
|---|---|---|---|
| 1 | RCP.02 (libre disposición) | Decidir la semántica exacta con el equipo — el dato candidato ya está identificado ("Bloques habilitados" vs "Máximo de bloques" en el Excel), falta solo la decisión + el chequeo | Bajo-medio: 1 campo nuevo en `Curso` + 1 condición en `chequeo_factibilidad_necesaria` |
| 2 | RLD.06 (recreo mínimo) | Requiere que `construccion._elegir_color` prefiera activamente bloques pegados a un recreo para docentes de carga liviana — cambio de heurística, no de dato | Medio: tocar la función de selección de candidatos + revalidar con la suite completa |
| 3 | Confirmar RLE.08 extendido | Verificar si el documento fuente completo (fuera de este extracto) define "Jefatura"/Bloque 0 en la sección de conjuntos/parámetros — si no, dejarlo documentado como decisión de ingeniería (ya está) | Bajo: solo investigación, no código |
| — | Validación cruzada con "Colación docente" | Hoja real sin usar (84 filas: docente/día/duración) — buen candidato para un script de diagnóstico que compare contra lo que el solver determina, no para cambiar el mecanismo endógeno | Bajo: script nuevo, no toca el pipeline |

---

## 7. Referencias

- [`mapa_restricciones.md`](./mapa_restricciones.md) — las 31 restricciones, estado y archivo exacto.
- [`sugerencias_y_cambios.md`](./sugerencias_y_cambios.md) — qué se corrigió (con números antes/después) y qué queda como sugerencia.
- [`solverImplementacion.md`](./solverImplementacion.md) — documentación técnica completa, estructura de archivos.
- `nucleo/decoder.py`, `nucleo/construccion.py` — el código exacto detrás de todo lo de arriba.
- `metaheuristics/Codes/SBOA.py` — la implementación real de lo descrito en la sección 4.
