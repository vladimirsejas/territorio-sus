"""Adaptadores mínimos entre resultados nacionais e contratos comuns."""

import io
import math
import re
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

import pandas as pd

from .cid import selecionar

from .contratos import Fluxo


def _codigo_municipio(valor, coluna, posicao):
    """Normaliza códigos SIH numéricos sem manter o sufixo decimal .0."""
    if pd.isna(valor):
        raise ValueError(f"{coluna} vazio na posição {posicao}.")
    codigo = str(valor).strip()
    if codigo.lower() in {"", "nan", "none", "<na>"}:
        raise ValueError(f"{coluna} vazio na posição {posicao}.")
    if codigo.endswith(".0") and codigo[:-2].isdigit():
        codigo = codigo[:-2]
    if not codigo.isdigit() or len(codigo) not in (6, 7):
        raise ValueError(
            f"{coluna} inválido na posição {posicao}: esperado código SIH de 6 ou 7 dígitos."
        )
    return codigo[:6]


def adaptar_fluxos_sih(tabela, ano, territorial_version="regioes_saude.csv"):
    """Converte a saída agregada do SIH em fluxos do contrato comum.

    Espera MUNIC_RES, MUNIC_MOV e, opcionalmente, internacoes. Sem a coluna
    internacoes, cada linha é tratada como um evento. A unidade é AIH, não
    pessoa única. Códigos municipais seguem a convenção de 6 dígitos do SIH;
    o sétimo dígito, quando presente, é descartado.
    """
    obrigatorias = {"MUNIC_RES", "MUNIC_MOV"}
    faltam = obrigatorias - set(tabela.columns)
    if faltam:
        raise ValueError("Tabela SIH sem as colunas: " + ", ".join(sorted(faltam)))

    if isinstance(ano, bool) or not isinstance(ano, int) or not 1 <= ano <= 9999:
        raise ValueError("ano deve ser um inteiro válido.")

    quantidade = tabela["internacoes"] if "internacoes" in tabela else None
    resultado = []
    for posicao, (_, linha) in enumerate(tabela.iterrows()):
        residencia = _codigo_municipio(linha["MUNIC_RES"], "MUNIC_RES", posicao)
        atendimento = _codigo_municipio(linha["MUNIC_MOV"], "MUNIC_MOV", posicao)

        valor = 1 if quantidade is None else quantidade.iloc[posicao]
        if pd.isna(valor) or isinstance(valor, bool):
            raise ValueError(f"Contagem inválida na posição {posicao}.")
        try:
            numero = int(valor)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f"Contagem inválida na posição {posicao}.") from None
        if numero != valor or numero < 0:
            raise ValueError(f"Contagem inválida na posição {posicao}.")
        resultado.append(
            Fluxo(
                country_code="BR",
                residence_territory_id=residencia,
                service_territory_id=atendimento,
                period=str(ano),
                event_type="internacao",
                event_unit="AIH",
                count=numero,
                source="SIH/SUS",
                territorial_version=territorial_version,
            )
        )
    return tuple(resultado)



@runtime_checkable
class AdaptadorNacional(Protocol):
    """Interface mínima para adaptadores nacionais de dados agregados."""

    country_code: str
    source_id: str
    event_unit: str
    code_system: str

    def adaptar(self, tabela, **opcoes) -> tuple:
        """Converte a estrutura nacional para contratos comuns."""
        ...


class AdaptadorSIH:
    """Adaptador brasileiro SIH; preserva a função pública histórica."""

    country_code = "BR"
    source_id = "SIH/SUS"
    event_unit = "AIH"
    code_system = "IBGE"

    def adaptar(self, tabela, *, ano, territorial_version="regioes_saude.csv"):
        return adaptar_fluxos_sih(
            tabela, ano=ano, territorial_version=territorial_version
        )



def _codigo_deis(valor, coluna, posicao, *, comprimento=None):
    """Preserva códigos DPA como texto; '*' representa código não informado."""
    if pd.isna(valor) or isinstance(valor, bool):
        return None
    codigo = str(valor).strip()
    if codigo in {"", "*"}:
        return None
    if codigo.endswith(".0") and codigo[:-2].isdigit():
        codigo = codigo[:-2]
    if not codigo.isdigit():
        raise ValueError(f"{coluna} inválido na posição {posicao}: esperado código numérico DEIS/DPA.")
    if comprimento is not None and len(codigo) != comprimento:
        raise ValueError(
            f"{coluna} inválido na posição {posicao}: esperado código de {comprimento} dígitos."
        )
    return codigo


