"""
Domain Managers package
========================
Contiene los domain managers concretos y el registry.

El auto-registro de dominios se dispara llamando a ``ensure_registered()``
o importando este paquete en un contexto que necesite el registry completo
(main.py, Scripts/). Importar sub-módulos individuales NO dispara el
auto-registro de otros dominios.

Para agregar un dominio nuevo:
    1. Implementar un DomainManager concreto (subclase de BaseDomainManager)
       en un módulo de este paquete, con su propio ``_register()`` al final.
    2. Importarlo aquí, dentro de ``ensure_registered()``.
"""

_registered = False


def ensure_registered():
    """Importa todos los domain modules para disparar su _register().

    Es idempotente: solo ejecuta los imports la primera vez.
    Los consumidores del registry (main.py, poblarDB.py, analisis.py, sqlite.py)
    DEBEN llamar a esta función antes de usar get()/get_all().
    """
    global _registered
    if _registered:
        return
    from solver.domain_managers import horarios_escolares  # noqa: F401 — dispara su _register()
    _registered = True
