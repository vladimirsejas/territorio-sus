"""Registro serializável de resultados de comparação territorial."""

from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class ResultadoComparacao:
    comparison_id: str
    indicator_refs: tuple[str, ...]
    territory_refs: tuple[str, ...]
    periods: tuple[str, ...]
    comparability: dict
    source_refs: tuple[str, ...]
    transformation_refs: tuple[str, ...]
    software_version: str
    result: dict
    limitations: tuple[str, ...]

    def __post_init__(self):
        for name in ("comparison_id", "software_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} deve ser texto não vazio.")
        for name in ("indicator_refs", "territory_refs", "periods", "source_refs",
                     "transformation_refs", "limitations"):
            values = tuple(getattr(self, name))
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} deve conter apenas textos não vazios.")
            object.__setattr__(self, name, values)
        if not isinstance(self.comparability, dict) or not isinstance(self.result, dict):
            raise ValueError("comparability e result devem ser dicionários.")

    def to_dict(self):
        return asdict(self)

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, default=str)