def _inteiro_deis(valor, coluna, posicao, *, obrigatorio=False):
    """Lê inteiros numéricos; '*' e vazio são valores não informados."""
    if pd.isna(valor) or isinstance(valor, bool):
        if obrigatorio:
            raise ValueError(f"{coluna} vazio ou inválido na posição {posicao}.")
        return None
    texto = str(valor).strip()
    if texto in {"", "*"}:
        if obrigatorio:
            raise ValueError(f"{coluna} vazio ou inválido na posição {posicao}.")
        return None
    try:
        numero = float(texto)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{coluna} inválido na posição {posicao}.") from None
    if not math.isfinite(numero) or not numero.is_integer() or numero < 0:
        raise ValueError(f"{coluna} inválido na posição {posicao}: esperado inteiro não negativo.")
    return int(numero)


def _coluna_ano_deis(colunas):
    candidatas = [nome for nome in ("ANO_EGRESO", "AÑO_EGRESO") if nome in colunas]
    if not candidatas:
        raise ValueError("Base DEIS sem a coluna obrigatória ANO_EGRESO.")
    if len(candidatas) > 1:
        raise ValueError("Base DEIS contém colunas de ano ambíguas: ANO_EGRESO e AÑO_EGRESO.")
    return candidatas[0]


def _texto_deis(valor):
    if pd.isna(valor):
        return None
    texto = str(valor).strip()
    return None if texto in {"", "*"} else texto


def _mes_deis(valor, coluna, posicao):
    if pd.isna(valor) or str(valor).strip() in {"", "*"}:
        return None
    try:
        valor = float(valor)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{coluna} inválido na posição {posicao}.") from None
    if not math.isfinite(valor) or not valor.is_integer() or not 1 <= valor <= 12:
        raise ValueError(f"{coluna} inválido na posição {posicao}: esperado mês entre 1 e 12.")
    return int(valor)


@dataclass(frozen=True)
class EgresoHospitalario:
    """Registro de egreso DEIS identificado pela comuna de residência.

    Não contém comuna de atendimento: não representa um fluxo origem-destino.
    Uma linha corresponde a um egreso hospitalario, não a uma pessoa única.
    """
    country_code: str
    residence_commune_id: str | None
    year: int | None
    source: str = "DEIS/MINSAL"
    residence_region_id: str | None = None
    diagnosis_primary: str | None = None
    external_cause_diagnosis: str | None = None
    sex: str | None = None
    age_years: int | None = None
    age_group: str | None = None
    length_of_stay_days: int | None = None
    discharge_condition: str | None = None
    main_surgical_intervention: str | None = None
    main_procedure: str | None = None
    residence_commune_name: str | None = None
    residence_region_name: str | None = None
    provider_ownership: str | None = None
    health_insurance_code: str | None = None
    health_insurance_name: str | None = None
    origin_country: str | None = None
    ethnicity: str | None = None
    discharge_month: int | None = None

    def __post_init__(self):
        if self.country_code != "CL":
            raise ValueError("EgresoHospitalario DEIS exige country_code='CL'.")
        if self.residence_commune_id is not None:
            object.__setattr__(
                self, "residence_commune_id",
                _codigo_deis(self.residence_commune_id, "COMUNA_RESIDENCIA", 0, comprimento=5),
            )
        if self.residence_region_id is not None:
            object.__setattr__(
                self, "residence_region_id",
                _codigo_deis(self.residence_region_id, "REGION_RESIDENCIA", 0, comprimento=2),
            )
        if self.year is not None and (
            isinstance(self.year, bool) or not isinstance(self.year, int)
            or not 1 <= self.year <= 9999
        ):
            raise ValueError("year deve ser um inteiro válido ou None.")
        if self.age_years is not None and (
            isinstance(self.age_years, bool) or not isinstance(self.age_years, int)
            or self.age_years < 0
        ):
            raise ValueError("age_years deve ser inteiro não negativo ou None.")
        if self.length_of_stay_days is not None and (
            isinstance(self.length_of_stay_days, bool)
            or not isinstance(self.length_of_stay_days, int)
            or self.length_of_stay_days < 0
        ):
            raise ValueError("length_of_stay_days deve ser inteiro não negativo ou None.")
        if self.discharge_month is not None and (
            isinstance(self.discharge_month, bool)
            or not isinstance(self.discharge_month, int)
            or not 1 <= self.discharge_month <= 12
        ):
            raise ValueError("discharge_month deve estar entre 1 e 12 ou ser None.")
        for field in (
            "diagnosis_primary", "external_cause_diagnosis", "sex",
            "residence_commune_name", "residence_region_name", "provider_ownership",
            "health_insurance_code", "health_insurance_name", "origin_country", "ethnicity",
            "age_group", "discharge_condition", "main_surgical_intervention", "main_procedure",
        ):
            value = getattr(self, field)
            if value is not None:
                texto = str(value).strip()
                object.__setattr__(self, field, None if texto in {"", "*"} else texto)

    @property
    def event_unit(self):
        return "egreso_hospitalario"

    @property
    def territory_code_system(self):
        return "DPA-CHL"


