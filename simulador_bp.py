"""Variante do Pacote 3 (extensao E6): vida Weibull so para a impressa (beta_p). Impressora que falha (quebras, falta de insumo) e reprovacao de impressoes."""
from dataclasses import dataclass
from collections import deque
import heapq, math
import numpy as np

HORAS_ANO = 8760.0
FALHA, CHEGADA, IMPRESSAO, VALIDADE = 0, 1, 2, 3
ORIG, IMPR, PARADA = 0, 1, 2
NOMES = {FALHA: "falha", CHEGADA: "chegada", IMPRESSAO: "impressao", VALIDADE: "validade"}


class Impressora:
    """Calendario de paradas no tempo de calendario: operando ~ Exp(mtbf), parada ~ Exp(mttr).
    Gerado sob demanda com o proprio gerador, sem depender da politica.
    Se a impressora para no meio de um trabalho, ele e retomado de onde parou."""

    def __init__(self, rng, mtbf, mttr):
        self.rng, self.mtbf, self.mttr = rng, mtbf, mttr
        self.perfeita = math.isinf(mtbf) or mttr <= 0
        self.paradas = []          # (inicio, fim)
        self.t_gerado = 0.0
        self.ptr = 0               # primeira parada que ainda importa

    def _gerar_ate(self, t):
        while self.t_gerado <= t:
            ini = self.t_gerado + self.rng.exponential(self.mtbf)
            fim = ini + self.rng.exponential(self.mttr)
            self.paradas.append((ini, fim))
            self.t_gerado = fim

    def conclusao(self, t, trabalho):
        """Instante em que termina um trabalho de 'trabalho' horas iniciado em t.
        Chamar sempre com tempos crescentes."""
        if self.perfeita:
            return t + trabalho
        w = trabalho
        while True:
            self._gerar_ate(t + w)
            while self.paradas[self.ptr][1] <= t:
                self.ptr += 1
            ini, fim = self.paradas[self.ptr]
            if t < ini:
                if t + w <= ini:
                    return t + w
                w -= ini - t
                t = fim
            else:
                t = fim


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
    # Pacote 2
    k: float = 0.3                       # vida da impressa = k x vida da original
    t_print: float = 12.0                # h por impressao
    c_print: float = 150.0               # R$ por tentativa
    h_print: float = 37.5 / HORAS_ANO    # R$/unid/h na prateleira
    shelf_life: float = HORAS_ANO        # h de validade na prateleira
    beta_p: float = 1.0                  # forma Weibull da vida da impressa (1 = exponencial, como em simulador.py)
    p_ok: float = 1.0                    # prob. de uma tentativa ser aprovada
    mtbf_imp: float = math.inf           # h em operacao entre paradas (inf = perfeita)
    mttr_imp: float = 0.0                # h parada (conserto + espera por insumo)


@dataclass(frozen=True)
class Politica:
    s: int
    S: int
    s_star: int | None = None


