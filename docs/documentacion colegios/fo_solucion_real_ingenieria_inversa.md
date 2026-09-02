# FO de la solución real del colegio (ingeniería inversa) — 26-ago-2026

## Qué es esto

El profesor comparte, en el Excel `00 - Programación Cursos + Remuneracion
- 2026 - v21.xlsm`, el horario que el colegio **ya usa en producción**
(hoja `PARRILLA SEMANAL POR CURSO`, más `Optativos`/`Electivos` para las
franjas). Ese horario nunca pasó por nuestro solver — es la solución de
referencia que el colegio arma a mano.

Para tener un valor de función objetivo (FO) contra el cual comparar
nuestras corridas de SBOA, se hizo **ingeniería inversa**: se reconstruyó
esa solución real como si fuera la salida del decodificador (mismas
estructuras `ResultadoConstruccion`/`GrupoB` que usa `decoder.py`) y se le
aplicó exactamente la misma función `objetivo.evaluar()` que usa el
solver — sin tocar el código de evaluación, para que el número sea
comparable en igualdad de condiciones.

**Método** (sin ejecutar el solver — solo lectura de datos y una llamada
directa a `evaluar()`):
1. Se extrajo, para los 8 cursos de Enseñanza Media, el (día, bloque,
   asignatura, docente) real de `PARRILLA SEMANAL POR CURSO`, y el
   detalle de franjas (Optativa/Electivo) de las hojas `Optativos` /
   `Electivos`.
2. Se armaron los `Nodo` (regulares y de franja) de `colegio_real.json`
   con sus `bloques_asignados` puestos en los (día,orden) REALES —no
   decididos por Dsatur—, verificando que cada uno trajera exactamente
   la cantidad de bloques que el dato de origen espera.
3. Con eso se ensambló `ocupacion_docente`, `ocupacion_curso` y `grilla`
   (mismo criterio que usa `colorear_dsatur` para Jefatura/Minor, que ya
   son deterministas y no hizo falta reconstruir).
4. Se llamó `completar.completar_grupo_b()` (recreo/colación) y
   `objetivo.evaluar()` sobre esa reconstrucción — las mismas funciones
   que usa el decodificador real, sin modificar nada.

**Validación de la reconstrucción**: 0 avisos — cada carga regular y cada
franja trajo exactamente la cantidad de bloques/semana que
`colegio_real.json` espera (consistente con la verificación 88/88 de la
sesión anterior).

---

## El valor

| | |
|---|---|
| **`fitness` (FO)** | **50.235** |
| `factible` | **False** (ver detalle abajo — no es un límite del método, es que el propio horario real no cumple 100% las reglas formalizadas) |
| Perm^Fis (permanencia física real) | 27.360 |
| Penalización dura | 18.000 |
| Penalización blanda (RPE) | 4.875 |

### Por qué `factible=False` — 3 hallazgos reales, no errores de reconstrucción

1. **RLD.03 (colación docente) — 8 docentes sin colación posible**: Andrés
   Hernández (Lunes), Camilo Aguilera (Miércoles), Daisy Aguirre
   (Viernes), Daniela Guzmán (Viernes), Lucca Bruna (Viernes), Ramón
   Neyra (Viernes), Raphael Menares (Miércoles y Jueves). Es decir, según
   nuestra definición exacta de RLD.03 (racha continua ≥300 min sin
   ningún hueco en Bloque 7/8), el horario real del colegio deja a estos
   8 docentes sin un descanso que califique — 16.000 de penalización
   (2.000 × 8).
2. **RJE.02 (colación estudiantil) — 1 caso**: 1MB el Martes queda sin
   colación posible — 2.000 de penalización.
3. **RLE.06 (disponibilidad)** — Ana Coronado (Lunes, Bloque 7) y Luis
   Alfaro (Lunes, Bloque 8) dictan clase real en un bloque donde su
   disponibilidad declarada NO los marca disponibles. **Esto no es nuevo**
   — son los mismos 2 huecos de disponibilidad que ya se habían
   encontrado al revisar la entrada contra el Excel (ver
   `sugerencias_y_cambios.md`, verificación de disponibilidad docente).
   RLE.06 no suma penalización dura en `objetivo.py` (no está en la lista
   de duras que arma el fitness), así que no afecta el número de FO, pero
   sí aparece en la auditoría.

**Interpretación**: esto NO significa que el colegio "lo hace mal" —
significa que, al medirlo con el mismo rasero exacto que usamos para nuestro
solver, ni siquiera la solución real de referencia es "perfecta" bajo
esas reglas. Es información valiosa en sí misma: probablemente el colegio
tolera en la práctica que algunos docentes queden sin un colación tan
estrictamente definida, o compensa de otra forma que no está en el dato
que tenemos.

---

## Comparación contra la mejor corrida de SBOA (sugerencias_y_cambios.md §1.18)

| | Solución real (colegio) | SBOA (150 iter × 40 pob, 26-ago) |
|---|---|---|
| `factible` | False (8+1 violaciones) | **True** (0 violaciones) |
| `fitness` | 50.235 | **33.740** |
| Perm^Fis | 27.360 | 26.830 |
| Penalización dura | 18.000 | **0** |
| Penalización blanda | 4.875 | 6.910 |

