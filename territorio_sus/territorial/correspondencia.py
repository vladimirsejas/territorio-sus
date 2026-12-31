"""Contratos para correspondências entre versões territoriais.

Uma correspondência descreve relações entre unidades de origem e destino.
Ela não executa redistribuição de dados nem presume equivalência estatística.
"""

from dataclasses import dataclass
from enum import Enum
import math
import re


def _texto(nome, valor):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} deve ser um texto não vazio.")
    return valor.strip()


def _pais(nome, valor):
    valor = _texto(nome, valor).upper()
    if not re.fullmatch(r"[A-Z]{2}", valor):
        raise ValueError(f"{nome} deve conter duas letras.")
    return valor


@dataclass(frozen=True)
class ReferenciaTerritorial:
    """Identidade contextual de um território em uma versão específica."""

    country_code: str
    code_system: str
    territory_id: str
    territorial_version: str

    def __post_init__(self):
        object.__setattr__(self, "country_code", _pais("country_code", self.country_code))
        for nome in ("code_system", "territory_id", "territorial_version"):
            object.__setattr__(self, nome, _texto(nome, getattr(self, nome)))

    @property
    def identity_key(self):
        return (
            self.country_code,
            self.code_system,
            self.territory_id,
            self.territorial_version,
        )


class TipoRelacaoTerritorial(str, Enum):
    EQUIVALENCIA = "EQUIVALENCIA"
    AGREGACAO = "AGREGACAO"
    DESAGREGACAO = "DESAGREGACAO"
    INTERPOLACAO = "INTERPOLACAO"


@dataclass(frozen=True)
class VinculoTerritorial:
    """Uma aresta dirigida entre um território de origem e um de destino."""

    source_territory_id: str
    target_territory_id: str
    weight: float | None = None

    def __post_init__(self):
        object.__setattr__(
            self, "source_territory_id",
            _texto("source_territory_id", self.source_territory_id),
        )
        object.__setattr__(
            self, "target_territory_id",
            _texto("target_territory_id", self.target_territory_id),
        )
        if self.weight is not None:
            if (
                isinstance(self.weight, bool)
                or not isinstance(self.weight, (int, float))
                or not math.isfinite(self.weight)
                or self.weight < 0
            ):
                raise ValueError("weight deve ser um número finito maior ou igual a zero ou None.")


@dataclass(frozen=True)
class CorrespondenciaTerritorial:
    """Conjunto rastreável de relações entre duas versões territoriais.

    Os pesos são apenas coeficientes declarados pelo método informado.
    O contrato não presume que sejam adequados a população, eventos,
    área ou qualquer outra variável.
    """

    correspondence_id: str
    source_country_code: str
    target_country_code: str
    source_code_system: str
    target_code_system: str
    source_territorial_version: str
    target_territorial_version: str
    relationship: TipoRelacaoTerritorial
    method: str
    source: str
    links: tuple[VinculoTerritorial, ...]
    weight_basis: str | None = None
    evidence: str | None = None

    def __post_init__(self):
        object.__setattr__(
            self, "correspondence_id",
            _texto("correspondence_id", self.correspondence_id),
        )
        for nome in ("source_country_code", "target_country_code"):
            object.__setattr__(self, nome, _pais(nome, getattr(self, nome)))
        for nome in (
            "source_code_system", "target_code_system",
            "source_territorial_version", "target_territorial_version",
            "method", "source",
        ):
            object.__setattr__(self, nome, _texto(nome, getattr(self, nome)))

        if not isinstance(self.relationship, TipoRelacaoTerritorial):
            raise ValueError("relationship deve ser um TipoRelacaoTerritorial.")

        links = tuple(self.links)
        if not links:
            raise ValueError("links não pode ser vazio.")
        if any(not isinstance(item, VinculoTerritorial) for item in links):
            raise TypeError("links deve conter apenas VinculoTerritorial.")

        pares = [(item.source_territory_id, item.target_territory_id) for item in links]
        if len(pares) != len(set(pares)):
            raise ValueError("Há vínculo territorial duplicado.")

        tem_peso = any(item.weight is not None for item in links)
        if tem_peso and any(item.weight is None for item in links):
            raise ValueError("Todos os vínculos devem informar peso quando algum peso for utilizado.")
        if tem_peso and self.relationship is TipoRelacaoTerritorial.EQUIVALENCIA:
            raise ValueError("Equivalência exata não aceita pesos.")
        if tem_peso and not self.weight_basis:
            raise ValueError("weight_basis é obrigatório quando os vínculos têm pesos.")
        if self.weight_basis is not None:
            object.__setattr__(self, "weight_basis", _texto("weight_basis", self.weight_basis))
        if self.evidence is not None:
            object.__setattr__(self, "evidence", _texto("evidence", self.evidence))

        if self.relationship is TipoRelacaoTerritorial.EQUIVALENCIA:
            sources = {item.source_territory_id for item in links}
            targets = {item.target_territory_id for item in links}
            if len(sources) != len(links) or len(targets) != len(links):
                raise ValueError("Equivalência exige correspondência um-para-um.")

        object.__setattr__(self, "links", links)



