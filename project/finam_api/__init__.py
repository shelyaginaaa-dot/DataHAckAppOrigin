"""
FINAM API Package
Пакет для работы с FINAM TradeAPI
"""

from .auth import FinamAuth
from .token_details import FinamTokenDetails

__version__ = "1.0.0"
__author__ = "Trading Bot"

__all__ = ["FinamAuth", "FinamTokenDetails"]