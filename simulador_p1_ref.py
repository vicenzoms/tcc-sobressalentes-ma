"""Pacote 1: nucleo do simulador por eventos, politica (s, S), sem MA."""
from dataclasses import dataclass
from collections import deque
import heapq, math
import numpy as np

HORAS_ANO = 8760.0
FALHA, CHEGADA, IMPRESSAO, VALIDADE = 0, 1, 2, 3   # os dois ultimos entram no Pacote 2
ORIG, IMPR, PARADA = 0, 1, 2


@dataclass
class Parametros:
    N: int = 6
    mttf_orig: float = 6000.0
    beta: float = 1.0
    L_rep: float = 2000.0
    c_orig: float = 2500.0
    c_int: float = 400.0
    K: float = 1500.0
    h_orig: float = 625.0 / HORAS_ANO
    T: float = 11 * HORAS_ANO
    warmup: float = HORAS_ANO


@dataclass(frozen=True)
class Politica:
    s: int
    S: int
    s_star: int | None = None   # entra no Pacote 2


def simular(par: Parametros, pol: Politica, semente: int, rep: int) -> dict:
    # SeedSequence novo a cada chamada (fluxos reprodutiveis e comuns entre politicas)
    filhos = np.random.SeedSequence([semente, rep]).spawn(par.N + 2)
    rng_maq = [np.random.default_rng(c) for c in filhos[:par.N]]
    # filhos[N] e filhos[N+1] reservados para a impressora (Pacote 3)
    eta_o = par.mttf_orig / math.gamma(1 + 1 / par.beta)

    def sortear_vida(m):
        u = rng_maq[m].random()
        return eta_o * (-math.log1p(-u)) ** (1 / par.beta)

    eventos, seq = [], 0
    I, O, B, U = pol.S, 0, 0, 0
    tipo = [ORIG] * par.N
    iid = [0] * par.N
    fila = deque()
    t_ant = 0.0
    acc_I = acc_B = 0.0
    orig_inst = intervencoes = pedidos = falhas = 0

    def agendar(t, tp, dado):
        nonlocal seq
        heapq.heappush(eventos, (t, seq, tp, dado))
        seq += 1

    def instalar(m, tp, t, inicial=False):
        nonlocal orig_inst, intervencoes
        iid[m] += 1
        tipo[m] = tp
        agendar(t + sortear_vida(m), FALHA, (m, iid[m]))
        if not inicial and t >= par.warmup:
            intervencoes += 1
            if tp == ORIG:
                orig_inst += 1

    def gatilhos(t):
        nonlocal O, pedidos
        IP = I + O - B - U
        if IP <= pol.s:
            Q = pol.S - IP
            O += Q
            agendar(t + par.L_rep, CHEGADA, Q)
            if t >= par.warmup:
                pedidos += 1

    def avancar(t_novo):
        nonlocal t_ant, acc_I, acc_B
        a = max(t_ant, par.warmup)
        if t_novo > a:
            dt = t_novo - a
            acc_I += I * dt
            acc_B += B * dt
        t_ant = t_novo

    def checar():
        assert I >= 0 and O >= 0 and B >= 0, (I, O, B)
        assert B <= par.N
        assert not (B > 0 and I > 0), (I, B)

    for m in range(par.N):
        instalar(m, ORIG, 0.0, inicial=True)

    while eventos:
        t, _, tp, dado = heapq.heappop(eventos)
        if t > par.T:
            break
        avancar(t)
        if tp == FALHA:
            m, i = dado
            if i != iid[m]:
                continue
            if t >= par.warmup:
                falhas += 1
            tipo[m] = PARADA
            if I > 0:
                I -= 1
                instalar(m, ORIG, t)
            else:
                B += 1
                fila.append(m)
            gatilhos(t)
        elif tp == CHEGADA:
            q = dado
            O -= q
            while q > 0 and B > 0:
                m = fila.popleft()
                B -= 1
                instalar(m, ORIG, t)
                q -= 1
            I += q
            gatilhos(t)
        checar()
    avancar(par.T)

    Tm = par.T - par.warmup
    anos = Tm / HORAS_ANO
    c_compra = par.c_orig * orig_inst / anos
    c_ped = par.K * pedidos / anos
    c_posse = par.h_orig * acc_I / anos
    c_int = par.c_int * intervencoes / anos
    return {
        "custo_compra": c_compra, "custo_pedidos": c_ped,
        "custo_posse": c_posse, "custo_intervencao": c_int,
        "custo_total": c_compra + c_ped + c_posse + c_int,
        "disponibilidade": 1 - acc_B / (par.N * Tm),
        "horas_paradas_ano": acc_B / anos,
        "estoque_medio": acc_I / Tm,
        "B_medio": acc_B / Tm,
        "pedidos_ano": pedidos / anos,
        "falhas_ano": falhas / anos,
    }


def avaliar(par, pol, n, semente):
    res = [simular(par, pol, semente, rep) for rep in range(n)]
    return {k: np.array([r[k] for r in res]) for k in res[0]}


def media_ic(x):
    return x.mean(), 1.96 * x.std(ddof=1) / math.sqrt(len(x))
