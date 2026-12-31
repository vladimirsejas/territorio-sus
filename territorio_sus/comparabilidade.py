"""Motor determinístico e conservador de comparabilidade epidemiológica."""

from dataclasses import asdict, dataclass
from enum import Enum

from .metadados import MetadadosIndicador


class StatusComparabilidade(str, Enum):
    COMPARAVEL = "COMPARAVEL"
    COM_RESTRICOES = "COM_RESTRICOES"
    NAO_COMPARAVEL = "NAO_COMPARAVEL"


@dataclass(frozen=True)
class Avaliacao:
    status: StatusComparabilidade
    reason_codes: tuple[str, ...]
    explanation: str
    evaluated_fields: tuple[str, ...]
    restrictions: tuple[str, ...] = ()
    required_transformations: tuple[str, ...] = ()
    indicator_refs: tuple[str, ...] = ()

    def to_dict(self):
        result = asdict(self)
        result["status"] = self.status.value
        return result


_CAMPOS_IGUAIS = (
    "country_code", "concept", "numerator_definition", "denominator_definition", "unit",
    "event_unit", "period", "age_group", "population_coverage",
    "geographic_coverage", "classification_system", "classification_version",
    "territorial_version", "method", "inclusion_criteria", "exclusion_criteria", "age_standardization", "rate_type",
)


def avaliar_comparabilidade(a: MetadadosIndicador, b: MetadadosIndicador,
                             indicador_a: str = "A", indicador_b: str = "B") -> Avaliacao:
    """Compara metadados sem inferir equivalência a partir de nomes semelhantes."""
    if not isinstance(a, MetadadosIndicador) or not isinstance(b, MetadadosIndicador):
        raise TypeError("a e b devem ser MetadadosIndicador.")
    missing_a, missing_b = a.ausentes(), b.ausentes()
    evaluated = tuple(_CAMPOS_IGUAIS)
    if missing_a or missing_b:
        missing = sorted(set(missing_a) | set(missing_b))
        return Avaliacao(
            StatusComparabilidade.COM_RESTRICOES,
            ("METADADOS_ESSENCIAIS_AUSENTES",),
            "Não é possível declarar comparabilidade: faltam metadados essenciais (" + ", ".join(missing) + ").",
            evaluated, ("Comparabilidade permanece não demonstrada.",),
            indicator_refs=(indicador_a, indicador_b),
        )

    mismatches = [field for field in _CAMPOS_IGUAIS
                  if getattr(a, field) != getattr(b, field)]
    hard = set(mismatches) & {
        "country_code", "concept", "numerator_definition", "denominator_definition", "unit",
        "event_unit", "period", "age_group", "population_coverage",
        "geographic_coverage", "classification_system", "classification_version",
    }
    if hard:
        codes = tuple("DIFERENCA_" + field.upper() for field in sorted(hard))
        return Avaliacao(
            StatusComparabilidade.NAO_COMPARAVEL, codes,
            "Os indicadores diferem em dimensões essenciais: " + ", ".join(sorted(hard)) + ".",
            evaluated, indicator_refs=(indicador_a, indicador_b),
        )
    if mismatches:
        return Avaliacao(
            StatusComparabilidade.COM_RESTRICOES,
            tuple("DIFERENCA_" + field.upper() for field in mismatches),
            "Há diferenças metodológicas que exigem revisão antes da comparação.",
            evaluated, tuple("Verificar equivalência de " + field + "." for field in mismatches),
            indicator_refs=(indicador_a, indicador_b),
        )
    return Avaliacao(
        StatusComparabilidade.COMPARAVEL, ("METADADOS_COMPATIVEIS",),
        "Os metadados essenciais e metodológicos informados coincidem.",
        evaluated, indicator_refs=(indicador_a, indicador_b),
    )


class ComparacaoBloqueada(ValueError):
    """Indica que a avaliação não autoriza executar a comparação."""


def exigir_comparabilidade(avaliacao: Avaliacao) -> None:
    """Bloqueia a operação quando a avaliação não é plenamente comparável."""
    if not isinstance(avaliacao, Avaliacao):
        raise TypeError("avaliacao deve ser Avaliacao.")
    if avaliacao.status is not StatusComparabilidade.COMPARAVEL:
        raise ComparacaoBloqueada(
            "Comparação bloqueada: status "
            + avaliacao.status.value
            + ". Resolva as diferenças e reavalie os metadados."
        )
