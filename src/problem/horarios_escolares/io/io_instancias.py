"""
Serialización de instancias (Instancia <-> JSON)
===================================================
Formato de archivo de instancia para el dominio ``H_E``,
análogo en propósito al formato OR-Library de las instancias ``scpNN.txt``
que usaban los dominios SCP/USCP de este mismo framework — pero en JSON,
porque nuestros "conjuntos" son heterogéneos (docentes, cursos, periodos,
cargas) y no una única matriz de cobertura.

Estructura del archivo (ver ``Instances/he01.json`` como ejemplo mínimo;
``Instances/colegio_real.json`` para uno con jefatura/jornada/franjas):

    {
      "nombre": "he01",
      "descripcion": "...",
      "dias": ["Lunes", "Martes", "Miércoles"],
      "periodos": [{"orden": 1, "tipo": "clase", "nombre": "Bloque 1", "duracion_min": 45}, ...],
      "docentes": [{"nombre": "Juan Pérez", "disponibilidad": {"Lunes": [1,2,4,5], ...},
                    "jornada_contractual_min": 1200}, ...],
      "cursos": [{"codigo": "1MA", "nombre": "1° medio A",
                  "max_bloques_dia": {"Lunes": 7, ...},
                  "requiere_colacion_est": {"Lunes": true, ...}}, ...],
      "cargas": [{"curso": "1MA", "asignatura": "Matemáticas", "bloques_semanales": 4,
                   "habilitados": ["Juan Pérez"]}, ...],
      "jefatura": {"1MA": "María Soto", ...},
      "ofertas_no_regulares": [{"agrupamiento": "1M-Opt", "grupo_simultaneidad": "1M-Opt",
                                 "modalidad": "Optativa", "cursos": ["1MA", "1MB"],
                                 "asignatura": "Optativa - Artes", "seccion": "Sección 1",
                                 "docente": "Lucía Tapia", "bloques_semanales": 2,
                                 "habilitados": ["Lucía Tapia"]}, ...],
      "theta_colacion_doc_min": 300,
      "duracion_colacion_doc_min": 45,
      "periodos_colacion_doc": [1,2,4,5,6,8,9],
      "periodos_colacion_est": [4],
      "jornada_max_legal_min": 2640,
      "psi_proporcion_lectiva": 0.65,
      "max_permanencia_diaria_min": 600,
      "recreo_min_por_hora_pedagogica": 4,
      "minutos_hora_pedagogica": 45,
      "asignaturas_alta_carga": ["Matemáticas", "Lenguaje"],
      "periodos_manana": [1, 2, 4, 5, 6],
      "dias_min_por_bloques": {"2": 1, "3": 2, "4": 2, "5": 3},
      "min_run_preferido": 2,
      "max_run_preferido": 2,
      "no_lectivo_min_preferido": 90,
      "asignaturas_en_pares": ["Matemáticas", "Lenguaje", "Religión"],
      "asignaturas_comodin_pares": ["Religión"],
      "franjas_en_pares": true
    }

``disponibilidad`` de un docente se describe por LISTA de órdenes de período
disponibles por día (más compacto y legible que el diccionario booleano
completo que usa la dataclase ``Docente`` en memoria); el (des)armado es
responsabilidad de este módulo. Todos los campos nuevos son opcionales: si
faltan, se usan los defaults de la dataclase ``Instancia`` (jefatura/ofertas
vacías, jornada_contractual_min=None por docente) — instancias viejas
(he01..he05 generadas antes de RCP.03-05/RLD/RPE) se siguen cargando igual.
"""

import json
import os
from typing import List

from problem.horarios_escolares.instancia import (
    AsignacionFija,
    CargaCurricular,
    Curso,
    Docente,
    Instancia,
    OfertaNoRegular,
    Periodo,
)


