"""Contratos territoriais neutros em relação ao país.

Os contratos representam dados já adquiridos e harmonizados. Eles não baixam
fontes nem substituem os formatos nacionais.
"""

from dataclasses import dataclass
from datetime import date
from typing import ClassVar
import math
import re


def _texto_obrigatorio(nome, valor):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} deve ser um texto não vazio.")
    return valor.strip()


def _lista_textos(nome, valores):
    """Normaliza uma string ou uma sequência de textos sem dividir strings em caracteres."""
    if isinstance(valores, str):
        valores = (valores,)
    try:
        resultado = tuple(_texto_obrigatorio(nome, item) for item in valores)
    except TypeError:
        raise ValueError(f"{nome} deve ser um texto ou uma sequência de textos.") from None
    return resultado


def _pais(valor):
    valor = _texto_obrigatorio("country_code", valor).upper()
    if not re.fullmatch(r"[A-Z]{2}", valor):
        raise ValueError("country_code deve usar exatamente duas letras.")
    return valor


def _periodo(valor):
    valor = _texto_obrigatorio("period", valor)
    if not re.fullmatch(r"\d{4}(?:-(?:0[1-9]|1[0-2]))?", valor) or int(valor[:4]) == 0:
        raise ValueError("period deve estar no formato AAAA ou AAAA-MM, com ano maior que zero.")
    return valor


def _data_iso(nome, valor):
    if valor is None:
        return None
    if not isinstance(valor, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        raise ValueError(f"{nome} deve estar no formato AAAA-MM-DD.")
    try:
        date.fromisoformat(valor)
    except ValueError:
        raise ValueError(f"{nome} deve estar no formato AAAA-MM-DD.") from None
    return valor


@dataclass(frozen=True)
class Territorio:
    """Unidade territorial identificada dentro de um país e versão."""

    country_code: str
    territory_id: str
    territory_name: str
    territory_type: str
    parent_territory_id: str | None = None
    territorial_version: str | None = None
    valid_from: str | None = None
    valid_to: str | None = None
    source: str | None = None
    code_system: str | None = None
    admin_level: str | None = None
    official_name: str | None = None

    @property
    def identity_key(self):
        """Identidade contextual; códigos iguais em países/sistemas distintos não colidem."""
        return (self.country_code, self.code_system, self.territory_id, self.territorial_version)

    def __post_init__(self):
        object.__setattr__(self, "country_code", _pais(self.country_code))
        for nome in ("territory_id", "territory_name", "territory_type"):
            object.__setattr__(self, nome, _texto_obrigatorio(nome, getattr(self, nome)))
        for nome in ("parent_territory_id", "territorial_version", "source", "code_system", "admin_level", "official_name"):
            valor = getattr(self, nome)
            if valor is not None:
                object.__setattr__(self, nome, _texto_obrigatorio(nome, valor))
        inicio = _data_iso("valid_from", self.valid_from)
        fim = _data_iso("valid_to", self.valid_to)
        if inicio and fim and inicio > fim:
            raise ValueError("valid_from não pode ser posterior a valid_to.")


def validar_hierarquia(territorios):
    """Valida referências parent e ciclos no registro territorial fornecido."""
    itens = tuple(territorios)
    if any(not isinstance(item, Territorio) for item in itens):
        raise TypeError("territorios deve conter apenas objetos Territorio.")
    por_codigo = {item.identity_key: item for item in itens}
    if len(por_codigo) != len(itens):
        raise ValueError("Há identidades territoriais duplicadas.")

    por_parent = {}
    for item in itens:
        if item.parent_territory_id is None:
            continue
        parent_key = (item.country_code, item.code_system, item.parent_territory_id,
                      item.territorial_version)
        if parent_key not in por_codigo:
            raise ValueError(
                f"Território pai {item.parent_territory_id!r} não encontrado "
                "no mesmo país, sistema de códigos e versão."
            )
        if item.parent_territory_id == item.territory_id:
            raise ValueError("Um território não pode ser pai de si próprio.")
        por_parent[item.identity_key] = parent_key

    visitados = set()
    em_visita = set()

    def visitar(chave):
        if chave in em_visita:
            raise ValueError("A hierarquia territorial contém um ciclo.")
        if chave in visitados:
            return
        em_visita.add(chave)
        pai = por_parent.get(chave)
        if pai is not None:
            visitar(pai)
        em_visita.remove(chave)
        visitados.add(chave)

    for chave in por_codigo:
        visitar(chave)
    return itens


@dataclass(frozen=True)
class Fluxo:
    """Contagem de eventos entre territórios, sem presumir pessoas únicas."""

    country_code: str
    residence_territory_id: str
    service_territory_id: str
    period: str
    event_type: str
    event_unit: str
    count: int
    source: str
    territorial_version: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "country_code", _pais(self.country_code))
        for nome in (
            "residence_territory_id", "service_territory_id",
            "event_type", "event_unit", "source",
        ):
            object.__setattr__(self, nome, _texto_obrigatorio(nome, getattr(self, nome)))
        object.__setattr__(self, "period", _periodo(self.period))
        if isinstance(self.count, bool) or not isinstance(self.count, int) or self.count < 0:
            raise ValueError("count deve ser um inteiro maior ou igual a zero.")
        if self.territorial_version is not None:
            object.__setattr__(
                self, "territorial_version",
                _texto_obrigatorio("territorial_version", self.territorial_version),
            )


@dataclass(frozen=True)
class Indicador:
    """Valor territorial acompanhado de definição, cobertura e proveniência."""

    indicator_id: str
    country_code: str
    territory_id: str
    period: str
    value: float | None
    unit: str
    source: str
    definition_version: str
    territorial_version: str | None = None
    numerator: float | None = None
    denominator: float | None = None
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        for nome in ("indicator_id", "territory_id", "unit", "source", "definition_version"):
            object.__setattr__(self, nome, _texto_obrigatorio(nome, getattr(self, nome)))
        object.__setattr__(self, "country_code", _pais(self.country_code))
        object.__setattr__(self, "period", _periodo(self.period))
        for nome in ("value", "numerator", "denominator"):
            valor = getattr(self, nome)
            if valor is not None:
                if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
                    raise ValueError(f"{nome} deve ser numérico e finito ou None.")
        if self.denominator is not None and self.denominator < 0:
            raise ValueError("denominator não pode ser negativo.")
        if self.territorial_version is not None:
            object.__setattr__(
                self, "territorial_version",
                _texto_obrigatorio("territorial_version", self.territorial_version),
            )
        object.__setattr__(self, "limitations", _lista_textos("limitations", self.limitations))


@dataclass(frozen=True)
class AvaliacaoComparabilidade:
    """Decisão explícita sobre a comparação de um indicador."""

    status: str
    justification: str
    dimensions_checked: tuple[str, ...] = ()

    ESTADOS: ClassVar[tuple[str, ...]] = (
        "COMPARABLE",
        "CONDITIONALLY_COMPARABLE",
        "NOT_COMPARABLE",
        "NOT_ASSESSED",
    )

    def __post_init__(self):
        if self.status not in self.ESTADOS:
            raise ValueError(f"status deve ser um destes valores: {', '.join(self.ESTADOS)}.")
        object.__setattr__(
            self, "justification", _texto_obrigatorio("justification", self.justification)
        )
        object.__setattr__(
            self, "dimensions_checked",
            _lista_textos("dimensions_checked", self.dimensions_checked),
        )
