"""Registro e integração de resultados, comparabilidade e proveniência."""

from dataclasses import dataclass
from collections.abc import Mapping
import json

from .comparabilidade import avaliar_comparabilidade, exigir_comparabilidade
from .metadados import MetadadosIndicador
from .proveniencia import FonteDados, Transformacao, _freeze_json, _thaw_json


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
            object.__setattr__(self, name, _required_text(name, getattr(self, name)))
        for name in ("indicator_refs", "territory_refs", "periods", "source_refs",
                     "transformation_refs", "limitations"):
            raw = getattr(self, name)
            if isinstance(raw, str):
                raise ValueError(f"{name} deve ser uma sequência de textos, não uma string.")
            try:
                values = tuple(_required_text(name, item) for item in raw)
            except TypeError:
                raise ValueError(f"{name} deve ser uma sequência de textos.") from None
            object.__setattr__(self, name, values)
        for name in ("comparability", "result"):
            value = getattr(self, name)
            if not isinstance(value, Mapping):
                raise ValueError(f"{name} deve ser um mapeamento.")
            object.__setattr__(self, name, _freeze_json(value, name))

    def to_dict(self):
        return {
            "comparison_id": self.comparison_id,
            "indicator_refs": list(self.indicator_refs),
            "territory_refs": list(self.territory_refs),
            "periods": list(self.periods),
            "comparability": _thaw_json(self.comparability),
            "source_refs": list(self.source_refs),
            "transformation_refs": list(self.transformation_refs),
            "software_version": self.software_version,
            "result": _thaw_json(self.result),
            "limitations": list(self.limitations),
        }

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, allow_nan=False)


def _required_text(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} deve ser texto não vazio.")
    return value.strip()


def _validar_cadeia_proveniencia(fontes, transformacoes):
    """Garante IDs únicos e que cada transformação consuma uma saída já conhecida."""
    source_ids = [item.source_id for item in fontes]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("Há source_id duplicado no registro de fontes.")

    conhecidos = set(source_ids)
    transformation_ids = set()
    output_ids = set()
    for transform in transformacoes:
        if transform.transformation_id in transformation_ids:
            raise ValueError("Há transformation_id duplicado no registro.")
        if transform.output_id in conhecidos or transform.output_id in output_ids:
            raise ValueError("Há output_id duplicado ou em conflito com uma fonte/saída.")
        ausentes = set(transform.input_source_ids) - conhecidos
        if ausentes:
            raise ValueError(
                "Transformação referencia entradas ainda não registradas: "
                + ", ".join(sorted(ausentes)) + "."
            )
        transformation_ids.add(transform.transformation_id)
        output_ids.add(transform.output_id)
        conhecidos.add(transform.output_id)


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

    Metadados essenciais ausentes bloqueiam a comparação antes da validação das
    fontes. As transformações devem formar uma cadeia ordenada e rastreável:
    cada entrada aponta para uma fonte ou saída de transformação anterior.
    """
    if not isinstance(metadados_a, MetadadosIndicador) or not isinstance(metadados_b, MetadadosIndicador):
        raise TypeError("metadados_a e metadados_b devem ser MetadadosIndicador.")
    fontes = tuple(fontes)
    transformacoes = tuple(transformacoes)
    if any(not isinstance(item, FonteDados) for item in fontes):
        raise TypeError("fontes deve conter apenas FonteDados.")
    if any(not isinstance(item, Transformacao) for item in transformacoes):
        raise TypeError("transformacoes deve conter apenas Transformacao.")

    if isinstance(indicator_refs, str):
        raise ValueError("indicator_refs deve ser uma sequência, não uma string.")
    try:
        indicator_refs = tuple(indicator_refs)
    except TypeError:
        raise ValueError("indicator_refs deve ser uma sequência de dois indicadores.") from None
    if len(indicator_refs) != 2:
        raise ValueError("indicator_refs deve conter exatamente os dois indicadores comparados.")
    indicator_refs = tuple(_required_text("indicator_refs", item) for item in indicator_refs)
    if indicator_refs[0] == indicator_refs[1]:
        raise ValueError("indicator_refs deve identificar dois indicadores distintos.")
    if isinstance(periods, str):
        raise ValueError("periods deve ser uma sequência, não uma string.")
    periods = tuple(_required_text("periods", item) for item in periods)
    periodos_metadados = tuple(dict.fromkeys((metadados_a.period, metadados_b.period)))
    if periods != periodos_metadados:
        raise ValueError(
            "periods deve corresponder exatamente aos períodos dos metadados dos indicadores."
        )

    avaliacao = avaliar_comparabilidade(
        metadados_a, metadados_b,
        indicador_a=indicator_refs[0], indicador_b=indicator_refs[1],
    )
    _validar_cadeia_proveniencia(fontes, transformacoes)
    exigir_comparabilidade(
        avaliacao, permitir_restricoes=permitir_restricoes,
        justificativa=justificativa,
        transformacoes_aplicadas=tuple(item.operation for item in transformacoes),
    )
    source_ids = {item.source_id for item in fontes}
    required_sources = {metadados_a.source_id, metadados_b.source_id}
    if not required_sources.issubset(source_ids):
        raise ValueError("Todas as fontes citadas nos metadados devem estar registradas.")
    by_id = {item.source_id: item for item in fontes}
    for metadata in (metadados_a, metadados_b):
        source = by_id[metadata.source_id]
        if source.country_code != metadata.country_code:
            raise ValueError("O país da fonte deve corresponder ao país dos metadados do indicador.")

    # Uma harmonização precisa ter origem rastreável em pelo menos uma fonte
    # efetivamente citada pelos indicadores, inclusive quando há etapas intermediárias.
    fontes_ancestrais_por_saida = {}
    for transformacao in transformacoes:
        ancestrais = set()
        for entrada in transformacao.input_source_ids:
            if entrada in source_ids:
                ancestrais.add(entrada)
            else:
                ancestrais.update(fontes_ancestrais_por_saida.get(entrada, ()))
        fontes_ancestrais_por_saida[transformacao.output_id] = ancestrais
        if transformacao.operation == "harmonizacao_territorial" and not (
            ancestrais & required_sources
        ):
            raise ValueError(
                "A transformação de harmonização territorial deve consumir fonte "
                "de pelo menos um dos indicadores comparados."
            )

    if isinstance(territory_refs, str):
        raise ValueError("territory_refs deve ser uma sequência, não uma string.")
    if isinstance(limitations, str):
        limitations = (limitations,)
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
