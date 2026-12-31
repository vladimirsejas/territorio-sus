"""Adaptadores mínimos entre resultados nacionais e contratos comuns."""

from typing import Protocol, runtime_checkable

import pandas as pd

from dataclasses import dataclass
import math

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
