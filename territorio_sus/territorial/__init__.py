"""Contratos e ferramentas de identidade territorial."""

from .correspondencia import (
    CorrespondenciaTerritorial,
    ReferenciaTerritorial,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
    validar_correspondencia,
)

__all__ = [
    "CorrespondenciaTerritorial",
    "ReferenciaTerritorial",
    "TipoRelacaoTerritorial",
    "VinculoTerritorial",
    "validar_correspondencia",
]