class AdaptadorDEISEgresos:
    """Adapta microdados abertos de egresos do DEIS para registros comuns.

    Esquema DEIS 2022 verificado: COMUNA_RESIDENCIA, REGION_RESIDENCIA,
    ANO_EGRESO, GRUPO_EDAD, DIAG1, DIAG2, DIAS_ESTADA e CONDICION_EGRESO,
    entre outros. DIAG2 é causa externa, não segundo diagnóstico. A comuna
    de atendimento não integra esse contrato; portanto, não fabrica Fluxo.
    """
    country_code = "CL"
    source_id = "DEIS-EGRESOS-HOSPITALARIOS"
    event_unit = "egreso_hospitalario"
    code_system = "DPA-CHL"
    source_url = "https://deis.minsal.cl/#datosabiertos"
    download_url_2022 = "https://repositoriodeis.minsal.cl/DatosAbiertos/EGRESOS/EGRESOS_2022.zip"
    sha256_2022 = "3a7f2d211e2985b1ef85a4ca58c7cad0a7dca48098791432872f61e6b794c450"

    def adaptar(self, tabela, *, ano=None):
        if not isinstance(tabela, pd.DataFrame):
            raise TypeError("tabela deve ser um pandas.DataFrame.")
        obrigatoria = {"COMUNA_RESIDENCIA"}
        faltam = obrigatoria - set(tabela.columns)
        if faltam:
            raise ValueError(
                "Base DEIS sem as colunas obrigatórias: " + ", ".join(sorted(faltam))
            )
        coluna_ano = _coluna_ano_deis(tabela.columns)
        if ano is not None and (
            isinstance(ano, bool) or not isinstance(ano, int) or not 1 <= ano <= 9999
        ):
            raise ValueError("ano deve ser um inteiro válido ou None.")

        resultado = []
        indices = {nome: indice for indice, nome in enumerate(tabela.columns)}

        def obter(linha, coluna):
            indice = indices.get(coluna)
            return None if indice is None else linha[indice]

        for posicao, linha in enumerate(tabela.itertuples(index=False, name=None)):
            ano_linha = _inteiro_deis(obter(linha, coluna_ano), coluna_ano, posicao)
            if ano_linha is not None and not 1 <= ano_linha <= 9999:
                raise ValueError(f"{coluna_ano} inválido na posição {posicao}.")
            if ano is not None and ano_linha != ano:
                continue

            comuna = _codigo_deis(
                obter(linha, "COMUNA_RESIDENCIA"), "COMUNA_RESIDENCIA", posicao,
                comprimento=5,
            )
            idade = (
                _inteiro_deis(obter(linha, "EDAD_AÑOS"), "EDAD_AÑOS", posicao)
                if "EDAD_AÑOS" in indices else None
            )
            regiao = (
                _codigo_deis(
                    obter(linha, "REGION_RESIDENCIA"), "REGION_RESIDENCIA", posicao,
                    comprimento=2,
                )
                if "REGION_RESIDENCIA" in indices else None
            )

            resultado.append(EgresoHospitalario(
                country_code="CL",
                residence_commune_id=comuna,
                residence_region_id=regiao,
                year=ano_linha,
                diagnosis_primary=_texto_deis(obter(linha, "DIAG1")),
                external_cause_diagnosis=_texto_deis(obter(linha, "DIAG2")),
                sex=_texto_deis(obter(linha, "SEXO")),
                age_years=idade,
                age_group=_texto_deis(obter(linha, "GRUPO_EDAD")),
                length_of_stay_days=_inteiro_deis(
                    obter(linha, "DIAS_ESTADA"), "DIAS_ESTADA", posicao
                ) if "DIAS_ESTADA" in indices else None,
                discharge_condition=_texto_deis(obter(linha, "CONDICION_EGRESO")),
                main_surgical_intervention=_texto_deis(obter(linha, "GLOSA_INTERV_Q_PPAL")),
                main_procedure=_texto_deis(obter(linha, "GLOSA_PROCED_PPAL")),
                residence_commune_name=_texto_deis(obter(linha, "GLOSA_COMUNA_RESIDENCIA")),
                residence_region_name=_texto_deis(obter(linha, "GLOSA_REGION_RESIDENCIA")),
                provider_ownership=_texto_deis(obter(linha, "PERTENENCIA_ESTABLECIMIENTO_SALUD")),
                health_insurance_code=_texto_deis(obter(linha, "PREVISION")),
                health_insurance_name=_texto_deis(obter(linha, "GLOSA_PREVISION")),
                origin_country=_texto_deis(obter(linha, "GLOSA_PAIS_ORIGEN")),
                ethnicity=_texto_deis(obter(linha, "ETNIA")),
                discharge_month=_mes_deis(obter(linha, "MES_EGRESO"), "MES_EGRESO", posicao),
            ))
        return tuple(resultado)


