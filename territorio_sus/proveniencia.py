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
            if not isinstance(self.retrieval_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", self.retrieval_date):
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



@dataclass(frozen=True)
class ProvenienciaCorrespondencia:
    """Vínculo explícito entre uma correspondência territorial e sua evidência.

    source_id referencia uma FonteDados; transformation_id referencia uma
    Transformacao que deve consumir essa fonte (diretamente ou por cadeia).
    """
    correspondence_id: str
    source_id: str
    transformation_id: str
    evidence: str

    def __post_init__(self):
        for name in ("correspondence_id", "source_id", "transformation_id", "evidence"):
            object.__setattr__(self, name, _required(name, getattr(self, name)))


def validar_proveniencia_correspondencia(correspondencia, proveniencia, fontes, transformacoes):
    """Valida a trilha fonte → transformação → correspondência territorial."""
    from .territorial.correspondencia import CorrespondenciaTerritorial

    if not isinstance(correspondencia, CorrespondenciaTerritorial):
        raise TypeError("correspondencia deve ser CorrespondenciaTerritorial.")
    if not isinstance(proveniencia, ProvenienciaCorrespondencia):
        raise TypeError("proveniencia deve ser ProvenienciaCorrespondencia.")
    fontes = tuple(fontes)
    transformacoes = tuple(transformacoes)
    if any(not isinstance(item, FonteDados) for item in fontes):
        raise TypeError("fontes deve conter apenas FonteDados.")
    if any(not isinstance(item, Transformacao) for item in transformacoes):
        raise TypeError("transformacoes deve conter apenas Transformacao.")
    if proveniencia.correspondence_id != correspondencia.correspondence_id:
        raise ValueError("A proveniência referencia outra correspondência territorial.")

    fontes_por_id = {item.source_id: item for item in fontes}
    if len(fontes_por_id) != len(fontes):
        raise ValueError("Há source_id duplicado no registro de fontes.")
    if proveniencia.source_id not in fontes_por_id:
        raise ValueError("Fonte da correspondência não encontrada.")

    transformacoes_por_id = {item.transformation_id: item for item in transformacoes}
    if len(transformacoes_por_id) != len(transformacoes):
        raise ValueError("Há transformation_id duplicado no registro.")
    if proveniencia.transformation_id not in transformacoes_por_id:
        raise ValueError("Transformação da correspondência não encontrada.")

    conhecidos = set(fontes_por_id)
    saidas = set()
    for transformacao in transformacoes:
        if transformacao.output_id in conhecidos or transformacao.output_id in saidas:
            raise ValueError("Há output_id duplicado ou em conflito na cadeia de proveniência.")
        ausentes = set(transformacao.input_source_ids) - conhecidos
        if ausentes:
            raise ValueError(
                "Transformação referencia entradas ainda não registradas: "
                + ", ".join(sorted(ausentes)) + "."
            )
        conhecidos.add(transformacao.output_id)
        saidas.add(transformacao.output_id)

    transformacao = transformacoes_por_id[proveniencia.transformation_id]
    if proveniencia.source_id not in transformacao.input_source_ids:
        raise ValueError("A transformação indicada não consome a fonte declarada.")
    if transformacao.output_id != correspondencia.correspondence_id:
        raise ValueError("A saída da transformação deve identificar a correspondência territorial.")
    return proveniencia
