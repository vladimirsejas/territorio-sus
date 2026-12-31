"""Registro versionado e serializável de correspondências territoriais."""

from dataclasses import dataclass
import json

from .correspondencia import (
    CorrespondenciaTerritorial,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
)


VERSAO_ESQUEMA_REGISTRO = 1


def _correspondencia_para_dict(item):
    return {
        "correspondence_id": item.correspondence_id,
        "source_country_code": item.source_country_code,
        "target_country_code": item.target_country_code,
        "source_code_system": item.source_code_system,
        "target_code_system": item.target_code_system,
        "source_territorial_version": item.source_territorial_version,
        "target_territorial_version": item.target_territorial_version,
        "relationship": item.relationship.value,
        "method": item.method,
        "source": item.source,
        "links": [
            {
                "source_territory_id": link.source_territory_id,
                "target_territory_id": link.target_territory_id,
                "weight": link.weight,
            }
            for link in item.links
        ],
        "weight_basis": item.weight_basis,
        "evidence": item.evidence,
    }


def _correspondencia_de_dict(data):
    if not isinstance(data, dict):
        raise ValueError("Cada correspondência deve ser um objeto JSON.")
    campos = {
        "correspondence_id", "source_country_code", "target_country_code",
        "source_code_system", "target_code_system", "source_territorial_version",
        "target_territorial_version", "relationship", "method", "source",
        "links", "weight_basis", "evidence",
    }
    if set(data) != campos:
        raise ValueError("Estrutura de correspondência inválida: campos ausentes ou desconhecidos.")
    if not isinstance(data["links"], list):
        raise ValueError("links deve ser uma lista.")
    links = []
    for link in data["links"]:
        if not isinstance(link, dict) or set(link) != {
            "source_territory_id", "target_territory_id", "weight"
        }:
            raise ValueError("Estrutura de vínculo territorial inválida.")
        links.append(VinculoTerritorial(**link))
    try:
        relationship = TipoRelacaoTerritorial(data["relationship"])
    except (TypeError, ValueError):
        raise ValueError("Tipo de relação territorial desconhecido no registro.") from None
    return CorrespondenciaTerritorial(
        correspondence_id=data["correspondence_id"],
        source_country_code=data["source_country_code"],
        target_country_code=data["target_country_code"],
        source_code_system=data["source_code_system"],
        target_code_system=data["target_code_system"],
        source_territorial_version=data["source_territorial_version"],
        target_territorial_version=data["target_territorial_version"],
        relationship=relationship,
        method=data["method"],
        source=data["source"],
        links=tuple(links),
        weight_basis=data["weight_basis"],
        evidence=data["evidence"],
    )


def _rejeitar_chaves_duplicadas(pares):
    resultado = {}
    for chave, valor in pares:
        if chave in resultado:
            raise ValueError(f"Chave JSON duplicada: {chave}.")
        resultado[chave] = valor
    return resultado


def _rejeitar_constante_json(valor):
    raise ValueError(f"Constante numérica JSON não permitida: {valor}.")


@dataclass(frozen=True)
class RegistroCorrespondencias:
    """Coleção imutável, com IDs únicos e serialização de esquema explícito.

    O registro organiza metadados e relações. Não valida cadastros territoriais
    automaticamente nem executa harmonização ou redistribuição de indicadores.
    """

    correspondencias: tuple[CorrespondenciaTerritorial, ...] = ()

    def __post_init__(self):
        itens = tuple(self.correspondencias)
        if any(not isinstance(item, CorrespondenciaTerritorial) for item in itens):
            raise TypeError("O registro aceita apenas CorrespondenciaTerritorial.")
        ids = [item.correspondence_id for item in itens]
        if len(ids) != len(set(ids)):
            raise ValueError("correspondence_id duplicado no registro.")
        object.__setattr__(self, "correspondencias", itens)

    def adicionar(self, correspondencia):
        """Retorna um novo registro; o registro original permanece inalterado."""
        if not isinstance(correspondencia, CorrespondenciaTerritorial):
            raise TypeError("correspondencia deve ser CorrespondenciaTerritorial.")
        if any(
            item.correspondence_id == correspondencia.correspondence_id
            for item in self.correspondencias
        ):
            raise ValueError(
                f"Correspondência já registrada: {correspondencia.correspondence_id}."
            )
        return RegistroCorrespondencias(self.correspondencias + (correspondencia,))

    def obter(self, correspondence_id):
        """Obtém uma correspondência pelo identificador exato."""
        for item in self.correspondencias:
            if item.correspondence_id == correspondence_id:
                return item
        raise KeyError(correspondence_id)

    def listar(self):
        """Retorna as correspondências em ordem de inserção."""
        return self.correspondencias

    def para_dict(self):
        return {
            "schema_version": VERSAO_ESQUEMA_REGISTRO,
            "correspondences": [
                _correspondencia_para_dict(item) for item in self.correspondencias
            ],
        }

    def para_json(self):
        return json.dumps(
            self.para_dict(), ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )

    @classmethod
    def de_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("O registro deve ser um objeto JSON.")
        if set(data) != {"schema_version", "correspondences"}:
            raise ValueError("Estrutura do registro inválida: campos ausentes ou desconhecidos.")
        if type(data["schema_version"]) is not int or data["schema_version"] != VERSAO_ESQUEMA_REGISTRO:
            raise ValueError(
                f"Versão de esquema não suportada: {data['schema_version']!r}."
            )
        if not isinstance(data["correspondences"], list):
            raise ValueError("correspondences deve ser uma lista.")
        return cls(tuple(
            _correspondencia_de_dict(item) for item in data["correspondences"]
        ))

    @classmethod
    def de_json(cls, conteudo):
        if not isinstance(conteudo, str):
            raise TypeError("conteudo deve ser texto JSON.")
        try:
            data = json.loads(
                conteudo,
                object_pairs_hook=_rejeitar_chaves_duplicadas,
                parse_constant=_rejeitar_constante_json,
            )
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError("JSON do registro inválido.") from exc
        return cls.de_dict(data)
