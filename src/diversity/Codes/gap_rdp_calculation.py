import numpy as np

def compute_gap_rdp(best: float, opt: float):
    """
    GAP = ((Best - Opt) / Best) * 100
    RDP = ((Best - Opt) / Opt) * 100
    Handles division by zero and domains without a known optimum
    (``opt is None``, e.g. ``BaseDomainManager.get_optimum()``'s default) —
    en ese caso ambas métricas quedan en 0.0, ya que no hay óptimo contra
    el cual comparar.
    """
    if opt is None:
        return 0.0, 0.0
    gap = ((best - opt) / best) * 100.0 if best not in (0.0, np.inf, -np.inf) else 0.0
    rdp = ((best - opt) / opt) * 100.0 if opt  not in (0.0, np.inf, -np.inf) else 0.0
    return float(gap), float(rdp)