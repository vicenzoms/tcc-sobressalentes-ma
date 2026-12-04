import math, dataclasses
import numpy as np
from simulador import *
import simulador_p2_ref as p2

INF = math.inf


def tempo_ate_aprovada(mtbf, mttr, p_ok, r, t_print=12.0, t0=2000.0):
    imp = Impressora(np.random.default_rng([11, r]), mtbf, mttr)
    rq = np.random.default_rng([12, r])
    t = t0
    while True:
        t = imp.conclusao(t, t_print)
        if rq.random() <= p_ok:
            return t - t0


def teste_3_1(n=4000, t_print=12.0):
    linhas, ok_all = [], True
    print("Teste 3.1 (4.000 repeticoes por linha): MTBF | MTTR | p_ok | formula | simulacao ± IC | dentro?")
    for (mtbf, mttr, p) in [(INF, 0, 1.0), (500, 72, 0.85), (500, 336, 0.85), (200, 100, 0.70)]:
        x = np.array([tempo_ate_aprovada(mtbf, mttr, p, r, t_print) for r in range(n)])
        if math.isinf(mtbf):
            f = t_print
        else:
            A = mtbf / (mtbf + mttr)
            f = (1 - A) * mttr + t_print / (p * A)
        m = x.mean(); h = 1.96 * x.std(ddof=1) / math.sqrt(n)
        ok = abs(f - m) <= h + 1e-9
        ok_all &= ok
        print(f"  {mtbf} | {mttr} | {p} | {f:.2f} | {m:.2f} ± {h:.2f} | {ok}")
        linhas.append((mtbf, mttr, p, f, m, h, ok))
    assert ok_all
    return linhas


def regressao(n=200):
    par3 = Parametros(); par2 = p2.Parametros()
    for (ss, s, S) in [(None, 5, 10), (0, 0, 7), (-1, 0, 7), (1, 2, 9)]:
        for rep in range(n):
            a = simular(par3, Politica(s, S, ss), 5, rep)
            b = p2.simular(par2, p2.Politica(s, S, ss), 5, rep)
            for k in b:
                assert a[k] == b[k], (ss, s, S, rep, k, a[k], b[k])
    print("Regressao: mtbf = inf e p_ok = 1 identico ao Pacote 2 (4 politicas x %d replicas, todos os indicadores)" % n)


def teste_3_2(n=1000):
    prov = dataclasses.replace(Parametros(), mtbf_imp=500.0, mttr_imp=72.0, p_ok=0.85)
    perf = Parametros()
    print("Teste 3.2 (1000 replicas, semente 5): politica | impressora | horas paradas/ano")
    out = {}
    for (ss, ref_real, ref_perf) in [(-1, 77, 38), (0, 5.1, 0.4)]:
        rr = avaliar(prov, Politica(0, 7, ss), n, 5)
        rp = avaliar(perf, Politica(0, 7, ss), n, 5)
        hr, ir = media_ic(rr["horas_paradas_ano"]); hp, ip = media_ic(rp["horas_paradas_ano"])
        tr, tir = media_ic(rr["tentativas_ano"])
        print(f"  ({ss}, 0, 7) | real: {hr:.1f} ± {ir:.1f} (ref {ref_real}) | perfeita: {hp:.1f} ± {ip:.1f} (ref {ref_perf}) | tentativas/ano real {tr:.2f} ± {tir:.2f}")
        out[ss] = (hr, ir, hp, ip, tr, tir)
    # criterio: diferenca dentro do IC somado (IC simulado + IC da referencia: 77 +- 2 e 5,1 +- 0,6)
    hr, ir = out[-1][:2]; h0, i0 = out[0][:2]
    v1 = abs(hr - 77) <= ir + 2
    v2 = abs(h0 - 5.1) <= i0 + 0.6
    print(f"  veredito (-1, 0, 7): |{hr:.1f} - 77| = {abs(hr - 77):.1f} <= {ir + 2:.1f}? {'OK' if v1 else 'FALHOU'}")
    print(f"  veredito (0, 0, 7): |{h0:.1f} - 5.1| = {abs(h0 - 5.1):.1f} <= {i0 + 0.6:.1f}? {'OK' if v2 else 'FALHOU'}")
    assert v1 and v2, "teste 3.2: fora do IC somado"
    assert hr > 1.8 * out[-1][2]
    return out


if __name__ == "__main__":
    teste_3_1()
    print()
    regressao()
    print()
    teste_3_2()
