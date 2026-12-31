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
                or not 0 <= self.weight <= 1
            ):
                raise ValueError("weight deve ser um número finito entre 0 e 1 ou None.")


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