def validar_correspondencia(correspondencia, territorios_origem, territorios_destino):
    """Valida os vínculos contra registros Territorio de origem e destino.

    A função verifica existência e contexto dos códigos, mas não avalia
    a qualidade científica dos pesos nem executa redistribuição de dados.
    """
    from ..contratos import Territorio

    if not isinstance(correspondencia, CorrespondenciaTerritorial):
        raise TypeError("correspondencia deve ser CorrespondenciaTerritorial.")

    origem = tuple(territorios_origem)
    destino = tuple(territorios_destino)
    if any(not isinstance(item, Territorio) for item in origem + destino):
        raise TypeError("Os registros devem conter apenas objetos Territorio.")

    def indexar(itens, lado):
        indice = {}
        for item in itens:
            chave = item.territory_id
            if chave in indice:
                raise ValueError(f"Código territorial duplicado no registro de {lado}: {chave}.")
            indice[chave] = item
        return indice

    origem_por_codigo = indexar(origem, "origem")
    destino_por_codigo = indexar(destino, "destino")

    def validar_contexto(itens, country, system, version, lado):
        for item in itens:
            if item.country_code != country:
                raise ValueError(f"País incompatível no registro territorial de {lado}.")
            if item.code_system != system:
                raise ValueError(f"Sistema de códigos incompatível no registro territorial de {lado}.")
            if item.territorial_version != version:
                raise ValueError(f"Versão territorial incompatível no registro de {lado}.")

    validar_contexto(
        origem, correspondencia.source_country_code,
        correspondencia.source_code_system,
        correspondencia.source_territorial_version, "origem",
    )
    validar_contexto(
        destino, correspondencia.target_country_code,
        correspondencia.target_code_system,
        correspondencia.target_territorial_version, "destino",
    )

    ausentes_origem = sorted({
        link.source_territory_id for link in correspondencia.links
        if link.source_territory_id not in origem_por_codigo
    })
    ausentes_destino = sorted({
        link.target_territory_id for link in correspondencia.links
        if link.target_territory_id not in destino_por_codigo
    })
    if ausentes_origem or ausentes_destino:
        partes = []
        if ausentes_origem:
            partes.append("origem: " + ", ".join(ausentes_origem))
        if ausentes_destino:
            partes.append("destino: " + ", ".join(ausentes_destino))
        raise ValueError("Referências territoriais não encontradas (" + "; ".join(partes) + ").")

    return correspondencia


def _validar_valores(valores, nome):
    if not hasattr(valores, "items"):
        raise TypeError(f"{nome} deve ser um mapeamento de código para valor numérico.")
    resultado = {}
    for codigo, valor in valores.items():
        codigo = _texto(f"{nome}: código territorial", codigo)
        if codigo in resultado:
            raise ValueError(f"Código territorial duplicado em {nome}: {codigo}.")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"Valor de {codigo} deve ser numérico.")
        if not math.isfinite(valor):
            raise ValueError(f"Valor de {codigo} deve ser finito.")
        resultado[codigo] = float(valor)
    return resultado


def _validar_origens_cobertas(valores, correspondencia):
    """Impede descarte silencioso de valores sem vínculo territorial."""
    vinculadas = {link.source_territory_id for link in correspondencia.links}
    sem_vinculo = sorted(set(valores) - vinculadas)
    if sem_vinculo:
        raise ValueError(
            "Valores de origem sem vínculo territorial: " + ", ".join(sem_vinculo) + "."
        )


