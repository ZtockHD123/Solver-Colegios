"""
Horarios Escolares — dominio de problema
=========================================
Implementación del problema de programación de horarios escolares descrito en
``docs/documentacion colegios/Documentacion_Proyecto.md (Parte II)`` y ``Documentacion_Proyecto.md (Parte II, §5.5)``, siguiendo la
estrategia de construcción (matching + Dsatur + codificación por prioridades)
razonada en ``docs/documentacion colegios/Documentacion_Proyecto.md (Parte III)`` (§6, §7).

Este paquete NO depende de la base de datos ni del pipeline de experimentos:
solo modela la instancia y el decodificador (vector de prioridades → horario).
El ``DomainManager`` que lo conecta al framework de metaheurísticas vive en
``src/solver/domain_managers/horarios_escolares.py``.

Alcance actual — las 31 restricciones del modelo (RLE, RCP, RJE, RLD, RPE)
están implementadas. Ver ``docs/documentacion colegios/solverImplementacion.md``
para el detalle completo (arquitectura, mapeo restricción -> código, cómo
correr y verificar). Resumen del pipeline:
    - Nivel 1 (¿quién dicta qué?): asignaturas regulares (matching) +
      Orientación forzada al profesor jefe (RLE.08).
    - Nivel 1.5: nodos de franja para Optativa/Electiva/Plan Diferenciado
      (RCP.03/04/05), agrupados por grupo de simultaneidad.
    - Nivel 2 (¿cuándo?): regulares + franjas vía Dsatur, en un solo grafo
      de conflictos.
    - Nivel 2.5: recreo docente (RLD.04), colación docente (RLD.03),
      colación estudiantil (RJE.02).
    - Nivel 3 (Grupo C + FO): permanencia física semanal (FO real del
      modelo) + jornada laboral docente (RLD.01/02/05/06).
    - Preferencias blandas (RPE.02-05) suman una penalización chica al
      fitness, sin afectar factibilidad.
"""