def instancia_a_dict(instancia: Instancia) -> dict:
    docentes = []
    for nombre, docente in instancia.docentes.items():
        disponibilidad = {}
        for (dia, orden), disp in docente.disponibilidad.items():
            if disp:
                disponibilidad.setdefault(dia, []).append(orden)
        for dia in disponibilidad:
            disponibilidad[dia].sort()
        entrada = {"nombre": nombre, "disponibilidad": disponibilidad}
        if docente.jornada_contractual_min is not None:
            entrada["jornada_contractual_min"] = docente.jornada_contractual_min
        if docente.horas_no_lectivas_semanales_min is not None:
            entrada["horas_no_lectivas_semanales_min"] = docente.horas_no_lectivas_semanales_min
        docentes.append(entrada)

    cursos = []
    for codigo, curso in instancia.cursos.items():
        cursos.append({
            "codigo": codigo,
            "nombre": curso.nombre,
            "max_bloques_dia": curso.max_bloques_dia,
            "requiere_colacion_est": curso.requiere_colacion_est,
        })

    cargas = [
        {
            "curso": c.curso,
            "asignatura": c.asignatura,
            "bloques_semanales": c.bloques_semanales,
            "habilitados": list(c.habilitados),
        }
        for c in instancia.cargas
    ]

    ofertas_no_regulares = [
        {
            "agrupamiento": o.agrupamiento,
            "grupo_simultaneidad": o.grupo_simultaneidad,
            "modalidad": o.modalidad,
            "cursos": list(o.cursos),
            "asignatura": o.asignatura,
            "seccion": o.seccion,
            "docente": o.docente,
            "bloques_semanales": o.bloques_semanales,
            "habilitados": list(o.habilitados),
        }
        for o in instancia.ofertas_no_regulares
    ]

    periodos = [
        {"orden": p.orden, "tipo": p.tipo, "nombre": p.nombre, "duracion_min": p.duracion_min}
        for p in instancia.periodos
    ]

    asignaciones_fijas = [
        {
            "cursos": list(af.cursos),
            "dia": af.dia,
            "orden": af.orden,
            "asignatura": af.asignatura,
            "docente": af.docente,
        }
        for af in instancia.asignaciones_fijas
    ]

    return {
        "dias": instancia.dias,
        "periodos": periodos,
        "docentes": docentes,
        "cursos": cursos,
        "cargas": cargas,
        "jefatura": dict(instancia.jefatura),
        "ofertas_no_regulares": ofertas_no_regulares,
        "asignaciones_fijas": asignaciones_fijas,
        "theta_colacion_doc_min": instancia.theta_colacion_doc_min,
        "duracion_colacion_doc_min": instancia.duracion_colacion_doc_min,
        "periodos_colacion_doc": list(instancia.periodos_colacion_doc),
        "periodos_colacion_est": list(instancia.periodos_colacion_est),
        "jornada_max_legal_min": instancia.jornada_max_legal_min,
        "psi_proporcion_lectiva": instancia.psi_proporcion_lectiva,
        "max_permanencia_diaria_min": instancia.max_permanencia_diaria_min,
        "recreo_min_por_hora_pedagogica": instancia.recreo_min_por_hora_pedagogica,
        "minutos_hora_pedagogica": instancia.minutos_hora_pedagogica,
        "asignaturas_alta_carga": list(instancia.asignaturas_alta_carga),
        "periodos_manana": list(instancia.periodos_manana),
        "dias_min_por_bloques": {str(k): v for k, v in instancia.dias_min_por_bloques.items()},
        "min_run_preferido": instancia.min_run_preferido,
        "max_run_preferido": instancia.max_run_preferido,
        "no_lectivo_min_preferido": instancia.no_lectivo_min_preferido,
        "asignaturas_en_pares": list(instancia.asignaturas_en_pares),
        "asignaturas_comodin_pares": list(instancia.asignaturas_comodin_pares),
        "franjas_en_pares": instancia.franjas_en_pares,
    }


