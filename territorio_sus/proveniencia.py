"""Contratos simples de fontes e transformações para rastreabilidade."""

from dataclasses import asdict, dataclass
from datetime import date
import json


def _required(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} deve ser um texto não vazio.")
    return value.strip()


def _optional(name, value):
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise ValueError(f"{name} deve ser None ou texto não vazio.")
    return value.strip() if isinstance(value, str) else None


@dataclass(frozen=True)
class FonteDados:
    source_id: str
    country_code: str
    institution: str
    dataset: str
    version: str | None = None
    period: str | None = None
    geographic_coverage: str | None = None
    population_coverage: str | None = None
    retrieval_date: str | None = None
    url: str | None = None
    license: str | None = None

    def __post_init__(self):
        for name in ("source_id", "institution", "dataset"):
            object.__setattr__(self, name, _required(name, getattr(self, name)))
        country = _required("country_code", self.country_code).upper()
        if len(country) != 2 or not country.isalpha():
            raise ValueError("country_code deve conter duas letras.")
        object.__setattr__(self, "country_code", country)
        for name in ("version", "period", "geographic_coverage", "population_coverage", "url", "license"):
            object.__setattr__(self, name, _optional(name, getattr(self, name)))
        if self.retrieval_date is not None:
            try:
                date.fromisoformat(self.retrieval_date)
            except (TypeError, ValueError):
                raise ValueError("retrieval_date deve usar AAAA-MM-DD.") from None


@dataclass(frozen=True)
class Transformacao:
    transformation_id: str
    input_source_ids: tuple[str, ...]
    operation: str
    parameters: dict
    output_id: str
    software_version: str | None = None
    output_hash: str | None = None
    output_schema: str | None = None
    warnings: tuple[str, ...] = ()

    def __post_init__(self):
        for name in ("transformation_id", "operation", "output_id"):
            object.__setattr__(self, name, _required(name, getattr(self, name)))
        inputs = (self.input_source_ids,) if isinstance(self.input_source_ids, str) else self.input_source_ids
        object.__setattr__(self, "input_source_ids", tuple(_required("input_source_ids", x) for x in inputs))
        if not self.input_source_ids:
            raise ValueError("input_source_ids não pode ser vazio.")
        if not isinstance(self.parameters, dict):
            raise ValueError("parameters deve ser um dicionário.")
        object.__setattr__(self, "parameters", dict(self.parameters))
        object.__setattr__(self, "warnings", tuple(_required("warnings", x) for x in self.warnings))
        for name in ("software_version", "output_hash", "output_schema"):
            object.__setattr__(self, name, _optional(name, getattr(self, name)))


def para_dict(obj):
    if not hasattr(obj, "__dataclass_fields__"):
        raise TypeError("obj deve ser um contrato dataclass.")
    return asdict(obj)


def para_json(obj):
    return json.dumps(para_dict(obj), ensure_ascii=False, sort_keys=True, default=str)