_COLUNAS_INEC = ("cant_res", "cant_ubi", "anio_egr")


@contextmanager
def _abrir_inec(caminho):
    """Abre o CSV de egresos, solto ou dentro do ZIP publicado pelo INEC."""
    if caminho.suffix.lower() != ".zip":
        with caminho.open("rb") as arquivo:
            yield arquivo
        return
    with zipfile.ZipFile(caminho) as pacote:
        membros = [
            nome for nome in pacote.namelist()
            if re.fullmatch(r"(?i)egresos.*\.csv", nome.rsplit("/", 1)[-1])
        ]
        if len(membros) != 1:
            raise ValueError(
                f"{caminho.name}: esperado um CSV de egresos no ZIP, encontrados {len(membros)}."
            )
        with pacote.open(membros[0]) as arquivo:
            yield arquivo


def _somar_inec(caminho, codificacao, anos, faixas, tamanho_bloco):
    colunas = list(_COLUNAS_INEC) + (["cau_cie10"] if faixas else [])
    with _abrir_inec(caminho) as binario:
        cabecalho = binario.readline().decode(codificacao)
        separador = ";" if cabecalho.count(";") > cabecalho.count(",") else ","
        nomes = [n.strip().strip('"') for n in cabecalho.rstrip("\r\n").split(separador)]
        faltam = [c for c in colunas if c not in nomes]
        if faltam:
            raise ValueError(f"{caminho.name}: faltam as colunas {', '.join(faltam)}.")
        texto = io.TextIOWrapper(binario, encoding=codificacao, newline="")
        partes = []
        for bloco in pd.read_csv(
            texto, sep=separador, header=None, names=nomes, usecols=colunas,
            dtype=str, keep_default_na=False, chunksize=tamanho_bloco,
        ):
            if anos is not None:
                bloco = bloco[bloco.anio_egr.str.strip().isin(anos)]
            if faixas:
                bloco = bloco[selecionar(bloco.cau_cie10, faixas)]
            partes.append(bloco.groupby(list(_COLUNAS_INEC), as_index=False).size())
        texto.detach()
    return partes


