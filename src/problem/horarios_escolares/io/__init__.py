"""
Entrada/salida — serialización y presentación del horario
==============================================================
Todo lo que traduce una ``Instancia``/grilla ya resuelta hacia y desde
formatos externos: JSON (formato de instancia del framework, análogo a los
``scpNN.txt`` de SCP/USCP) y vistas legibles del horario (consola y Excel).
No participa del pipeline de decodificación (ver ``..nucleo``) — solo lee o
escribe su resultado.

    io_instancias.py    Instancia <-> JSON (formato de archivo de instancia)
    vistas.py           grilla + grupo_b -> texto de consola (por docente/curso)
    exportar_excel.py   igual que vistas.py, pero a .xlsx con color por tipo de bloque

Nota: ``convertir_excel_fases.py`` (el conversor del Excel REAL del colegio
a instancia JSON) queda a propósito en el nivel superior del paquete, no
acá — es un punto de entrada de CLI (``python -m
problem.horarios_escolares.convertir_excel_fases``), igual que
``demo.py``/``generar_horarios.py``/etc.
"""
