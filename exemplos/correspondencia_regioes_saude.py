"""Demonstra correspondência municipal -> região de saúde com a tabela empacotada.

A demonstração valida a estrutura do CSV existente. Não certifica a origem,
a vigência oficial nem a adequação epidemiológica da regionalização.
Execute na raiz do repositório:
    python exemplos/correspondencia_regioes_saude.py
"""
import csv
from collections import Counter
from importlib import resources

from territorio_sus import (
    CorrespondenciaTerritorial,
    RegistroCorrespondencias,
    Territorio,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
    validar_correspondencia,
)


VERSAO = "arquivo-regioes-saude-empacotado"
SISTEMA_MUNICIPIOS = "CODIGO_MUNICIPAL_DO_ARQUIVO"
SISTEMA_REGIOES = "REGIAO_DE_SAUDE_DO_ARQUIVO"


def carregar_linhas():
    arquivo = resources.files("territorio_sus").joinpath(
        "dados", "regioes_saude.csv"
    )
    with arquivo.open("r", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def construir_demo():
    linhas = carregar_linhas()
    municipios = {}
    regioes = {}
    vinculos = []

    for linha in linhas:
        codigo = linha["municipio"].strip()
        nome_regiao = linha["regiao"].strip()
        uf = linha["uf"].strip()
        if not codigo or not nome_regiao or not uf:
            raise ValueError("A tabela contém município, região ou UF vazios.")

        id_regiao = f"{uf}:{nome_regiao}"
        if codigo in municipios:
            raise ValueError(f"Código municipal duplicado: {codigo}.")
        municipios[codigo] = Territorio(
            country_code="BR",
            territory_id=codigo,
            territory_name=codigo,
            territory_type="municipio",
            territorial_version=VERSAO,
            source="territorio_sus/dados/regioes_saude.csv",
            code_system=SISTEMA_MUNICIPIOS,
        )
        regioes.setdefault(
            id_regiao,
            Territorio(
                country_code="BR",
                territory_id=id_regiao,
                territory_name=nome_regiao,
                territory_type="regiao_saude",
                territorial_version=VERSAO,
                source="territorio_sus/dados/regioes_saude.csv",
                code_system=SISTEMA_REGIOES,
            ),
        )
        vinculos.append(VinculoTerritorial(codigo, id_regiao))

    correspondencia = CorrespondenciaTerritorial(
        correspondence_id="municipios-para-regioes-saude-tabela-empacotada",
        source_country_code="BR",
        target_country_code="BR",
        source_code_system=SISTEMA_MUNICIPIOS,
        target_code_system=SISTEMA_REGIOES,
        source_territorial_version=VERSAO,
        target_territorial_version=VERSAO,
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        method="vinculo direto informado pela tabela empacotada",
        source="territorio_sus/dados/regioes_saude.csv",
        evidence=(
            "Demonstração estrutural do arquivo distribuído no pacote; "
            "a fonte documental e a vigência oficial precisam ser confirmadas."
        ),
        links=tuple(vinculos),
    )
    validar_correspondencia(
        correspondencia, tuple(municipios.values()), tuple(regioes.values())
    )
    registro = RegistroCorrespondencias().adicionar(correspondencia)
    restaurado = RegistroCorrespondencias.de_json(registro.para_json())
    if restaurado != registro:
        raise AssertionError("O ciclo de serialização não preservou o registro.")

    por_uf = Counter(linha["uf"].strip() for linha in linhas)
    return correspondencia, municipios, regioes, por_uf


def main():
    correspondencia, municipios, regioes, por_uf = construir_demo()
    print("Correspondência municipal -> região de saúde: VALIDADA")
    print(f"Municípios vinculados: {len(municipios):,}".replace(",", "."))
    print(f"Regiões de saúde distintas: {len(regioes):,}".replace(",", "."))
    print(f"Vínculos: {len(correspondencia.links):,}".replace(",", "."))
    print(f"Unidades federativas: {len(por_uf)}")
    print("Registro JSON: serialização e reconstrução OK")
    print("Limite: validação estrutural, não validação da fonte ou da comparabilidade epidemiológica.")


if __name__ == "__main__":
    main()
