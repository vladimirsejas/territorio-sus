"""Metadados epidemiológicos explícitos para avaliar indicadores."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MetadadosIndicador:
    country_code: str | None
    concept: str | None
    numerator_definition: str | None
    denominator_definition: str | None
    unit: str | None
    event_unit: str | None
    period: str | None
    age_group: str | None
    population_coverage: str | None
    geographic_coverage: str | None
    classification_system: str | None
    classification_version: str | None
    source_id: str | None
    method: str | None = None
    inclusion_criteria: str | None = None
    exclusion_criteria: str | None = None
    age_standardization: str | None = None
    rate_type: str | None = None
    territorial_version: str | None = None

    def __post_init__(self):
        if isinstance(self.country_code, str):
            country = self.country_code.strip().upper()
            if len(country) != 2 or not country.isalpha():
                raise ValueError("country_code deve conter duas letras.")
            object.__setattr__(self, "country_code", country)

    CAMPOS_ESSENCIAIS = (
        "country_code", "concept", "numerator_definition", "denominator_definition", "unit",
        "event_unit", "period", "age_group", "population_coverage",
        "geographic_coverage", "classification_system", "classification_version", "source_id", "territorial_version",
    )

    def ausentes(self):
        return tuple(
            name for name in self.CAMPOS_ESSENCIAIS
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip()
        )
