import math, dataclasses, sys
import numpy as np
from simulador import *
from analitico import analitico_sS

SEM = 7


def teste_1_1(n=300):
    par = Parametros(T=51 * HORAS_ANO)
    taxa = par.N / par.mttf_orig
    linhas, ok_all = [], True
    for (s, S) in [(5, 10), (6, 12), (4, 9)]:
        r = avaliar(par, Politica(s, S), n, SEM)
        f = analitico_sS(s, S, taxa, par.L_rep)
        ei, hi = media_ic(r["estoque_medio"])
        pe, hp = media_ic(r["pedidos_ano"])
        eb, hb = media_ic(r["B_medio"])
        ok = abs(f["I_medio"] - ei) <= hi and abs(f["pedidos_ano"] - pe) <= hp and abs(f["B_medio"] - eb) <= hb
        ok_all &= ok
        linhas.append((s, S, f["I_medio"], ei, hi, f["pedidos_ano"], pe, hp, f["B_medio"], eb, hb,
                       abs(f["I_medio"] - ei) <= hi, abs(f["pedidos_ano"] - pe) <= hp,
                       abs(f["B_medio"] - eb) <= hb))
    print("Teste 1.1 (T=51 anos, 300 replicas, semente 7)")
    print("(s,S) | E[I] formula | E[I] sim | Ped/ano formula | Ped/ano sim | E[B] formula | E[B] sim | dentro do IC (I,ped,B)")
    for l in linhas:
        print(f"({l[0]},{l[1]}) | {l[2]:.3f} | {l[3]:.3f} ± {l[4]:.3f} | {l[5]:.3f} | {l[6]:.3f} ± {l[7]:.3f} | "
              f"{l[8]:.4f} | {l[9]:.4f} ± {l[10]:.4f} | {l[11]},{l[12]},{l[13]}")
    return linhas, ok_all


def teste_1_2():
    par = Parametros()
    pol = Politica(5, 10)
    a, b = simular(par, pol, SEM, 3), simular(par, pol, SEM, 3)
    assert a == b, "reprodutibilidade"
    print("1.2a reprodutibilidade: OK")
    # 1.2b: asserts internos (I,O,B>=0; B<=N; B>0 => I=0) rodam em cada evento de simular()
    for rep in range(20):
        simular(par, pol, SEM, rep)
    print("1.2b invariantes (assert apos cada evento, 20 replicas): OK")
    r = avaliar(par, pol, 100, SEM)
    cc, fa = r["custo_compra"].mean(), r["falhas_ano"].mean()
    razao = cc / (par.c_orig * fa)
    print(f"1.2c custo_compra / (c_orig*falhas_ano) = {razao:.4f}")
    assert abs(razao - 1) < 0.05
    r = simular(dataclasses.replace(par, mttf_orig=1e9), pol, SEM, 0)
    assert r["pedidos_ano"] == 0 and r["disponibilidade"] == 1.0, r
    print("1.2d mttf=1e9: sem pedidos e disponibilidade 1: OK")


def teste_weibull(beta=2.0, n=100):
    """Taxa de longo prazo de renovacao depende so da media: falhas/ano ~ N*8760/MTTF."""
    par = dataclasses.replace(Parametros(), beta=beta, T=51 * HORAS_ANO,
                              warmup=3 * Parametros().mttf_orig + HORAS_ANO)
    r = avaliar(par, Politica(5, 10), n, SEM)
    f, h = media_ic(r["falhas_ano"])
    esp = par.N * HORAS_ANO / par.mttf_orig
    print(f"Teste Weibull beta={beta}: falhas/ano = {f:.3f} ± {h:.3f}; esperado N*8760/MTTF = {esp:.3f}")
    # disponibilidade ~1 => maquinas quase sempre rodando; tolera desvio pequeno por paradas
    assert abs(f - esp) < 0.02 * esp
    return f, h, esp


if __name__ == "__main__":
    teste_weibull()
    teste_1_1()
    teste_1_2()
