"""Uso:
python -m territorio_sus INTERNACOES REGIOES [-o resultado.xlsx]
python -m territorio_sus baixar UF ANO [ANO ...] [--regioes REGIOES]
python -m territorio_sus baixar BR ANO
python -m territorio_sus baixar AC 2022-2024 --doenca I60-I69 --csv
python -m territorio_sus hospitais SP 2024
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from .cid import ler_filtro, nome_do_filtro, selecionar
from .capacidades import formatar_capacidades
from .datasus import UFS, baixar_brasil, baixar_internacoes
from .hospitais import gerar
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


def gravar(resultado, saida, filtro=None):
    linhas = [(nome, resultado.resumo[chave]) for chave, nome in CONTAGENS.items()]
    if filtro:
        linhas.append(("Filtro CID-10 (diagnóstico principal)", filtro))
    contagens = pd.DataFrame(linhas, columns=["O que foi contado", "Valor"])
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


def gravar_csv(resultado, saida):
    """Grava as abas de regiões e de destinos em CSV ao lado da planilha."""
    base = Path(saida).with_suffix("")
    arquivos = []
    for sufixo, tabela in (("regioes", resultado.regioes), ("destinos", resultado.destinos)):
        arquivo = base.with_name(f"{base.name}_{sufixo}.csv")
        tabela.to_csv(arquivo, index=False, encoding="utf-8-sig")
        arquivos.append(str(arquivo))
    return arquivos


def ler_anos(textos):
    """["2022-2024"] ou ["2022", "2024"] em uma lista ordenada de anos."""
    anos = set()
    for texto in textos:
        inicio, traco, fim = texto.partition("-")
        try:
            inicio = int(inicio)
            fim = int(fim) if traco else inicio
        except ValueError:
            raise ValueError(f"Ano inválido: {texto}. Use 2025 ou 2022-2024.") from None
        if fim < inicio:
            raise ValueError(f"Faixa de anos invertida: {texto}.")
        anos.update(range(inicio, fim + 1))
    return sorted(anos)


def nome_dos_anos(anos):
    if len(anos) > 1 and anos == list(range(anos[0], anos[-1] + 1)):
        return f"{anos[0]}-{anos[-1]}"
    return "-".join(map(str, anos))


def somar_anos(tabelas):
    if len(tabelas) == 1:
        return tabelas[0]
    return (
        pd.concat(tabelas)
        .groupby(["MUNIC_RES", "MUNIC_MOV"], as_index=False)["internacoes"]
        .sum()
    )


def baixar(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus baixar",
        description="Baixa as internações direto do DataSUS e gera a planilha das regiões.",
    )
    p.add_argument("uf", help="sigla do estado (ex.: SP) ou BR para o país inteiro")
    p.add_argument("ano", nargs="+", help="um ano (2025), vários (2022 2024) ou faixa (2022-2024)")
    p.add_argument("--doenca", nargs="+", metavar="CID", help="só estas causas, por CID-10 no diagnóstico principal (ex.: I21 I60-I69)")
    p.add_argument("--csv", action="store_true", help="grava também CSV das regiões e dos destinos")
    p.add_argument("--meses", type=int, nargs="+", help="padrão: o ano inteiro")
    p.add_argument("--regioes", help="outra lista de regiões; o padrão é a que vem no pacote")
    p.add_argument("-o", "--saida", help="planilha de saída")
    a = p.parse_args(argumentos)

    uf = a.uf.upper()
    try:
        anos = ler_anos(a.ano)
        faixas = ler_filtro(a.doenca) if a.doenca else None
        sufixo = ""
        if a.meses:
            sufixo += "_meses_" + "-".join(f"{m:02d}" for m in sorted(set(a.meses)))
        if faixas:
            sufixo += "_cid_" + nome_do_filtro(faixas)
        nome = f"{uf}_{nome_dos_anos(anos)}{sufixo}"
        saida = a.saida or f"resultado_{nome}.xlsx"
        if uf != "BR" and uf not in UFS:
            raise ValueError(f"Estado desconhecido: {a.uf}. Use a sigla (ex.: SP) ou BR.")
        if a.regioes:
            mapa = ler(a.regioes, ["municipio", "regiao"])
        else:
            mapa = mapa_do_brasil(None if uf == "BR" else uf)
        if uf == "BR":
            parciais = [Path(f"parcial_{uf}_{ano}{sufixo}.csv") for ano in anos]
            internacoes = somar_anos([
                baixar_brasil(ano, a.meses, parcial=parcial, doencas=a.doenca,
                              manter_parcial=len(anos) > 1)
                for ano, parcial in zip(anos, parciais)
            ])
            for parcial in parciais:
                parcial.unlink(missing_ok=True)
        else:
            internacoes = somar_anos(
                [baixar_internacoes(uf, ano, a.meses, doencas=a.doenca) for ano in anos]
            )
        internacoes.to_csv(f"internacoes_{nome}.csv", index=False)
        total = int(internacoes["internacoes"].sum())
        print(f"{total} internações somadas em internacoes_{nome}.csv")
        resultado = avaliar_regioes(internacoes, mapa, coluna_contagem="internacoes")
        if uf == "BR":
            # O aviso sobre outros estados não vale quando o país inteiro entrou.
            resultado.avisos[:] = [
                x for x in resultado.avisos if not x.startswith("Nenhum morador")
            ]
        gravar(resultado, saida, faixas and nome_do_filtro(faixas))
        arquivos_csv = gravar_csv(resultado, saida) if a.csv else []
    except (ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(f"Planilha gravada em {saida}")
    for arquivo in arquivos_csv:
        print(f"CSV gravado em {arquivo}")
    geral = resultado.resumo["pct_dentro_geral"]
    if geral is not None:
        print(f"Atendidos na própria região: {geral:.1f}%")
    for aviso in resultado.avisos:
        print(f"Aviso: {aviso}")
    if uf != "BR":
        print("Atenção: só entram hospitais do estado baixado.")
    return 0


def hospitais(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus hospitais",
        description="Leitos, internações e tratamento do câncer por região, para a ficha "
                    "do Mosaico SUS.",
    )
    p.add_argument("uf", help="sigla do estado (ex.: SP)")
    p.add_argument("ano", type=int, help="ano fechado (ex.: 2024)")
    p.add_argument("-o", "--saida", help="arquivo CSV de saída")
    a = p.parse_args(argumentos)
    try:
        saida = gerar(a.uf, a.ano, a.saida)
    except (ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print(f"Arquivo gravado em {saida}")
    print("Atenção: internações e tratamentos contam só hospitais do próprio estado.")
    return 0


def capacidades(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus capacidades",
        description="Lista somente as capacidades efetivamente implementadas.",
    )
    p.add_argument("--pais", help="código ISO de duas letras (ex.: BR)")
    a = p.parse_args(argumentos)
    try:
        print(formatar_capacidades(a.pais))
    except ValueError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


def main(argumentos=None):
    argumentos = sys.argv[1:] if argumentos is None else list(argumentos)
    if argumentos[:1] == ["capacidades"]:
        return capacidades(argumentos[1:])
    if argumentos[:1] == ["hospitais"]:
        return hospitais(argumentos[1:])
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
    p.add_argument("--doenca", nargs="+", metavar="CID", help="filtra pela coluna DIAG_PRINC (ex.: I21 I60-I69)")
    p.add_argument("--csv", action="store_true", help="grava também CSV das regiões e dos destinos")
    a = p.parse_args(argumentos)

    colunas = ["MUNIC_RES", "MUNIC_MOV"]
    if a.coluna_contagem:
        colunas.append(a.coluna_contagem)
    try:
        faixas = ler_filtro(a.doenca) if a.doenca else None
        if faixas:
            colunas.append("DIAG_PRINC")
        internacoes = ler(a.internacoes, colunas)
        if faixas:
            internacoes = internacoes[selecionar(internacoes["DIAG_PRINC"], faixas)]
        resultado = avaliar_regioes(
            internacoes,
            ler(a.regioes, ["municipio", "regiao"]),
            coluna_contagem=a.coluna_contagem,
        )
        gravar(resultado, a.saida, faixas and nome_do_filtro(faixas))
        arquivos_csv = gravar_csv(resultado, a.saida) if a.csv else []
    except (ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(f"Planilha gravada em {a.saida}")
    for arquivo in arquivos_csv:
        print(f"CSV gravado em {arquivo}")
    for aviso in resultado.avisos:
        print(f"Aviso: {aviso}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
