from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd

class BaseSwingSetup(ABC):
    """Abstract base class for all swing trading setup detectors."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable setup name."""
        pass

    @abstractmethod
    def evaluate(
        self,
        df: pd.DataFrame,
        mtf_context: Optional[Dict[str, Any]] = None,
        fundamental_context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluates the setup conditions on the primary DataFrame (typically 1D or 4H).
        Returns a setup dictionary if triggered, else None.
        """
        pass
