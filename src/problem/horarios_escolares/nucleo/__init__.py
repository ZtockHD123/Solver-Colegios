"""
Núcleo del solver — pipeline de decodificación y verificación
=================================================================
Todo lo que convierte un vector de prioridades ``[0,1]^dim`` en un horario
y un fitness (Documentacion_Proyecto.md (Parte III) §3.2, §6.1-6.6), más el
auditor que verifica el resultado restricción por restricción. Para el
modelo de datos de entrada (Instancia/Docente/Curso/...), ver
``problem.horarios_escolares.instancia`` (nivel superior, no acá).

Orden de lectura recomendado (sigue el pipeline real, ver ``decoder.py``):

    1. construccion.py       Nivel 1 (matching docente) + Nivel 2 (Dsatur)
    2. completar.py          Nivel 2.5 — recreo/colación docente y estudiantil
    3. jornada_laboral.py    RLD.01/02/05/06 — verificación tardía (Grupo C)
    4. rpe.py                RPE.02-05 — preferencias blandas
    5. objetivo.py           Grupo C + función objetivo real (Perm^Fis)
    6. decoder.py            orquesta 1-5 — ES el punto de entrada del pipeline
    7. auditoria.py          verificación restricción-por-restricción,
                              posterior al pipeline (diagnóstico, no optimización)

``decoder.decodificar(instancia, vector)`` es la función que usa el resto
del framework (``solver/domain_managers/horarios_escolares.py``) — el resto
de este paquete son sus piezas internas.
"""