def simular(par: Parametros, pol: Politica, semente: int, rep: int,
            vidas: dict | None = None, trace: list | None = None) -> dict:
    """vidas: modo roteiro (vidas fixas por maquina, na ordem das instalacoes).
    trace: se for uma lista, recebe o estado depois de cada evento tratado."""
    filhos = np.random.SeedSequence([semente, rep]).spawn(par.N + 2)
    rng_maq = [np.random.default_rng(c) for c in filhos[:par.N]]
    eta_o = par.mttf_orig / math.gamma(1 + 1 / par.beta)
    s_star = pol.s_star
    impressora = Impressora(np.random.default_rng(filhos[par.N]), par.mtbf_imp, par.mttr_imp)
    rng_q = np.random.default_rng(filhos[par.N + 1])

    eventos, seq = [], 0
    I, O, B = pol.S, 0, 0
    U = P = 0
    tipo = [ORIG] * par.N
    iid = [0] * par.N
    fila_paradas = deque()
    impressas_em_uso = {}              # m -> instante da instalacao
    prateleira = deque()               # (instante, id)
    na_prateleira = set()
    fila_impr = deque()
    atual = None
    prox_id = 0
    t_ant = 0.0
    acc_I = acc_B = acc_P = acc_U = 0.0
    orig_inst = impr_inst = intervencoes = pedidos = falhas = tentativas = vencidas = quebras_impr = 0

    def agendar(t, tp, dado):
        nonlocal seq
        heapq.heappush(eventos, (t, seq, tp, dado))
        seq += 1

    def sortear_vida(m, eta, beta):
        if vidas is not None:
            return vidas[m][iid[m] - 1]      # iid ja foi incrementado
        u = rng_maq[m].random()
        return eta * (-math.log1p(-u)) ** (1 / beta)

    def instalar(m, tp, t, inicial=False):
        nonlocal U, orig_inst, impr_inst, intervencoes
        iid[m] += 1
        tipo[m] = tp
        eta = eta_o if tp == ORIG else par.k * par.mttf_orig / math.gamma(1 + 1 / par.beta_p)
        agendar(t + sortear_vida(m, eta, par.beta if tp == ORIG else par.beta_p), FALHA, (m, iid[m]))
        if tp == IMPR:
            U += 1
            impressas_em_uso[m] = t
        if not inicial and t >= par.warmup:
            intervencoes += 1
            if tp == ORIG:
                orig_inst += 1
            else:
                impr_inst += 1

    def iniciar_tentativa(t):
        nonlocal tentativas
        if t >= par.warmup:
            tentativas += 1
        agendar(impressora.conclusao(t, par.t_print), IMPRESSAO, atual)

    def gatilhos(t):
        nonlocal O, pedidos, atual, prox_id
        # 1) fornecedor (primeiro: pode criar o pedido que habilita a impressao)
        IP = I + O - B - U
        if IP <= pol.s:
            Q = pol.S - IP
            O += Q
            agendar(t + par.L_rep, CHEGADA, Q)
            if t >= par.warmup:
                pedidos += 1
        if s_star is None:
            return
        # 2) impressao, pela posicao proxima NP = I + P + W - B
        W = len(fila_impr) + (1 if atual is not None else 0)
        NP = I + P + W - B
        if O > 0:
            while NP <= s_star:
                fila_impr.append(prox_id); prox_id += 1; NP += 1
            while fila_impr and NP - 1 > s_star:
                fila_impr.pop(); NP -= 1
        else:
            fila_impr.clear()
        if atual is None and fila_impr:
            atual = fila_impr.popleft()
            iniciar_tentativa(t)

    def guardar(t):
        nonlocal P, prox_id
        pid = prox_id; prox_id += 1
        P += 1
        prateleira.append((t, pid))
        na_prateleira.add(pid)
        agendar(t + par.shelf_life, VALIDADE, pid)

    def retirar_da_prateleira():
        nonlocal P
        while prateleira:
            _, pid = prateleira.popleft()
            if pid in na_prateleira:
                na_prateleira.discard(pid)
                P -= 1
                return True
        return False

    def avancar(t_novo):
        nonlocal t_ant, acc_I, acc_B, acc_P, acc_U
        a = max(t_ant, par.warmup)
        if t_novo > a:
            dt = t_novo - a
            acc_I += I * dt; acc_B += B * dt; acc_P += P * dt; acc_U += U * dt
        t_ant = t_novo

    def checar():
        assert I >= 0 and O >= 0 and B >= 0 and U >= 0 and P >= 0, (I, O, B, U, P)
        assert not (B > 0 and (I > 0 or P > 0)), (I, B, P)
        assert B + U <= par.N, (B, U)
        assert len(impressas_em_uso) == U, (len(impressas_em_uso), U)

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
            if tipo[m] == IMPR:
                U -= 1
                del impressas_em_uso[m]
                if t >= par.warmup:
                    quebras_impr += 1
            tipo[m] = PARADA
            if I > 0:
                I -= 1
                instalar(m, ORIG, t)
            elif P > 0:
                retirar_da_prateleira()
                instalar(m, IMPR, t)
            else:
                B += 1
                fila_paradas.append(m)
            gatilhos(t)
        elif tp == CHEGADA:
            q = dado
            O -= q
            while q > 0 and B > 0:
                m = fila_paradas.popleft(); B -= 1
                instalar(m, ORIG, t); q -= 1
            while q > 0 and impressas_em_uso:
                m = min(impressas_em_uso, key=impressas_em_uso.get)   # a mais antiga
                del impressas_em_uso[m]; U -= 1
                instalar(m, ORIG, t); q -= 1                           # a impressa e descartada
            I += q
            gatilhos(t)
        elif tp == IMPRESSAO:
            if dado != atual:
                continue
            if rng_q.random() > par.p_ok:      # reprovada: imprime de novo e paga de novo
                iniciar_tentativa(t)
                continue
            atual = None
            if B > 0:
                m = fila_paradas.popleft(); B -= 1
                instalar(m, IMPR, t)
            else:
                guardar(t)
            gatilhos(t)
        elif tp == VALIDADE:
            if dado in na_prateleira:
                na_prateleira.discard(dado)
                P -= 1
                if t >= par.warmup:
                    vencidas += 1
                gatilhos(t)
            else:
                continue
        checar()
        if trace is not None:
            W = len(fila_impr) + (1 if atual is not None else 0)
            trace.append((t, NOMES[tp], I, O, B, U, P, W))
    avancar(par.T)

    Tm = par.T - par.warmup
    anos = Tm / HORAS_ANO
    c_compra = par.c_orig * orig_inst / anos
    c_ped = par.K * pedidos / anos
    c_posse = par.h_orig * acc_I / anos
    c_posse_p = par.h_print * acc_P / anos
    c_impr = par.c_print * tentativas / anos
    c_int = par.c_int * intervencoes / anos
    total = c_compra + c_ped + c_posse + c_posse_p + c_impr + c_int
    return {
        "custo_compra": c_compra, "custo_pedidos": c_ped, "custo_posse": c_posse,
        "custo_posse_impressas": c_posse_p, "custo_impressao": c_impr,
        "custo_intervencao": c_int, "custo_total": total,
        "disponibilidade": 1 - acc_B / (par.N * Tm),
        "horas_paradas_ano": acc_B / anos,
        "estoque_medio": acc_I / Tm, "B_medio": acc_B / Tm,
        "pedidos_ano": pedidos / anos, "falhas_ano": falhas / anos,
        "tentativas_ano": tentativas / anos, "impressas_inst_ano": impr_inst / anos,
        "vencidas_ano": vencidas / anos, "impressas_quebram_ano": quebras_impr / anos, "P_medio": acc_P / Tm,
        "fracao_com_impressa": acc_U / (par.N * Tm),
        # contagens brutas (uteis no teste de mesa)
        "n_pedidos": pedidos, "n_tentativas": tentativas,
        "n_impressas_inst": impr_inst, "n_intervencoes": intervencoes,
    }


def avaliar(par, pol, n, semente):
    res = [simular(par, pol, semente, rep) for rep in range(n)]
    return {k: np.array([r[k] for r in res]) for k in res[0]}


def media_ic(x):
    return x.mean(), 1.96 * x.std(ddof=1) / math.sqrt(len(x))
