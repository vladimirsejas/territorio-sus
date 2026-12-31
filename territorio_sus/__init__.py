"""territorio-sus: análise territorial de serviços e fluxos de saúde."""

from .capacidades import Capacidade, listar_capacidades
from .contratos import AvaliacaoComparabilidade, Fluxo, Indicador, Territorio, validar_hierarquia
from .adaptadores import (\n    AdaptadorNacional, AdaptadorSIH, AdaptadorDEISEgresos,\n    EgresoHospitalario, adaptar_fluxos_sih,\n)
from .regioes import Resultado, avaliar_regioes, mapa_do_brasil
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
    "AdaptadorSIH",\n    "AdaptadorDEISEgresos",\n    "EgresoHospitalario",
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
]
