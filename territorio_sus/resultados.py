"""Registro e integração de resultados, comparabilidade e proveniência."""

from dataclasses import asdict, dataclass
import json

from .comparabilidade import avaliar_comparabilidade, exigir_comparabilidade
from .metadados import MetadadosIndicador
from .proveniencia import FonteDados, Transformacao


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


def criar_resultado_comparacao(
    *,
    comparison_id: str,
    metadados_a: MetadadosIndicador,
    metadados_b: MetadadosIndicador,
    indicator_refs: tuple[str, ...],
    territory_refs: tuple[str, ...],
    periods: tuple[str, ...],
    fontes: tuple[FonteDados, ...],
    transformacoes: tuple[Transformacao, ...] = (),
    software_version: str,
    result: dict,
    limitations: tuple[str, ...] = (),
    permitir_restricoes: bool = False,
    justificativa: str | None = None,
) -> ResultadoComparacao:
    """Avalia, autoriza e registra uma comparação com sua trilha de proveniência.

    Fontes declaradas nos metadados devem estar presentes no registro recebido.
    Restrições só são aceitas com autorização explícita e justificativa textual.
    """
    if not isinstance(metadados_a, MetadadosIndicador) or not isinstance(metadados_b, MetadadosIndicador):
        raise TypeError("metadados_a e metadados_b devem ser MetadadosIndicador.")
    fontes = tuple(fontes)
    transformacoes = tuple(transformacoes)
    if any(not isinstance(item, FonteDados) for item in fontes):
        raise TypeError("fontes deve conter apenas FonteDados.")
    if any(not isinstance(item, Transformacao) for item in transformacoes):
        raise TypeError("transformacoes deve conter apenas Transformacao.")
    source_ids = {item.source_id for item in fontes}
    required_sources = {metadados_a.source_id, metadados_b.source_id}
    if not required_sources.issubset(source_ids):
        raise ValueError("Todas as fontes citadas nos metadados devem estar registradas.")
    by_id = {item.source_id: item for item in fontes}
    for metadata in (metadados_a, metadados_b):
        source = by_id[metadata.source_id]
        if source.country_code != metadata.country_code:
            raise ValueError("O país da fonte deve corresponder ao país dos metadados do indicador.")

    avaliacao = avaliar_comparabilidade(metadados_a, metadados_b)
    exigir_comparabilidade(
        avaliacao, permitir_restricoes=permitir_restricoes,
        justificativa=justificativa,
    )
    return ResultadoComparacao(
        comparison_id=comparison_id,
        indicator_refs=tuple(indicator_refs),
        territory_refs=tuple(territory_refs),
        periods=tuple(periods),
        comparability=avaliacao.to_dict(),
        source_refs=tuple(item.source_id for item in fontes),
        transformation_refs=tuple(item.transformation_id for item in transformacoes),
        software_version=software_version,
        result=result,
        limitations=tuple(limitations) + ((justificativa,) if justificativa else ()),
    )
