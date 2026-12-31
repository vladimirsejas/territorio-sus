"""Uso:
python -m territorio_sus INTERNACOES REGIOES [-o resultado.xlsx]
python -m territorio_sus baixar UF ANO [ANO ...] [--regioes REGIOES]
python -m territorio_sus baixar BR ANO
python -m territorio_sus baixar AC 2022-2024 --doenca I60-I69 --csv
python -m territorio_sus hospitais SP 2024
python -m territorio_sus equador datos_abiertos_ECEH_2025.zip
python -m territorio_sus mexico Base_Saeh_Egresos_2008_2024.zip --catalogo catclues_2010_2025.csv
"""

import argparse
import sys
import zipfile
from pathlib import Path

import pandas as pd

from .adaptadores import ler_catalogo_clues, ler_egresos_inec, ler_egresos_saeh
from .cid import ler_filtro, nome_do_filtro, selecionar
from .capacidades import formatar_capacidades
from .datasus import UFS, baixar_brasil, baixar_internacoes
from .hospitais import gerar
from .regioes import (
    ENTIDADES_RESIDENCIA_ESPECIAIS,
    avaliar_regioes,
    codigo_canton,
    codigo_entidad,
    mapa_do_brasil,
    mapa_do_equador,
    mapa_do_mexico,
)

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
    "residencia_exterior": "Moradores no exterior (código 88)",
    "residencia_fora_do_dpa": "Residência com código fora da tabela oficial",
    "residencia_sem_estado": "Residência sem estado mexicano (fora de 01-32)",
    "hospital_fora_do_catalogo": "Hospital sem estado no catálogo CLUES",
    "residencia_outros_codigos": "Residência com código não classificado",
    "residencia_entidad_37": "Residência nos Estados Unidos (código 37)",
    "residencia_entidad_38": "Residência no resto da América Latina (código 38)",
    "residencia_entidad_39": "Residência em outro continente (código 39)",
    "residencia_entidad_77": "Residência ignorada (código 77)",
    "residencia_entidad_88": "Não se aplica (código 88)",
    "residencia_entidad_99": "Residência não especificada (código 99)",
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
    linhas = [
        (nome, resultado.resumo[chave])
        for chave, nome in CONTAGENS.items()
        if chave in resultado.resumo
    ]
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


def analisar_equador(tabela, nivel="provincia"):
    """Evasão e invasão no Equador, com residência no exterior contada à parte."""
    mapa = mapa_do_equador(nivel)
    fluxos = tabela.rename(columns={"cant_res": "MUNIC_RES", "cant_ubi": "MUNIC_MOV"})
    resultado = avaliar_regioes(
        fluxos, mapa, coluna_contagem="internacoes", normalizar_codigo=codigo_canton
    )
    residencia = codigo_canton(fluxos["MUNIC_RES"])
    exterior = residencia.str.startswith("88").fillna(False).astype(bool)
    desconhecida = (
        residencia.notna() & ~residencia.isin(mapa.municipio) & ~exterior
    ).fillna(False).astype(bool)
    resultado.resumo["residencia_exterior"] = int(fluxos.internacoes[exterior].sum())
    resultado.resumo["residencia_fora_do_dpa"] = int(fluxos.internacoes[desconhecida].sum())
    # O aviso sobre outros estados é do Brasil: o arquivo do INEC é nacional.
    resultado.avisos[:] = [
        x for x in resultado.avisos
        if not x.startswith(("Nenhum morador", "Regiões com menos"))
    ]
    # Há mais de 200 cantões: o aviso mostra a quantidade, e a planilha mostra quais.
    pequenas = int((resultado.regioes.internacoes_residentes < 30).sum())
    if pequenas:
        resultado.avisos.append(
            f"{pequenas} regiões têm menos de 30 egresos de moradores: leia os "
            "percentuais delas com cuidado (coluna 'Internações de moradores')."
        )
    for chave, frase in (
        ("residencia_exterior", "egresos de moradores no exterior"),
        ("residencia_fora_do_dpa", "egresos com residência fora da tabela oficial DPA 2025"),
    ):
        if resultado.resumo[chave]:
            resultado.avisos.append(
                f"{resultado.resumo[chave]} {frase}: contados à parte, fora do percentual "
                "de atendimento na própria região."
            )
    return resultado