def agregar_valores(valores_origem, correspondencia):
    """Soma valores de unidades de origem em cada unidade de destino.

    Cada unidade de origem deve aparecer uma única vez. A função é apropriada
    para quantidades aditivas (por exemplo, contagens), não para taxas,
    proporções ou médias sem seus denominadores/componentes.
    """
    if not isinstance(correspondencia, CorrespondenciaTerritorial):
        raise TypeError("correspondencia deve ser CorrespondenciaTerritorial.")
    if correspondencia.relationship is not TipoRelacaoTerritorial.AGREGACAO:
        raise ValueError("agregar_valores exige relação AGREGACAO.")
    valores = _validar_valores(valores_origem, "valores_origem")
    _validar_origens_cobertas(valores, correspondencia)
    resultado = {}
    fontes_vistas = set()
    for link in correspondencia.links:
        fonte = link.source_territory_id
        if fonte in fontes_vistas:
            raise ValueError(
                "AGREGACAO exige no máximo um destino por unidade de origem; "
                f"origem repetida: {fonte}."
            )
        fontes_vistas.add(fonte)
        if fonte not in valores:
            raise ValueError(f"Valor ausente para território de origem: {fonte}.")
        if link.weight is not None:
            raise ValueError("AGREGACAO por soma não aceita pesos.")
        destino = link.target_territory_id
        resultado[destino] = resultado.get(destino, 0.0) + valores[fonte]
    return resultado


def redistribuir_valores(valores_origem, correspondencia, *, tolerancia=1e-9):
    """Redistribui valores por pesos explícitos, preservando cada total de origem.

    Os pesos devem somar 1 para cada território de origem. A função executa
    somente a mecânica matemática declarada; não escolhe nem valida a
    adequação científica da base dos pesos para a variável analisada.
    """
    if not isinstance(correspondencia, CorrespondenciaTerritorial):
        raise TypeError("correspondencia deve ser CorrespondenciaTerritorial.")
    if correspondencia.relationship not in (
        TipoRelacaoTerritorial.DESAGREGACAO,
        TipoRelacaoTerritorial.INTERPOLACAO,
    ):
        raise ValueError("redistribuir_valores exige DESAGREGACAO ou INTERPOLACAO.")
    if isinstance(tolerancia, bool) or not isinstance(tolerancia, (int, float)):
        raise ValueError("tolerancia deve ser numérica.")
    if not math.isfinite(tolerancia) or tolerancia < 0:
        raise ValueError("tolerancia deve ser finita e maior ou igual a zero.")

    valores = _validar_valores(valores_origem, "valores_origem")
    _validar_origens_cobertas(valores, correspondencia)
    pesos_por_origem = {}
    for link in correspondencia.links:
        if link.weight is None:
            raise ValueError("Redistribuição exige peso explícito em todos os vínculos.")
        pesos_por_origem.setdefault(link.source_territory_id, []).append(link)

    resultado = {}
    for fonte, links in pesos_por_origem.items():
        if fonte not in valores:
            raise ValueError(f"Valor ausente para território de origem: {fonte}.")
        soma_pesos = math.fsum(link.weight for link in links)
        if not math.isclose(soma_pesos, 1.0, rel_tol=0.0, abs_tol=tolerancia):
            raise ValueError(
                f"Pesos da origem {fonte} devem somar 1; soma encontrada: {soma_pesos}."
            )
        for link in links:
            destino = link.target_territory_id
            parcela = valores[fonte] * link.weight
            resultado[destino] = resultado.get(destino, 0.0) + parcela
    return resultado


def aplicar_correspondencia(valores_origem, correspondencia):
    """Aplica a operação numérica compatível com o tipo de correspondência.

    Equivalência transfere valores um-para-um; agregação soma quantidades;
    desagregação e interpolação aplicam pesos explícitos que preservam totais.
    """
    if not isinstance(correspondencia, CorrespondenciaTerritorial):
        raise TypeError("correspondencia deve ser CorrespondenciaTerritorial.")
    if correspondencia.relationship is TipoRelacaoTerritorial.AGREGACAO:
        return agregar_valores(valores_origem, correspondencia)
    if correspondencia.relationship in (
        TipoRelacaoTerritorial.DESAGREGACAO,
        TipoRelacaoTerritorial.INTERPOLACAO,
    ):
        return redistribuir_valores(valores_origem, correspondencia)
    if correspondencia.relationship is TipoRelacaoTerritorial.EQUIVALENCIA:
        valores = _validar_valores(valores_origem, "valores_origem")
        _validar_origens_cobertas(valores, correspondencia)
        resultado = {}
        for link in correspondencia.links:
            if link.source_territory_id not in valores:
                raise ValueError(
                    "Valor ausente para território de origem: "
                    f"{link.source_territory_id}."
                )
            resultado[link.target_territory_id] = valores[link.source_territory_id]
        return resultado
    raise ValueError("Tipo de correspondência não suportado.")
