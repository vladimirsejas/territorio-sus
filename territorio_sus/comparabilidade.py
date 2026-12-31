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
    "concept", "numerator_definition", "denominator_definition", "unit",
    "event_unit", "period", "age_group", "population_coverage",
    "geographic_coverage", "classification_system", "classification_version",
    "territorial_version", "method", "inclusion_criteria", "exclusion_criteria",
    "age_standardization", "rate_type",
)


def avaliar_comparabilidade(a: MetadadosIndicador, b: MetadadosIndicador,
                             indicador_a: str = "A", indicador_b: str = "B") -> Avaliacao:
    """Compara definições explícitas; país é contexto, não veto automático."""
    if not isinstance(a, MetadadosIndicador) or not isinstance(b, MetadadosIndicador):
        raise TypeError("a e b devem ser MetadadosIndicador.")
    missing_a, missing_b = a.ausentes(), b.ausentes()
    evaluated = ("country_code",) + tuple(_CAMPOS_IGUAIS)
    if missing_a or missing_b:
        missing = sorted(set(missing_a) | set(missing_b))
        return Avaliacao(
            StatusComparabilidade.NAO_COMPARAVEL,
            ("METADADOS_ESSENCIAIS_AUSENTES",),
            "Comparação bloqueada: faltam metadados essenciais ("
            + ", ".join(missing) + ").",
            evaluated,
            indicator_refs=(indicador_a, indicador_b),
        )

    mismatches = [field for field in _CAMPOS_IGUAIS if getattr(a, field) != getattr(b, field)]
    hard = set(mismatches) & {
        "concept", "numerator_definition", "denominator_definition", "unit",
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

    contextual = []
    if a.country_code != b.country_code:
        contextual.append("COUNTRY_CODE")
    if mismatches or contextual:
        fields = contextual + mismatches
        reasons = tuple("DIFERENCA_" + field.upper() for field in fields)
        restrictions = tuple(
            "Contextos nacionais diferentes: revisar definições, cobertura, fontes e regras nacionais."
            if field == "COUNTRY_CODE" else "Verificar equivalência de " + field + "."
            for field in fields
        )
        required = []
        for field in fields:
            normalized = field.lower()
            if normalized == "country_code":
                required.append("revisao_contexto_nacional")
            elif normalized == "territorial_version":
                required.append("harmonizacao_territorial")
            elif normalized == "age_standardization":
                required.append("padronizacao_etaria")
            elif normalized in {"method", "inclusion_criteria", "exclusion_criteria"}:
                required.append("harmonizacao_metodologica")
            elif normalized == "rate_type":
                required.append("harmonizacao_tipo_taxa")
        return Avaliacao(
            StatusComparabilidade.COM_RESTRICOES, reasons,
            "Há diferenças contextuais ou metodológicas que exigem revisão antes da comparação.",
            evaluated, restrictions, tuple(dict.fromkeys(required)),
            indicator_refs=(indicador_a, indicador_b),
        )
    return Avaliacao(
        StatusComparabilidade.COMPARAVEL, ("METADADOS_COMPATIVEIS",),
        "Os metadados essenciais e metodológicos informados coincidem.",
        evaluated, indicator_refs=(indicador_a, indicador_b),
    )


class ComparacaoBloqueada(ValueError):
    """Indica que a avaliação não autoriza executar a comparação."""


def exigir_comparabilidade(
    avaliacao: Avaliacao,
    permitir_restricoes: bool = False,
    justificativa: str | None = None,
    transformacoes_aplicadas: tuple[str, ...] = (),
) -> None:
    """Autoriza compatibilidade plena ou restrições explicitamente justificadas.

    Diferenças impeditivas nunca podem ser autorizadas por esta opção.
    """
    if not isinstance(avaliacao, Avaliacao):
        raise TypeError("avaliacao deve ser Avaliacao.")
    if avaliacao.status is StatusComparabilidade.COMPARAVEL:
        return
    if (
        avaliacao.status is StatusComparabilidade.COM_RESTRICOES
        and permitir_restricoes
        and isinstance(justificativa, str)
        and justificativa.strip()
    ):
        if isinstance(transformacoes_aplicadas, str):
            raise TypeError("transformacoes_aplicadas deve ser uma sequência de identificadores.")
        aplicadas = set(transformacoes_aplicadas)
        faltantes = set(avaliacao.required_transformations) - aplicadas
        if faltantes:
            raise ComparacaoBloqueada(
                "Comparação bloqueada: faltam transformações exigidas: "
                + ", ".join(sorted(faltantes)) + "."
            )
        return
    detalhe = (
        " Para aceitar restrições, informe permitir_restricoes=True e uma justificativa."
        if avaliacao.status is StatusComparabilidade.COM_RESTRICOES else ""
    )
    motivos = ", ".join(avaliacao.reason_codes) or "SEM_CODIGO_DE_MOTIVO"
    raise ComparacaoBloqueada(
        "Comparação bloqueada: status " + avaliacao.status.value
        + "; motivos: " + motivos
        + ". Resolva as diferenças e reavalie os metadados." + detalhe
    )
