"""Contratos e ferramentas de identidade territorial."""

from .correspondencia import (
    CorrespondenciaTerritorial,
    ReferenciaTerritorial,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
    validar_correspondencia,
)
from .registro import RegistroCorrespondencias

__all__ = [
    "CorrespondenciaTerritorial",
    "ReferenciaTerritorial",
    "RegistroCorrespondencias",
    "TipoRelacaoTerritorial",
    "VinculoTerritorial",
    "validar_correspondencia",
]
