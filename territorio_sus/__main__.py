"""Uso: python -m territorio_sus INTERNACOES REGIOES [-o resultado.xlsx]"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from .regioes import avaliar_regioes

NOMES = {
    "regiao": "Região",
    "internacoes_residentes": "Internações de moradores",
    "atendidas_dentro": "Atendidas na própria região",
    "atendidas_fora": "Atendidas fora",
    "pct_dentro": "% na própria região",
    "pct_evasao": "% fora (evasão)",
    "atendimentos_na_regiao": "Atendimentos feitos na região",
    "de_fora": "De moradores de fora",
    "pct_invasao": "% de fora (invasão)",
    "destino": "Foram para",
    "internacoes": "Internações",
    "pct_das_saidas": "% das saídas",
}

CONTAGENS = {
    "total": "Internações lidas",
    "usados": "Internações usadas",
    "fora_codigo_invalido": "Fora: código de município inválido",
    "fora_moradia_e_atendimento_fora_do_mapa": "Fora: nada a ver com as regiões",
    "moradores_de_fora_atendidos_no_mapa": "Moradores de fora atendidos nas regiões",
    "moradores_do_mapa_atendidos_fora_dele": "Moradores atendidos fora de todas as regiões",
    "pct_dentro_geral": "% geral atendido na própria região",
}


def ler(caminho, colunas):
    """Lê só as colunas pedidas de um CSV (vírgula ou ponto e vírgula) ou Parquet."""
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ValueError(f"Arquivo não encontrado: {caminho}")
    if caminho.suffix.lower() == ".parquet":
        return pd.read_parquet(caminho, columns=colunas)
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            with caminho.open(encoding=codificacao) as arquivo:
                cabecalho = arquivo.readline()
            separador = ";" if ";" in cabecalho else ","
            tabela = pd.read_csv(
                caminho,
                sep=separador,
                encoding=codificacao,
                dtype=str,
                usecols=lambda nome: nome.strip() in colunas,
            )
            break
        except UnicodeDecodeError:
            continue
    tabela.columns = tabela.columns.str.strip()
    faltam = [c for c in colunas if c not in tabela.columns]
    if faltam:
        raise ValueError(f"{caminho.name}: faltam as colunas {', '.join(faltam)}.")
    return tabela


def gravar(resultado, saida):
    contagens = pd.DataFrame(
        [(nome, resultado.resumo[chave]) for chave, nome in CONTAGENS.items()],
        columns=["O que foi contado", "Valor"],
    )
    avisos = pd.DataFrame({"Avisos": resultado.avisos or ["Nenhum aviso."]})
    abas = {
        "Regiões": resultado.regioes,
        "Para onde vão": resultado.destinos,
        "Contagem": contagens,
        "Avisos": avisos,
    }
    with pd.ExcelWriter(saida, engine="openpyxl") as planilha:
        for nome, tabela in abas.items():
            tabela.rename(columns=NOMES).round(1).to_excel(
                planilha, sheet_name=nome, index=False
            )
            aba = planilha.sheets[nome]
            aba.freeze_panes = "A2"
            for coluna in aba.columns:
                largura = max(len(str(c.value or "")) for c in coluna)
                aba.column_dimensions[coluna[0].column_letter].width = min(
                    largura + 2, 90
                )


def main(argumentos=None):
    p = argparse.ArgumentParser(
        prog="territorio_sus",
        description="Mostra se cada região de saúde atende os próprios moradores.",
    )
    p.add_argument("internacoes", help="CSV ou Parquet com MUNIC_RES e MUNIC_MOV")
    p.add_argument("regioes", help="CSV ou Parquet com municipio e regiao")
    p.add_argument("-o", "--saida", default="resultado.xlsx", help="planilha de saída")
    p.add_argument("--coluna-contagem", help="use se as internações já vierem somadas")
    a = p.parse_args(argumentos)

    colunas = ["MUNIC_RES", "MUNIC_MOV"]
    if a.coluna_contagem:
        colunas.append(a.coluna_contagem)
    try:
        resultado = avaliar_regioes(
            ler(a.internacoes, colunas),
            ler(a.regioes, ["municipio", "regiao"]),
            coluna_contagem=a.coluna_contagem,
        )
        gravar(resultado, a.saida)
    except (ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(f"Planilha gravada em {a.saida}")
    for aviso in resultado.avisos:
        print(f"Aviso: {aviso}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