def equador(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus equador",
        description="Mostra onde moram e onde são internadas as pessoas no Equador (INEC).",
        epilog="Baixe 'datos_abiertos' em "
               "https://www.ecuadorencifras.gob.ec/camas-y-egresos-hospitalarios/ "
               "e informe o arquivo ZIP, sem precisar extrair.",
    )
    p.add_argument("arquivos", nargs="+", help="um ou mais ZIPs ou CSVs de egresos do INEC")
    p.add_argument("--ano", nargs="+", help="ex.: 2025, ou 2022 2024, ou 2018-2025; sem isto, usa todos")
    p.add_argument("--nivel", choices=("provincia", "canton"), default="provincia",
                   help="escreva provincia (padrão) ou canton")
    p.add_argument("--doenca", nargs="+", metavar="CID", help="filtra pela reseleção da afección principal (afecprin, CIE-10; ex.: I21 I60-I69)")
    p.add_argument("--csv", action="store_true", help="grava também CSV das regiões e dos destinos")
    p.add_argument("-o", "--saida", help="planilha de saída")
    a = p.parse_args(argumentos)
    try:
        anos = ler_anos(a.ano) if a.ano else None
        faixas = ler_filtro(a.doenca) if a.doenca else None
        tabela = ler_egresos_inec(a.arquivos, anos=anos, faixas=faixas)
        usados = sorted(tabela.anio_egr.unique())
        faltam = [x for x in (anos or []) if str(x) not in usados]
        if faltam:
            raise ValueError(
                "Sem registros para o(s) ano(s) " + ", ".join(map(str, faltam))
                + " com os arquivos e filtros informados."
            )
        nome = f"EC_{'-'.join(usados)}_{a.nivel}"
        if faixas:
            nome += "_cid_" + nome_do_filtro(faixas)
        saida = a.saida or f"resultado_{nome}.xlsx"
        resultado = analisar_equador(tabela, a.nivel)
        if usados != ["2025"]:
            resultado.avisos.append(
                "Os territórios seguem a tabela DPA 2025 e o esquema foi conferido só em 2025: "
                "em outros anos, códigos de cantão e de doença podem ter mudado."
            )
        gravar(resultado, saida, faixas and nome_do_filtro(faixas))
        arquivos_csv = gravar_csv(resultado, saida) if a.csv else []
    except (ValueError, OSError, zipfile.BadZipFile) as erro:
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
    return 0


def analisar_mexico(tabela, catalogo):
    """Evasão e invasão entre os estados do México.

    ENTIDAD é residência habitual; CLUES identifica o hospital. As categorias
    especiais de ENTIDAD são preservadas em contagens próprias e nunca tratadas
    como estados ou como moradores de outro estado mexicano.
    """
    mapa = mapa_do_mexico(catalogo)
    estado_do_hospital = catalogo.set_index("clues")["clave_entidad"]
    residencia = codigo_entidad(tabela["entidad"])
    hospital = tabela["clues"].astype("string").str.strip().str.upper().map(estado_do_hospital)
    sem_estado = ~residencia.isin(mapa.municipio).fillna(False).astype(bool)
    sem_hospital = ~hospital.isin(mapa.municipio).fillna(False).astype(bool)
    usar = ~sem_estado & ~sem_hospital
    if not tabela.internacoes[usar].sum():
        raise ValueError("Nenhum egresso com estado de residência e hospital identificados.")
    fluxos = pd.DataFrame({
        "MUNIC_RES": residencia[usar],
        "MUNIC_MOV": hospital[usar],
        "internacoes": tabela.internacoes[usar],
    })
    resultado = avaliar_regioes(
        fluxos, mapa, coluna_contagem="internacoes", normalizar_codigo=codigo_entidad
    )
    total = int(tabela.internacoes.sum())
    fora_residencia = int(tabela.internacoes[sem_estado].sum())
    fora_hospital = int(tabela.internacoes[~sem_estado & sem_hospital].sum())
    resultado.resumo["total"] = total
    resultado.resumo["residencia_sem_estado"] = fora_residencia
    resultado.resumo["hospital_fora_do_catalogo"] = fora_hospital
    for codigo in ENTIDADES_RESIDENCIA_ESPECIAIS:
        resultado.resumo[f"residencia_entidad_{codigo}"] = int(
            tabela.loc[residencia.eq(codigo), "internacoes"].sum()
        )
    codigos_especiais = set(ENTIDADES_RESIDENCIA_ESPECIAIS)
    codigos_nao_classificados = (
        residencia.notna()
        & ~residencia.isin((*mapa.municipio, *codigos_especiais))
    )
    resultado.resumo["residencia_outros_codigos"] = int(
        tabela.loc[codigos_nao_classificados, "internacoes"].sum()
    )
    resultado.avisos[:] = [
        x for x in resultado.avisos if not x.startswith("Nenhum morador")
    ]
    resultado.avisos.append(
        "Só entram hospitais da Secretaría de Salud: IMSS, ISSSTE e rede privada não estão na base."
    )
    if fora_residencia:
        codigos = (
            tabela[sem_estado].assign(c=residencia[sem_estado].fillna("vazio"))
            .groupby("c")["internacoes"].sum()
        )
        detalhe = ", ".join(f"{c}: {int(n)}" for c, n in codigos.items())
        rotulos = {
            codigo: ENTIDADES_RESIDENCIA_ESPECIAIS[codigo]
            for codigo in codigos.index if codigo in ENTIDADES_RESIDENCIA_ESPECIAIS
        }
        partes = [
            f"{codigo} ({rotulos[codigo]}): {int(n)}" if codigo in rotulos
            else f"{codigo}: {int(n)}"
            for codigo, n in codigos.items()
        ]
        detalhe = ", ".join(partes)
        resultado.avisos.append(
            f"{fora_residencia} egresos com residência fora dos 32 estados mexicanos "
            f"foram excluídos dos percentuais; categorias/códigos: {detalhe}. "
            "Consulte o dicionário SAEH do INSP."
        )
    if fora_hospital:
        resultado.avisos.append(
            f"{fora_hospital} egressos com hospital ausente ou sem estado no catálogo CLUES ficaram fora dos percentuais."
        )
    return resultado


