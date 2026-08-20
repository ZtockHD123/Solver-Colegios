"""
Test: Domain Registry
=====================
Valida que el Domain Registry funciona correctamente según la spec:
- Registro exitoso y funciones puras (register, get, get_all)
- Registro duplicado lanza ValueError
- Consulta de dominio inexistente lanza KeyError descriptivo
- DomainEntry con metadata completa
- Dominio sin inserter no produce error
- get_all retorna copia defensiva

Nota: actualmente no hay ningún dominio de problema registrado en el
framework (en transición hacia un nuevo dominio). Los tests de
auto-registro específicos de un dominio concreto se agregarán junto
con ese dominio.
"""

import importlib.util
import os

import pytest

# ── Import registry directamente (sin pasar por __init__.py) ─────────────────
# Esto evita que __init__.py dispare auto-registro de dominios concretos,
# que podrían importar dependencias pesadas.

_REGISTRY_PATH = os.path.join(
    os.path.dirname(__file__), "..", "src", "solver", "domain_managers", "registry.py"
)
_spec = importlib.util.spec_from_file_location(
    "solver.domain_managers.registry", os.path.abspath(_REGISTRY_PATH)
)
_registry_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_registry_mod)

# Extraer símbolos del módulo
DomainEntry = _registry_mod.DomainEntry
register = _registry_mod.register
get = _registry_mod.get
get_all = _registry_mod.get_all
_REGISTRY = _registry_mod._REGISTRY


# ── Tests de funciones puras (sin dependencias pesadas) ──────────────────────


class TestDomainEntryCreation:
    """DomainEntry se crea correctamente con valores por defecto."""

    def test_minimal_entry(self):
        entry = DomainEntry(
            domain_type="MOCK",
            config_key="mock",
            execute_experiment=lambda *a, **kw: None,
        )
        assert entry.domain_type == "MOCK"
        assert entry.config_key == "mock"
        assert entry.insert_instances is None
        assert entry.analysis_meta == {}
        assert entry.instance_dir is None
        assert entry.default_extra_params == ""

    def test_full_entry(self):
        inserter = lambda bd: None
        entry = DomainEntry(
            domain_type="FULL",
            config_key="full",
            execute_experiment=lambda *a, **kw: None,
            insert_instances=inserter,
            analysis_meta={"sub": "FULL", "uses_bin": False},
            instance_dir="./instances/",
            default_extra_params=",extra:1",
        )
        assert entry.insert_instances is inserter
        assert entry.analysis_meta["sub"] == "FULL"
        assert entry.instance_dir == "./instances/"
        assert entry.default_extra_params == ",extra:1"

    def test_entry_is_frozen(self):
        """DomainEntry es frozen dataclass — no se puede mutar."""
        entry = DomainEntry(
            domain_type="FROZEN",
            config_key="frozen",
            execute_experiment=lambda *a, **kw: None,
        )
        with pytest.raises(AttributeError):
            entry.domain_type = "CHANGED"

    def test_none_inserter_is_valid(self):
        """Un DomainEntry con insert_instances=None DEBE ser válido."""
        entry = DomainEntry(
            domain_type="NO_INSERTER",
            config_key="noi",
            execute_experiment=lambda *a, **kw: None,
            insert_instances=None,
        )
        assert entry.insert_instances is None


class TestRegistryFunctions:
    """Tests de register/get/get_all con entries de prueba aisladas."""

    @pytest.fixture(autouse=True)
    def _clean_registry(self):
        """Guarda y restaura el registry para aislar tests."""
        original = dict(_REGISTRY)
        yield
        _REGISTRY.clear()
        _REGISTRY.update(original)

    def _make_entry(self, dtype: str) -> DomainEntry:
        return DomainEntry(
            domain_type=dtype,
            config_key=dtype.lower(),
            execute_experiment=lambda *a, **kw: None,
        )

    def test_register_and_get(self):
        """GIVEN un entry WHEN register + get THEN retorna el mismo entry."""
        entry = self._make_entry("TEST_A")
        register(entry)
        retrieved = get("TEST_A")
        assert retrieved is entry

    def test_register_duplicate_raises_value_error(self):
        """GIVEN entry registrado WHEN register duplicado THEN ValueError."""
        entry = self._make_entry("TEST_DUP")
        register(entry)
        duplicate = self._make_entry("TEST_DUP")
        with pytest.raises(ValueError, match="ya está registrado"):
            register(duplicate)

    def test_get_nonexistent_raises_key_error(self):
        """GIVEN entry no registrado WHEN get THEN KeyError con mensaje descriptivo."""
        with pytest.raises(KeyError, match="no está registrado"):
            get("NONEXISTENT_DOMAIN")

    def test_key_error_lists_available_domains(self):
        """El KeyError DEBE listar los dominios disponibles."""
        entry = self._make_entry("LISTED")
        register(entry)
        with pytest.raises(KeyError, match="LISTED"):
            get("MISSING")

    def test_get_all_returns_dict(self):
        """get_all() retorna un diccionario."""
        result = get_all()
        assert isinstance(result, dict)

    def test_get_all_returns_copy(self):
        """get_all() DEBE retornar una copia, no la referencia interna."""
        entry = self._make_entry("COPY_TEST")
        register(entry)
        copy = get_all()
        original_len = len(copy)
        copy["FAKE"] = None
        assert len(get_all()) == original_len, (
            "Modificar get_all() NO debe afectar _REGISTRY"
        )

    def test_get_all_contains_registered(self):
        """get_all() DEBE contener todas las entries registradas."""
        e1 = self._make_entry("GA_1")
        e2 = self._make_entry("GA_2")
        register(e1)
        register(e2)
        all_domains = get_all()
        assert "GA_1" in all_domains
        assert "GA_2" in all_domains

    def test_get_empty_registry_key_error_shows_ninguno(self):
        """Si el registry está vacío, KeyError muestra '(ninguno)'."""
        _REGISTRY.clear()
        with pytest.raises(KeyError, match="ninguno"):
            get("ANYTHING")

