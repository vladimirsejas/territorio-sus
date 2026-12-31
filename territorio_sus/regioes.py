"""Quanto cada região de saúde atende as internações dos próprios moradores."""

from dataclasses import dataclass
from importlib import resources

import pandas as pd


@dataclass
class Resultado:
    """Saída de `avaliar_regioes`.

    regioes: uma linha por região do mapa.
    resumo: contagem de registros usados e deixados de fora.
    destinos: para onde vão os moradores que saem de cada região.
    avisos: frases sobre problemas que afetam a leitura dos números.
    """

    regioes: pd.DataFrame
    resumo: dict
    avisos: list
    destinos: pd.DataFrame


def mapa_do_brasil(uf=None):
    """As regiões de saúde que vêm com o pacote (municipio, regiao, uf).

    Informe a sigla de um estado para receber só as regiões dele.
    """
    arquivo = resources.files("territorio_sus") / "dados" / "regioes_saude.csv"
    with arquivo.open(encoding="utf-8") as aberto:
        tabela = pd.read_csv(aberto, dtype=str)
    if uf is None:
        return tabela
    recorte = tabela[tabela.uf == uf.upper()].reset_index(drop=True)
    if recorte.empty:
        raise ValueError(f"Estado desconhecido: {uf}. Use a sigla, por exemplo SP.")
    return recorte


def _codigo(serie):
    """Código IBGE com 6 dígitos (o SIH não usa o 7º). Inválido vira <NA>."""
    texto = serie.astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
    return texto.where(texto.str.fullmatch(r"[0-9]{6,7}")).str.slice(0, 6)


def _ler_mapa(mapa, normalizar=_codigo):
    obrigatorias = {"municipio", "regiao"}
    faltam = obrigatorias - set(mapa.columns)
    if faltam:
        raise ValueError("Mapa sem as colunas: " + ", ".join(sorted(faltam)))
    tabela = pd.DataFrame(
        {"municipio": normalizar(mapa["municipio"]), "regiao": mapa["regiao"]}
    )
    if tabela.isna().any().any():
        raise ValueError("O mapa tem município inválido ou sem região.")
    tabela = tabela.drop_duplicates()
    repetidos = tabela.municipio[tabela.municipio.duplicated()]
    if len(repetidos):
        raise ValueError(
            "Município em mais de uma região: " + ", ".join(sorted(set(repetidos)))
        )
    return tabela.set_index("municipio")["regiao"]


def _percentual(parte, total):
    return (100 * parte / total.where(total > 0)).astype(float)


def avaliar_regioes(
    internacoes, mapa, coluna_contagem=None, minimo=30, normalizar_codigo=None
):
    """Mede atendimento dentro da região, evasão e invasão.

    internacoes: DataFrame com MUNIC_RES (onde o paciente mora) e MUNIC_MOV
        (onde foi internado). Uma linha por internação, ou use
        `coluna_contagem` se a tabela já vier somada.
    mapa: DataFrame com as colunas `municipio` e `regiao`.
    minimo: regiões com menos internações de moradores recebem um aviso.
    normalizar_codigo: função série -> série para o código territorial de outro
        país (inválido deve virar <NA>). O padrão é o código IBGE do SIH.
    """
    if isinstance(minimo, bool) or not isinstance(minimo, int) or minimo < 0:
        raise ValueError("minimo deve ser um inteiro maior ou igual a zero.")
    normalizar = normalizar_codigo or _codigo
    regiao_de = _ler_mapa(mapa, normalizar)

    obrigatorias = {"MUNIC_RES", "MUNIC_MOV"}
    faltam = obrigatorias - set(internacoes.columns)
    if faltam:
        raise ValueError("Tabela de internações sem as colunas: " + ", ".join(sorted(faltam)))
    if coluna_contagem is not None and coluna_contagem not in internacoes.columns:
        raise ValueError(f"Coluna de contagem ausente: {coluna_contagem}")

    # A análise é posicional: índices duplicados não podem provocar alinhamento
    # ambíguo entre residência, atendimento e contagem.
    internacoes = internacoes.reset_index(drop=True)
    if coluna_contagem is None:
        n = pd.Series(1, index=internacoes.index)
    else:
        n = pd.to_numeric(internacoes[coluna_contagem], errors="coerce")
        if n.isna().any() or (n < 0).any() or (n % 1 != 0).any():
            raise ValueError(f"'{coluna_contagem}' deve ter só inteiros >= 0.")

    res = normalizar(internacoes["MUNIC_RES"])
    mov = normalizar(internacoes["MUNIC_MOV"])
    dados = pd.DataFrame(
        {
            "moradia": res.map(regiao_de),
            "atendimento": mov.map(regiao_de),
            "n": n.astype("int64"),
        }
    )

    invalido = res.isna() | mov.isna()
    fora_do_mapa = ~invalido & dados.moradia.isna() & dados.atendimento.isna()
    usados = dados[~invalido & ~fora_do_mapa]

    dentro = usados.moradia == usados.atendimento
    regioes = pd.DataFrame(index=pd.Index(sorted(regiao_de.unique()), name="regiao"))

    def somar(linhas, coluna):
        soma = linhas.groupby(coluna)["n"].sum()
        return soma.reindex(regioes.index, fill_value=0).astype("int64")

    regioes["internacoes_residentes"] = somar(usados, "moradia")
    regioes["atendidas_dentro"] = somar(usados[dentro], "moradia")
    regioes["atendidas_fora"] = (
        regioes.internacoes_residentes - regioes.atendidas_dentro
    )
    regioes["pct_dentro"] = _percentual(
        regioes.atendidas_dentro, regioes.internacoes_residentes
    )
    regioes["pct_evasao"] = _percentual(
        regioes.atendidas_fora, regioes.internacoes_residentes
    )
    regioes["atendimentos_na_regiao"] = somar(usados, "atendimento")
    regioes["de_fora"] = regioes.atendimentos_na_regiao - regioes.atendidas_dentro
    regioes["pct_invasao"] = _percentual(
        regioes.de_fora, regioes.atendimentos_na_regiao
    )

    moradores_no_mapa = usados.moradia.notna()
    resumo = {
        "total": int(dados.n.sum()),
        "usados": int(usados.n.sum()),
        "fora_codigo_invalido": int(dados.n[invalido].sum()),
        "fora_moradia_e_atendimento_fora_do_mapa": int(dados.n[fora_do_mapa].sum()),
        "moradores_de_fora_atendidos_no_mapa": int(usados.n[~moradores_no_mapa].sum()),
        "moradores_do_mapa_atendidos_fora_dele": int(
            usados.n[usados.atendimento.isna()].sum()
        ),
    }
    total_moradores = int(usados.n[moradores_no_mapa].sum())
    resumo["pct_dentro_geral"] = (
        100 * int(usados.n[dentro].sum()) / total_moradores if total_moradores else None
    )

    avisos = []
    if resumo["fora_codigo_invalido"]:
        avisos.append(
            f"{resumo['fora_codigo_invalido']} internações com código de município "
            "inválido ficaram de fora."
        )
    if total_moradores and not resumo["moradores_do_mapa_atendidos_fora_dele"]:
        avisos.append(
            "Nenhum morador aparece atendido fora do mapa. Se a tabela tem só os "
            "hospitais de um estado, a evasão para outros estados não é contada."
        )
    pequenas = regioes.index[regioes.internacoes_residentes < minimo]
    if len(pequenas):
        avisos.append(
            f"Regiões com menos de {minimo} internações de moradores: "
            + ", ".join(map(str, pequenas))
            + "."
        )

    saiu = usados[moradores_no_mapa & ~dentro]
    destinos = (
        saiu.assign(atendimento=saiu.atendimento.astype(object).fillna("Fora do mapa"))
        .groupby(["moradia", "atendimento"], as_index=False)["n"]
        .sum()
        .rename(columns={"moradia": "regiao", "atendimento": "destino", "n": "internacoes"})
    )
    destinos["pct_das_saidas"] = _percentual(
        destinos.internacoes,
        destinos.groupby("regiao")["internacoes"].transform("sum"),
    )
    destinos = destinos.sort_values(
        ["regiao", "internacoes"], ascending=[True, False], ignore_index=True
    )

    return Resultado(regioes.reset_index(), resumo, avisos, destinos)


