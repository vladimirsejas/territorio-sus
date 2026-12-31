"""Contratos e ferramentas de identidade territorial."""

from .correspondencia import (
    CorrespondenciaTerritorial,
    ReferenciaTerritorial,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
    agregar_valores,
    aplicar_correspondencia,
    redistribuir_valores,
    validar_correspondencia,
)
from .registro import RegistroCorrespondencias

__all__ = [
    "CorrespondenciaTerritorial",
    "ReferenciaTerritorial",
    "RegistroCorrespondencias",
    "TipoRelacaoTerritorial",
    "VinculoTerritorial",
    "agregar_valores",
    "aplicar_correspondencia",
    "redistribuir_valores",
    "validar_correspondencia",
]