**Lectura**: el Perm^Fis (el costo físico real, sin penalizaciones) es
prácticamente igual entre ambas (27.360 vs 26.830 — la de SBOA incluso un
poco más baja) — es decir, en términos de cuánto tiempo real pasan los
docentes en el colegio, nuestra solución es tan buena como la real. La
diferencia grande en `fitness` (50.235 vs 33.740) viene enteramente de
que la solución real "real" no cumple RLD.03/RJE.02 tan estrictamente
como los exige el modelo formal, mientras que la de SBOA sí. En
penalización blanda (preferencias RPE, compactación) el colegio real es
algo mejor (4.875 vs 6.910) — margen razonable de mejora para SBOA ahí.

**Conclusión práctica**: **33.740 (con `factible=True`) es, hoy, mejor
número de referencia que los 50.235 de la solución real** — no porque el
colegio lo haga mal, sino porque el colegio no está optimizando
exactamente la misma función objetivo que se le pidió al solver (RLD.03
tal como está definida formalmente es más estricta que lo que el colegio
aparentemente tolera en la práctica). Como valor de "óptimo esperado" para
comparar corridas futuras, lo más justo es usar el **Perm^Fis real
(~27.000-27.400)** como referencia de costo físico, y `fitness ≈ 33.000-
34.000` como referencia de una solución BUENA y 100% factible bajo
nuestras reglas — no los 50.235, que castiga violaciones que el propio
colegio también tiene.

---

## Actualización 27-ago-2026 — GWO y WOA (otro equipo/PC, 1500 iter × 40 pob)

El equipo corrió GWO y WOA (3 corridas cada una) sobre la misma instancia
(`colegio_real`, dim=125 — mismos 8 cursos/30 docentes/88 cargas/7
franjas que usamos nosotros) con **1500 iteraciones** (10× las 150 que
usó nuestra corrida de SBOA de §1.18) — nota importante: no es una
comparación en igualdad de condiciones de presupuesto, solo de resultado
final. Se recuperaron los 6 vectores solución y se recodificaron con nuestro
código actual (`decodificar()`); el fitness recalculado coincidió EXACTO
con el guardado en la BD del otro equipo en los 6 casos — confirma que
ambos códigos evalúan igual, la comparación es válida.

| MH | fitness | factible | Perm^Fis | penalización blanda |
|---|---|---|---|---|
| GWO | 30.320 | ✅ True | 25.810 | 4.510 |
| GWO | 31.190 | ✅ True | **24.905** | 6.285 |
| GWO | 31.260 | ✅ True | 26.545 | 4.715 |
| WOA | 34.155 | ✅ True | 27.455 | 6.700 |
| WOA | 35.860 | ❌ False (RJE.02: 1 curso sin colación) | 28.015 | 5.845 |
| WOA | 36.190 | ❌ False (RJE.02: 1 curso sin colación) | 29.180 | 5.010 |

**Lecturas**:
- **GWO, 3/3 factible**, y con el mejor Perm^Fis visto hasta ahora en
  toda la sesión (24.905 — más bajo que SBOA, más bajo que la propia
  solución real del colegio en 27.360). Con 10× más presupuesto que
  nuestra corrida de SBOA, encontró una solución genuinamente mejor.
- **WOA, 1/3 factible** — las otras 2 fallan por la MISMA restricción que
  seguía sin resolverse en nuestras propias pruebas (RJE.02, colación
  estudiantil — ver sugerencias_y_cambios.md §1.13/§1.17): confirma que
  no es un problema exclusivo de SBOA ni algo que más iteraciones por sí
  solas resuelvan siempre — es una limitación real de la heurística de
  construcción (Nivel 2) que ninguna metaheurística puede "arreglar"
  después, porque el decodificador ya construyó el horario antes de que
  la metaheurística evalúe el vector.
- **Antes de concluir "GWO le gana a SBOA"**: falta correr SBOA con el
  MISMO presupuesto (1500×40) para que la comparación sea justa — hoy
  solo sabemos que GWO con más presupuesto encontró algo mejor que SBOA
  con menos presupuesto, no cuál algoritmo es mejor en igualdad de
  condiciones.

**Valor de referencia actualizado**: con este resultado, **Perm^Fis
≈ 24.900-25.000** pasa a ser el mejor piso real conocido (mejor que el
colegio real, mejor que SBOA) — vale la pena usarlo como el nuevo target
a batir.

---

## Cómo reproducirlo

El script no quedó como parte del repo (fue un análisis puntual, ver
`nucleo/objetivo.evaluar`, `nucleo/completar.completar_grupo_b`, y
`nucleo/construccion.Nodo`/`ResultadoConstruccion` para las piezas que
usa). Si hace falta repetirlo (por ejemplo, tras un cambio de datos o de
`colegio_real.json`), el método es el de la sección "Qué es esto" de
arriba — tomaría de nuevo leer `PARRILLA SEMANAL POR CURSO` +
`Optativos`/`Electivos` del Excel `00 - Programación...xlsm` y rearmar
los `Nodo` con sus bloques reales.