def ler_egresos_inec(caminhos, anos=None, faixas=None, tamanho_bloco=200_000):
    """Soma egresos do INEC por cantão de residência, cantão do hospital e ano.

    caminhos: um ou vários arquivos CSV, ou os ZIPs "datos_abiertos" do INEC.
    anos: anos de egresso desejados; None usa todos os que estiverem nos arquivos.
    faixas: saída de `cid.ler_filtro`, aplicada a `cau_cie10`.
    Códigos são mantidos como texto; nenhum registro é descartado por código
    desconhecido (a análise os conta à parte).
    """
    if isinstance(caminhos, (str, Path)):
        caminhos = [caminhos]
    anos = None if anos is None else {str(a) for a in anos}
    partes = []
    for caminho in map(Path, caminhos):
        if not caminho.is_file():
            raise ValueError(f"Arquivo não encontrado: {caminho}")
        try:
            partes += _somar_inec(caminho, "utf-8-sig", anos, faixas, tamanho_bloco)
        except UnicodeDecodeError:
            partes += _somar_inec(caminho, "latin-1", anos, faixas, tamanho_bloco)
    if not partes or not sum(len(p) for p in partes):
        raise ValueError("Nenhum egresso encontrado para os arquivos e filtros informados.")
    soma = pd.concat(partes).groupby(list(_COLUNAS_INEC), as_index=False)["size"].sum()
    return soma.rename(columns={"size": "internacoes"})


class AdaptadorINECEgresos:
    """Converte egresos do INEC (Equador) já somados em fluxos do contrato comum.

    Esquema de 2025 conferido no arquivo e no dicionário oficiais. A unidade é
    egreso hospitalario, não pessoa única.
    """

    country_code = "EC"
    source_id = "INEC-EGRESOS-HOSPITALARIOS"
    event_unit = "egreso_hospitalario"
    code_system = "DPA-ECU"

    def adaptar(self, tabela, *, territorial_version="DPA-2025"):
        faltam = set(_COLUNAS_INEC + ("internacoes",)) - set(tabela.columns)
        if faltam:
            raise ValueError("Tabela INEC sem as colunas: " + ", ".join(sorted(faltam)))
        resultado = []
        linhas = tabela[list(_COLUNAS_INEC) + ["internacoes"]].itertuples(index=False, name=None)
        for posicao, (residencia, atendimento, ano, total) in enumerate(linhas):
            codigos = []
            for coluna, valor in (("cant_res", residencia), ("cant_ubi", atendimento)):
                codigo = str(valor).strip()
                if not re.fullmatch(r"[0-9]{4}", codigo):
                    raise ValueError(
                        f"{coluna} inválido na posição {posicao}: esperado código DPA de 4 dígitos."
                    )
                codigos.append(codigo)
            try:
                numero = None if isinstance(total, bool) else int(total)
            except (TypeError, ValueError, OverflowError):
                numero = None
            if numero is None or numero != total or numero < 0:
                raise ValueError(f"internacoes inválido na posição {posicao}: esperado inteiro >= 0.")
            resultado.append(Fluxo(
                country_code="EC",
                residence_territory_id=codigos[0],
                service_territory_id=codigos[1],
                period=str(ano).strip(),
                event_type="internacao",
                event_unit=self.event_unit,
                count=numero,
                source=self.source_id,
                territorial_version=territorial_version,
            ))
        return tuple(resultado)


_COLUNAS_SAEH = ("anio_base", "entidad", "clues")


@contextmanager
def _abrir_saeh(caminho):
    """Abre o CSV de egresos da Secretaría de Salud, solto ou dentro do ZIP do INSP."""
    if caminho.suffix.lower() != ".zip":
        with caminho.open("rb") as arquivo:
            yield arquivo
        return
    with zipfile.ZipFile(caminho) as pacote:
        membros = [n for n in pacote.namelist() if n.lower().endswith(".csv")]
        if len(membros) != 1:
            raise ValueError(
                f"{caminho.name}: esperado um CSV no ZIP, encontrados {len(membros)}."
            )
        with pacote.open(membros[0]) as arquivo:
            yield arquivo