def dict_a_instancia(data: dict) -> Instancia:
    dias: List[str] = data["dias"]

    periodos = [
        Periodo(orden=p["orden"], tipo=p["tipo"], nombre=p["nombre"], duracion_min=p["duracion_min"])
        for p in data["periodos"]
    ]

    docentes = {}
    for d in data["docentes"]:
        disponibilidad = {
            (dia, orden): True
            for dia, ordenes in d.get("disponibilidad", {}).items()
            for orden in ordenes
        }
        docentes[d["nombre"]] = Docente(
            nombre=d["nombre"],
            disponibilidad=disponibilidad,
            jornada_contractual_min=d.get("jornada_contractual_min"),
            horas_no_lectivas_semanales_min=d.get("horas_no_lectivas_semanales_min"),
        )

    cursos = {}
    for c in data["cursos"]:
        cursos[c["codigo"]] = Curso(
            codigo=c["codigo"],
            nombre=c["nombre"],
            max_bloques_dia=c.get("max_bloques_dia", {}),
            requiere_colacion_est=c.get("requiere_colacion_est", {}),
        )

    cargas = [
        CargaCurricular(
            curso=c["curso"],
            asignatura=c["asignatura"],
            bloques_semanales=c["bloques_semanales"],
            habilitados=tuple(c["habilitados"]),
        )
        for c in data["cargas"]
    ]

    ofertas_no_regulares = [
        OfertaNoRegular(
            agrupamiento=o["agrupamiento"],
            grupo_simultaneidad=o["grupo_simultaneidad"],
            modalidad=o["modalidad"],
            cursos=tuple(o["cursos"]),
            asignatura=o["asignatura"],
            seccion=o["seccion"],
            docente=o["docente"],
            bloques_semanales=o["bloques_semanales"],
            habilitados=tuple(o.get("habilitados", ())),
        )
        for o in data.get("ofertas_no_regulares", [])
    ]

    asignaciones_fijas = [
        AsignacionFija(
            cursos=tuple(af["cursos"]),
            dia=af["dia"],
            orden=af["orden"],
            asignatura=af["asignatura"],
            docente=af["docente"],
        )
        for af in data.get("asignaciones_fijas", [])
    ]

    kwargs = dict(
        dias=dias,
        periodos=periodos,
        docentes=docentes,
        cursos=cursos,
        cargas=cargas,
        jefatura=dict(data.get("jefatura", {})),
        ofertas_no_regulares=ofertas_no_regulares,
        asignaciones_fijas=tuple(asignaciones_fijas),
        theta_colacion_doc_min=data.get("theta_colacion_doc_min", 300),
        duracion_colacion_doc_min=data.get("duracion_colacion_doc_min", 45),
        periodos_colacion_doc=tuple(data.get("periodos_colacion_doc", [])),
        periodos_colacion_est=tuple(data.get("periodos_colacion_est", [])),
        asignaturas_alta_carga=tuple(data.get("asignaturas_alta_carga", ())),
        periodos_manana=tuple(data.get("periodos_manana", ())),
        asignaturas_en_pares=tuple(data.get("asignaturas_en_pares", ())),
        asignaturas_comodin_pares=tuple(data.get("asignaturas_comodin_pares", ())),
        franjas_en_pares=bool(data.get("franjas_en_pares", False)),
    )
    # El resto de los parámetros normativos/blandos solo se pasan si están
    # presentes, para no pisar los defaults de la dataclase con None.
    for clave in (
        "jornada_max_legal_min", "psi_proporcion_lectiva", "max_permanencia_diaria_min",
        "recreo_min_por_hora_pedagogica", "minutos_hora_pedagogica",
        "min_run_preferido", "max_run_preferido", "no_lectivo_min_preferido",
    ):
        if clave in data:
            kwargs[clave] = data[clave]
    if "dias_min_por_bloques" in data:
        kwargs["dias_min_por_bloques"] = {int(k): v for k, v in data["dias_min_por_bloques"].items()}

    return Instancia(**kwargs)


def guardar_instancia_json(instancia: Instancia, ruta: str, nombre: str = "", descripcion: str = "") -> None:
    payload = {"nombre": nombre, "descripcion": descripcion}
    payload.update(instancia_a_dict(instancia))
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=False)


def cargar_instancia_json(ruta: str) -> Instancia:
    with open(ruta, "r", encoding="utf-8") as f:
        data = json.load(f)
    return dict_a_instancia(data)


def resumen(instancia: Instancia) -> str:
    """Línea corta tipo 'filas x columnas' (como en SCP), para logging/BD."""
    n_bloques_clase = len([p for p in instancia.periodos if p.tipo == "clase"])
    n_franjas = len({o.grupo_simultaneidad for o in instancia.ofertas_no_regulares})
    extra = f" · {n_franjas} franjas" if n_franjas else ""
    return (
        f"{len(instancia.cursos)} cursos · {len(instancia.docentes)} docentes · "
        f"{len(instancia.cargas)} cargas{extra} · {len(instancia.dias)} días x "
        f"{n_bloques_clase} bloques"
    )


def listar_instancias(directorio: str) -> List[str]:
    """Nombres (sin extensión) de todos los .json en ``directorio``, ordenados."""
    if not os.path.isdir(directorio):
        return []
    return sorted(
        os.path.splitext(f)[0] for f in os.listdir(directorio) if f.endswith(".json")
    )
