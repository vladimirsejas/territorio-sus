"""Registro explícito das capacidades efetivamente implementadas no pacote."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Capacidade:
    identificador: str
    pais: str
    operacao: str
    fontes: tuple[str, ...]
    estado: str
    limitacoes: tuple[str, ...]


# Este registro descreve somente operações presentes no código atual.
# Não representa uma promessa de cobertura integral das fontes nacionais.
_CAPACIDADES = (
    Capacidade(
        identificador="fluxos_internacao_sih",
        pais="BR",
        operacao="Análise de fluxos, evasão e invasão por região de saúde",
        fontes=("SIH/SUS", "regionalização de saúde distribuída no pacote"),
        estado="IMPLEMENTED",
        limitacoes=(
            "Conta internações/AIH, não pessoas únicas.",
            "A análise estadual não identifica atendimento realizado em outro estado.",
            "A regionalização distribuída não é temporalizada.",
        ),
    ),
    Capacidade(
        identificador="filtro_cid_sih",
        pais="BR",
        operacao="Filtro de internações pelo diagnóstico principal CID-10",
        fontes=("SIH/SUS",),
        estado="IMPLEMENTED",
        limitacoes=(
            "Utiliza o diagnóstico principal; não inclui diagnósticos secundários.",
        ),
    ),
    Capacidade(
        identificador="resumo_hospitalar",
        pais="BR",
        operacao="Resumo regional de leitos, internações e APAC de oncologia",
        fontes=("CNES/LT", "SIH/RD", "SIA/APAC AQ", "SIA/APAC AR"),
        estado="IMPLEMENTED",
        limitacoes=(
            "Execução por UF; não representa fluxos interestaduais completos.",
            "Leitos cadastrados não comprovam disponibilidade operacional.",
            "APAC representa autorizações mensais, não pacientes únicos.",
            "O código suprime contagens pequenas e omite algumas estatísticas de bases pequenas.",
        ),
    ),
    Capacidade(
        identificador="fluxos_internacao_inec",
        pais="EC",
        operacao="Análise de fluxos, evasão e invasão por província ou cantão",
        fontes=("INEC — Registro Estadístico de Egresos Hospitalarios", "DPA 2025"),
        estado="IMPLEMENTED",
        limitacoes=(
            "Conta egresos, não pessoas únicas.",
            "Esquema conferido no arquivo de 2025; outros anos precisam ter as mesmas colunas.",
            "Os cantões seguem a DPA 2025; a regionalização não é temporalizada.",
        ),
    ),
    Capacidade(
        identificador="fluxos_internacao_saeh",
        pais="MX",
        operacao="Análise de fluxos, evasão e invasão por estado",
        fontes=("SAEH Secretaría de Salud (compilação do INSP)", "Catálogo CLUES (DGIS)"),
        estado="IMPLEMENTED",
        limitacoes=(
            "Só hospitais da Secretaría de Salud; IMSS, ISSSTE e rede privada ficam de fora.",
            "Conta egressos, não pessoas únicas.",
            "Nível estadual; município ainda não é oferecido.",
            "O usuário informa o arquivo do catálogo CLUES; o pacote não o redistribui.",
        ),
    ),
    Capacidade(
        identificador="egresos_hospitalares_deis",
        pais="CL",
        operacao="Adaptação de egresos hospitalarios por comuna de residência",
        fontes=("DEIS/MINSAL — Datos Abiertos",),
        estado="IMPLEMENTED",
        limitacoes=(
            "A base pública documentada identifica a comuna de residência, não a comuna de atendimento; não produz fluxo origem-destino.",
            "A unidade é egreso hospitalario, não AIH nem pessoa única.",
            "O esquema público de 2022 foi conferido contra o ZIP e seu dicionário oficiais; outras versões anuais exigem inspeção própria.",
            "O marcador '*' não é convertido em código territorial ou ano inventado; valores tipados indisponíveis permanecem None.",
        ),
    ),
)


def listar_capacidades(pais=None):
    """Retorna capacidades implementadas, opcionalmente filtradas por país."""
    if pais is None:
        return _CAPACIDADES
    codigo = str(pais).strip().upper()
    if len(codigo) != 2 or not codigo.isalpha():
        raise ValueError("Informe o país com um código de duas letras, por exemplo BR.")
    return tuple(item for item in _CAPACIDADES if item.pais == codigo)


def formatar_capacidades(pais=None):
    """Formata o registro para leitura no terminal."""
    capacidades = listar_capacidades(pais)
    if not capacidades:
        return "Nenhuma capacidade implementada registrada para esse país."

    linhas = []
    for item in capacidades:
        linhas.append(f"[{item.estado}] {item.identificador} ({item.pais})")
        linhas.append(f"  Operação: {item.operacao}")
        linhas.append(f"  Fontes: {', '.join(item.fontes)}")
        for limitacao in item.limitacoes:
            linhas.append(f"  Limitação: {limitacao}")
    return "\n".join(linhas)
