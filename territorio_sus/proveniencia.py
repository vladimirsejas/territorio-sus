"""Contratos de fontes e transformações para rastreabilidade reproduzível."""

from dataclasses import dataclass, fields, is_dataclass
from datetime import date
from collections.abc import Mapping
from types import MappingProxyType
import json
import math
import re


def _required(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} deve ser um texto não vazio.")
    return value.strip()


def _optional(name, value):
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise ValueError(f"{name} deve ser None ou texto não vazio.")
    return value.strip() if isinstance(value, str) else None


def _freeze_json(value, path="parameters"):
    """Valida e congela recursivamente valores compatíveis com JSON."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} não aceita NaN ou infinito.")
        return value
    if isinstance(value, Mapping):
        frozen = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{path} aceita somente chaves de texto.")
            frozen[key] = _freeze_json(item, f"{path}.{key}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item, f"{path}[]") for item in value)
    raise ValueError(f"{path} contém tipo não serializável em JSON: {type(value).__name__}.")


def _thaw_json(value):
    """Converte estruturas imutáveis em estruturas JSON comuns."""
    if isinstance(value, Mapping):
        return {key: _thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(item) for item in value]
    return value


def para_dict(obj):
    """Serializa dataclasses sem expor referências mutáveis internas."""
    if not is_dataclass(obj) or isinstance(obj, type):
        raise TypeError("obj deve ser uma instância de contrato dataclass.")
    return {item.name: _thaw_json(getattr(obj, item.name)) for item in fields(obj)}


def para_json(obj):
    return json.dumps(para_dict(obj), ensure_ascii=False, sort_keys=True, allow_nan=False)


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
        if not re.fullmatch(r"[A-Z]{2}", country):
            raise ValueError("country_code deve conter duas letras.")
        object.__setattr__(self, "country_code", country)
        for name in ("version", "period", "geographic_coverage", "population_coverage", "url", "license"):
            object.__setattr__(self, name, _optional(name, getattr(self, name)))
        if self.retrieval_date is not None:
            if not isinstance(self.retrieval_date, str) or not re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", self.retrieval_date):
                raise ValueError("retrieval_date deve usar AAAA-MM-DD.")
            try:
                date.fromisoformat(self.retrieval_date)
            except ValueError:
                raise ValueError("retrieval_date deve usar uma data válida no formato AAAA-MM-DD.") from None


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
        if not isinstance(self.parameters, Mapping):
            raise ValueError("parameters deve ser um mapeamento.")
        object.__setattr__(self, "parameters", _freeze_json(self.parameters))
        warnings = (self.warnings,) if isinstance(self.warnings, str) else self.warnings
        object.__setattr__(self, "warnings", tuple(_required("warnings", x) for x in warnings))
        for name in ("software_version", "output_hash", "output_schema"):
            object.__setattr__(self, name, _optional(name, getattr(self, name)))
        if self.output_hash is not None and not re.fullmatch(r"[a-fA-F0-9]{64}", self.output_hash):
            raise ValueError("output_hash deve ser um SHA-256 hexadecimal de 64 caracteres.")