def _somar_saeh(caminho, codificacao, anos, faixas, tamanho_bloco, progresso):
    colunas = list(_COLUNAS_SAEH) + (["afecprin"] if faixas else [])
    with _abrir_saeh(caminho) as binario:
        cabecalho = binario.readline().decode(codificacao)
        nomes = [n.strip().strip('"').lower() for n in cabecalho.rstrip("\r\n").split(",")]
        faltam = [c for c in colunas if c not in nomes]
        if faltam:
            raise ValueError(f"{caminho.name}: faltam as colunas {', '.join(faltam)}.")
        texto = io.TextIOWrapper(binario, encoding=codificacao, newline="")
        partes, lidas = [], 0
        for bloco in pd.read_csv(
            texto, sep=",", header=None, names=nomes, usecols=colunas,
            dtype=str, keep_default_na=False, chunksize=tamanho_bloco,
        ):
            lidas += len(bloco)
            if progresso:
                progresso(lidas)
            if anos is not None:
                bloco = bloco[bloco.anio_base.str.strip().isin(anos)]
            if faixas:
                bloco = bloco[selecionar(bloco.afecprin, faixas)]
            partes.append(
                bloco.groupby(list(_COLUNAS_SAEH), as_index=False).size()
            )
        texto.detach()
    return partes


def ler_egresos_saeh(caminhos, anos=None, faixas=None, tamanho_bloco=500_000, progresso=None):
    """Agrega egresos SAEH por ano-base, residência habitual e estabelecimento.

    `entidad` é a entidade federativa de residência habitual (não a do hospital);
    `clues` identifica o estabelecimento e é ligada ao estado pelo catálogo
    DGIS; `anio_base` é o ano da base; `afecprin` é a reseleção da afección
    principal em CIE-10. A unidade contada é o egreso hospitalario.
    """
    if isinstance(caminhos, (str, Path)):
        caminhos = [caminhos]
    if isinstance(tamanho_bloco, bool) or not isinstance(tamanho_bloco, int) or tamanho_bloco < 1:
        raise ValueError("tamanho_bloco deve ser um inteiro maior que zero.")
    anos = None if anos is None else {str(a) for a in anos}
    partes = []
    for caminho in map(Path, caminhos):
        if not caminho.is_file():
            raise ValueError(f"Arquivo não encontrado: {caminho}")
        try:
            partes += _somar_saeh(caminho, "utf-8-sig", anos, faixas, tamanho_bloco, progresso)
        except UnicodeDecodeError:
            partes += _somar_saeh(caminho, "latin-1", anos, faixas, tamanho_bloco, progresso)
    if not partes or not sum(len(p) for p in partes):
        raise ValueError("Nenhum egresso encontrado para os arquivos e filtros informados.")
    soma = pd.concat(partes).groupby(list(_COLUNAS_SAEH), as_index=False)["size"].sum()
    return soma.rename(columns={"size": "internacoes"})


def ler_catalogo_clues(caminho):
    """Lê o catálogo CLUES (DGIS): estado de cada estabelecimento e nome dos estados.

    Só entram linhas com chave CLUES de 11 caracteres e estado de 01 a 32. O
    arquivo publicado tem linhas "sin dato" e linhas com colunas deslocadas;
    o estado desses hospitais não é deduzido.
    """
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ValueError(f"Catálogo CLUES não encontrado: {caminho}")
    colunas = ["clues", "clave_entidad", "nombre_entidad"]
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            tabela = pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding=codificacao)
            break
        except UnicodeDecodeError:
            continue
    tabela.columns = tabela.columns.str.strip().str.lower()
    faltam = [c for c in colunas if c not in tabela.columns]
    if faltam:
        raise ValueError(f"{caminho.name}: faltam as colunas {', '.join(faltam)}.")
    tabela = tabela[colunas].apply(lambda s: s.str.strip())
    tabela["clues"] = tabela.clues.str.upper()
    validas = tabela.clues.str.fullmatch(r"[A-Z0-9]{11}") & tabela.clave_entidad.isin(
        [f"{n:02d}" for n in range(1, 33)]
    )
    tabela = tabela[validas]
    tabela = tabela.drop_duplicates(["clues", "clave_entidad"])
    repetidas = tabela.clues[tabela.clues.duplicated()]
    if len(repetidas):
        raise ValueError(
            f"{caminho.name}: {repetidas.nunique()} CLUES aparecem em mais de um estado."
        )
    return tabela.reset_index(drop=True)
