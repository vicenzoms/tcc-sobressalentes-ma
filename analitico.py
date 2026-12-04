"""Formulas exatas da politica (s, S), demanda Poisson, lead time fixo, falta acumulada."""
import math
import numpy as np


def analitico_sS(s, S, taxa, L):
    lam = taxa * L
    kmax = int(S + 10 * math.sqrt(lam) + 50)
    p = np.empty(kmax + 1)
    p[0] = math.exp(-lam)
    for j in range(1, kmax + 1):
        p[j] = p[j - 1] * lam / j
    d = np.arange(kmax + 1)
    EI = sum(np.sum(np.maximum(y - d, 0) * p) for y in range(s + 1, S + 1)) / (S - s)
    EB = sum(np.sum(np.maximum(d - y, 0) * p) for y in range(s + 1, S + 1)) / (S - s)
    return {"I_medio": EI, "B_medio": EB, "pedidos_ano": taxa * 8760 / (S - s)}