def mexico(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus mexico",
        description="Compara a entidade de residência habitual com a entidade do hospital "
                    "identificado pela CLUES (hospitais da Secretaría de Salud).",
        epilog="Baixe a base 'SAEH Secretaría de Salud' em "
               "https://riisp.insp.mx/nada/index.php/catalog/18 (ZIP, sem precisar extrair) "
               "e o catálogo CLUES da DGIS (baixe o XLSX oficial e exporte como CSV "
               "com as colunas clues, clave_entidad e nombre_entidad).",
    )
    p.add_argument("arquivos", nargs="+", help="o ZIP do INSP, ou CSVs com as mesmas colunas")
    p.add_argument("--catalogo", required=True, help="arquivo CSV do catálogo CLUES")
    p.add_argument("--ano", nargs="+", help="ex.: 2024, ou 2022 2024, ou 2008-2024; sem isto, usa todos")
    p.add_argument("--doenca", nargs="+", metavar="CID", help="só estas causas, por CID-10 (ex.: I21 I60-I69)")
    p.add_argument("--csv", action="store_true", help="grava também CSV das regiões e dos destinos")
    p.add_argument("-o", "--saida", help="planilha de saída")
    a = p.parse_args(argumentos)
    try:
        anos = ler_anos(a.ano) if a.ano else None
        faixas = ler_filtro(a.doenca) if a.doenca else None
        catalogo = ler_catalogo_clues(a.catalogo)
        mapa_do_mexico(catalogo)  # recusa catálogo errado antes da leitura demorada
        print("Lendo a base. O arquivo completo tem dezenas de milhões de linhas e demora.")
        tabela = ler_egresos_saeh(
            a.arquivos, anos=anos, faixas=faixas,
            progresso=lambda n: print(f"  {n} linhas lidas", file=sys.stderr),
        )
        usados = sorted(x.strip() for x in tabela.anio_base.unique())
        faltam = [x for x in (anos or []) if str(x) not in usados]
        if faltam:
            raise ValueError(
                "Sem registros para o(s) ano(s) " + ", ".join(map(str, faltam))
                + " com os arquivos e filtros informados."
            )
        nome = f"MX_{nome_dos_anos([int(x) for x in usados])}"
        if faixas:
            nome += "_cid_" + nome_do_filtro(faixas)
        saida = a.saida or f"resultado_{nome}.xlsx"
        resultado = analisar_mexico(tabela, catalogo)
        gravar(resultado, saida, faixas and nome_do_filtro(faixas))
        arquivos_csv = gravar_csv(resultado, saida) if a.csv else []
    except (ValueError, OSError, zipfile.BadZipFile) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print(f"Planilha gravada em {saida}")
    for arquivo in arquivos_csv:
        print(f"CSV gravado em {arquivo}")
    geral = resultado.resumo["pct_dentro_geral"]
    if geral is not None:
        print(f"Atendidos no próprio estado: {geral:.1f}%")
    for aviso in resultado.avisos:
        print(f"Aviso: {aviso}")
    return 0


def capacidades(argumentos):
    p = argparse.ArgumentParser(
        prog="territorio_sus capacidades",
        description="Lista somente as capacidades efetivamente implementadas.",
    )
    p.add_argument("--pais", help="código de duas letras (ex.: BR)")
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
    if argumentos[:1] == ["equador"]:
        return equador(argumentos[1:])
    if argumentos[:1] == ["mexico"]:
        return mexico(argumentos[1:])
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
