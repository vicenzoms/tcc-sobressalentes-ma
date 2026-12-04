import math, dataclasses
import numpy as np
from simulador import *
import simulador_p1_ref as p1

INF = math.inf


def teste_2_1():
    par = Parametros(N=4, L_rep=2000.0, t_print=12.0, k=0.5, shelf_life=INF, warmup=0.0, T=3000.0)
    pol = Politica(s=1, S=3, s_star=0)
    vidas = {0: [100, INF], 1: [300, INF], 2: [500, INF], 3: [900, 500, INF, INF]}
    tr = []
    r = simular(par, pol, 1, 0, vidas=vidas, trace=tr)
    esperado = [
        (100, "falha", 2, 0, 0, 0, 0, 0), (300, "falha", 1, 2, 0, 0, 0, 0),
        (500, "falha", 0, 2, 0, 0, 0, 1), (512, "impressao", 0, 2, 0, 0, 1, 0),
        (900, "falha", 0, 4, 0, 1, 0, 1), (912, "impressao", 0, 4, 0, 1, 1, 0),
        (1400, "falha", 0, 4, 0, 1, 0, 1), (1412, "impressao", 0, 4, 0, 1, 1, 0),
        (2300, "chegada", 1, 2, 0, 0, 1, 0), (2900, "chegada", 3, 0, 0, 0, 1, 0)]
    print("Teste 2.1 (mesa): t | evento | I O B U P W")
    for l in tr:
        print("  ", l)
    assert tr == esperado, "tabela diferente da esperada"
    tot = (r["n_pedidos"], r["n_tentativas"], r["n_impressas_inst"], r["n_intervencoes"])
    print("Totais (pedidos, tentativas, impressas instaladas, intervencoes) =", tot)
    assert tot == (2, 3, 2, 6)
    print("2.1 OK: tabela e totais reproduzidos")
    return tr, tot


REF = [  # (s_star, s, S, k, custo, horas, tent, frac)
    (None, 0, 7, 0.3, 27655, 2112, 0, 0),
    (-1, 0, 7, 0.3, 29346, 38.4, 3.19, 0.040),
    (0, 0, 7, 0.3, 29467, 0.4, 3.55, 0.041),
    (1, 0, 7, 0.3, 29568, 0.0, 4.01, 0.041),
    (-1, 2, 9, 0.3, 30103, 9.9, 0.82, 0.007),
    (0, 2, 9, 0.3, 30182, 0.1, 1.26, 0.007),
    (0, 0, 7, 0.01, 47542, 103, 36.4, 0.039),
]


def _confere(med, ic, ref, casas):
    """Criterio do pacote: diferenca de ate 2% da referencia ou dentro do IC somado
    (IC da media simulada + meia unidade da ultima casa em que a referencia foi publicada)."""
    folga = ic + 0.5 * 10 ** (-casas)
    return abs(med - ref) <= 0.02 * abs(ref) or abs(med - ref) <= folga


def teste_2_2(n=1000):
    linhas = []
    print("Teste 2.2 (1000 replicas, semente 5): politica | custo | horas | tent/ano | fracao com impressa | veredito")
    ok_all = True
    for (ss, s, S, k, c, h, t_, f) in REF:
        par = dataclasses.replace(Parametros(), k=k)
        r = avaliar(par, Politica(s, S, ss), n, 5)
        cm, ci = media_ic(r["custo_total"]); hm, hi = media_ic(r["horas_paradas_ano"])
        tm, ti = media_ic(r["tentativas_ano"]); fm, fi = media_ic(r["fracao_com_impressa"])
        dc = 100 * (cm - c) / c
        oks = (_confere(cm, ci, c, 0), _confere(hm, hi, h, 1), _confere(tm, ti, t_, 2), _confere(fm, fi, f, 3))
        ok = all(oks)
        ok_all &= ok
        nome = f"({ss}, {s}, {S})" if ss is not None else f"({s}, {S}) sem MA"
        print(f"  {nome}{' k=%g' % k if k != 0.3 else ''} | {cm:,.0f} ± {ci:,.0f} (ref {c:,}, {dc:+.2f}%) | "
              f"{hm:.1f} ± {hi:.1f} (ref {h}) | {tm:.2f} ± {ti:.2f} (ref {t_}) | {fm:.3f} (ref {f}) | "
              f"{'OK' if ok else 'FALHOU ' + str(oks)}")
        linhas.append((nome, k, cm, ci, c, dc, hm, hi, h, tm, ti, t_, fm, f))
    print("Teste 2.2:", "todas as linhas dentro do criterio" if ok_all else "REPROVADO")
    assert ok_all, "teste 2.2: alguma linha fora de 2% e fora do IC somado"
    return linhas, ok_all


def regressao(n=200):
    par2 = Parametros(); par1 = p1.Parametros()
    for (s, S) in [(5, 10), (4, 9), (0, 7)]:
        for rep in range(n):
            a = simular(par2, Politica(s, S, None), 7, rep)
            b = p1.simular(par1, p1.Politica(s, S), 7, rep)
            for k in b:
                assert a[k] == b[k], (s, S, rep, k, a[k], b[k])
    print("Regressao: s* = None identico ao Pacote 1 (3 politicas x %d replicas, todos os indicadores)" % n)


def monotonia(n=300):
    par = Parametros()
    prev_h, prev_t = None, None
    print("Monotonia em s* para (s, S) = (0, 7):")
    for ss in (-1, 0, 1, 2):
        r = avaliar(par, Politica(0, 7, ss), n, 5)
        h, t = r["horas_paradas_ano"].mean(), r["tentativas_ano"].mean()
        print(f"  s*={ss}: horas {h:.2f}, tentativas/ano {t:.2f}")
        if prev_h is not None:
            assert h <= prev_h + 0.5 and t >= prev_t - 0.05
        prev_h, prev_t = h, t
    print("monotonia OK: mais s* nao aumenta horas paradas e aumenta tentativas")


def k_pequeno(n=300):
    r = avaliar(dataclasses.replace(Parametros(), k=0.01), Politica(0, 7, 0), n, 5)
    print(f"k=0,01: tentativas/ano {r['tentativas_ano'].mean():.1f}, horas {r['horas_paradas_ano'].mean():.0f}, custo {r['custo_total'].mean():,.0f}")
    assert r["tentativas_ano"].mean() > 20 and r["horas_paradas_ano"].mean() > 50


if __name__ == "__main__":
    teste_2_1()
    print()
    regressao()
    print()
    teste_2_2()
    print()
    monotonia()
    k_pequeno()
