"""territorio-sus: análise territorial de serviços e fluxos de saúde."""

from .capacidades import Capacidade, listar_capacidades
from .contratos import AvaliacaoComparabilidade, Fluxo, Indicador, Territorio, validar_hierarquia
from .adaptadores import (
    AdaptadorNacional, AdaptadorSIH, AdaptadorDEISEgresos,
    EgresoHospitalario, adaptar_fluxos_sih,
    AdaptadorINECEgresos, ler_egresos_inec,
)
from .regioes import Resultado, avaliar_regioes, mapa_do_brasil, mapa_do_equador
from .proveniencia import (FonteDados, Transformacao, ProvenienciaCorrespondencia, validar_proveniencia_correspondencia, para_dict, para_json)
from .metadados import MetadadosIndicador
from .comparabilidade import (Avaliacao, ComparacaoBloqueada, StatusComparabilidade, avaliar_comparabilidade, exigir_comparabilidade)
from .resultados import ResultadoComparacao, criar_resultado_comparacao
from .territorial import (
    CorrespondenciaTerritorial, ReferenciaTerritorial, RegistroCorrespondencias,
    TipoRelacaoTerritorial, VinculoTerritorial, agregar_valores,
    aplicar_correspondencia, redistribuir_valores, validar_correspondencia,
)

__all__ = [
    "AvaliacaoComparabilidade",
    "CorrespondenciaTerritorial",
    "ReferenciaTerritorial",
    "RegistroCorrespondencias",
    "TipoRelacaoTerritorial",
    "VinculoTerritorial",
    "agregar_valores",
    "aplicar_correspondencia",
    "redistribuir_valores",
    "validar_correspondencia",
    "AdaptadorNacional",
    "AdaptadorSIH",
    "AdaptadorDEISEgresos",
    "EgresoHospitalario",
    "Avaliacao",
    "ComparacaoBloqueada",
    "FonteDados",
    "ProvenienciaCorrespondencia",
    "validar_proveniencia_correspondencia",
    "MetadadosIndicador",
    "ResultadoComparacao",
    "criar_resultado_comparacao",
    "StatusComparabilidade",
    "Transformacao",
    "avaliar_comparabilidade",
    "exigir_comparabilidade",
    "validar_hierarquia",
    "para_dict",
    "para_json",
    "Capacidade",
    "Fluxo",
    "Indicador",
    "Resultado",
    "Territorio",
    "adaptar_fluxos_sih",
    "avaliar_regioes",
    "listar_capacidades",
    "mapa_do_brasil",
    "mapa_do_equador",
    "AdaptadorINECEgresos",
    "ler_egresos_inec",
]
