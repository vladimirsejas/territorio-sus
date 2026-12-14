"""Uso:
python -m territorio_sus INTERNACOES REGIOES [-o resultado.xlsx]
python -m territorio_sus baixar UF ANO [--regioes REGIOES]
python -m territorio_sus baixar BR ANO
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from .datasus import UFS, baixar_brasil, baixar_internacoes
from .regioes import avaliar_regioes, mapa_do_brasil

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


def baixar(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus baixar",
        description="Baixa as internações direto do DataSUS e gera a planilha das regiões.",
    )
    p.add_argument("uf", help="sigla do estado (ex.: SP) ou BR para o país inteiro")
    p.add_argument("ano", type=int)
    p.add_argument("--meses", type=int, nargs="+", help="padrão: o ano inteiro")
    p.add_argument("--regioes", help="outra lista de regiões; o padrão é a que vem no pacote")
    p.add_argument("-o", "--saida", help="planilha de saída")
    a = p.parse_args(argumentos)

    uf = a.uf.upper()
    nome = f"{uf}_{a.ano}"
    if a.meses:
        nome += "_meses_" + "-".join(f"{m:02d}" for m in sorted(set(a.meses)))
    saida = a.saida or f"resultado_{nome}.xlsx"
    try:
        if uf != "BR" and uf not in UFS:
            raise ValueError(f"Estado desconhecido: {a.uf}. Use a sigla (ex.: SP) ou BR.")
        if a.regioes:
            mapa = ler(a.regioes, ["municipio", "regiao"])
        else:
            mapa = mapa_do_brasil(None if uf == "BR" else uf)
        if uf == "BR":
            internacoes = baixar_brasil(a.ano, a.meses, parcial=f"parcial_{nome}.csv")
        else:
            internacoes = baixar_internacoes(uf, a.ano, a.meses)
        internacoes.to_csv(f"internacoes_{nome}.csv", index=False)
        total = int(internacoes["internacoes"].sum())
        print(f"{total} internações somadas em internacoes_{nome}.csv")
        resultado = avaliar_regioes(internacoes, mapa, coluna_contagem="internacoes")
        if uf == "BR":
            # O aviso sobre outros estados não vale quando o país inteiro entrou.
            resultado.avisos[:] = [
                x for x in resultado.avisos if not x.startswith("Nenhum morador")
            ]
        gravar(resultado, saida)
    except (ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(f"Planilha gravada em {saida}")
    geral = resultado.resumo["pct_dentro_geral"]
    if geral is not None:
        print(f"Atendidos na própria região: {geral:.1f}%")
    for aviso in resultado.avisos:
        print(f"Aviso: {aviso}")
    if uf != "BR":
        print("Atenção: só entram hospitais do estado baixado.")
    return 0


def main(argumentos=None):
    argumentos = sys.argv[1:] if argumentos is None else list(argumentos)
    if argumentos[:1] == ["baixar"]:
        return baixar(argumentos[1:])
    p = argparse.ArgumentParser(
        prog="territorio_sus",
        description="Mostra se cada região de saúde atende os próprios moradores.",
        epilog="Para baixar os dados do DataSUS: python -m territorio_sus baixar -h",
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