def codigo_canton(serie):
    """Código de cantão do Equador (DPA, 4 dígitos). Inválido vira <NA>."""
    texto = serie.astype("string").str.strip()
    return texto.where(texto.str.fullmatch(r"[0-9]{4}"))


def mapa_do_equador(nivel="provincia"):
    """Cantões do Equador (DPA 2025) agrupados por `provincia` ou por `canton`."""
    if nivel not in ("provincia", "canton"):
        raise ValueError("nivel deve ser 'provincia' ou 'canton'.")
    arquivo = resources.files("territorio_sus") / "dados" / "equador_dpa2025.csv"
    with arquivo.open(encoding="utf-8") as aberto:
        tabela = pd.read_csv(aberto, dtype=str)
    if nivel == "provincia":
        tabela["regiao"] = tabela.provincia + " - EC"
    else:
        tabela["regiao"] = (
            tabela.canton + " - " + tabela.provincia + " (" + tabela.municipio + ")"
        )
    return tabela[["municipio", "regiao"]]


# Os 32 estados do México nos códigos do catálogo CLUES.
ESTADOS_MEXICO = tuple(f"{n:02d}" for n in range(1, 33))

# Categorias oficiais da variável ENTIDAD no dicionário SAEH/INSP.
ENTIDADES_RESIDENCIA_ESPECIAIS = {
    "37": "Estados Unidos de América",
    "38": "Resto de América Latina",
    "39": "Otro continente",
    "77": "Se ignora",
    "88": "No aplica",
    "99": "No especificado",
}


def codigo_entidad(serie):
    """Código de estado do México (2 dígitos). Inválido vira <NA>."""
    texto = serie.astype("string").str.strip()
    texto = texto.where(~texto.str.fullmatch(r"[0-9]").fillna(False), "0" + texto)
    return texto.where(texto.str.fullmatch(r"[0-9]{2}"))


def mapa_do_mexico(catalogo):
    """Estados do México com o nome lido do catálogo CLUES informado."""
    nomes = (
        catalogo[catalogo.clave_entidad.isin(ESTADOS_MEXICO)]
        .drop_duplicates("clave_entidad")
        .sort_values("clave_entidad")
    )
    faltam = sorted(set(ESTADOS_MEXICO) - set(nomes.clave_entidad))
    if faltam:
        raise ValueError("Catálogo CLUES sem os estados: " + ", ".join(faltam) + ".")
    return pd.DataFrame({
        "municipio": nomes.clave_entidad.to_list(),
        "regiao": (nomes.nombre_entidad + " - MX").to_list(),
    })
