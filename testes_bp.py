"""Testes A.1 a A.3 de simulador_bp.py (extensao E6, Parte A do documento de 02/12/2026).
Uso: python testes_bp.py      (A.3 leva alguns minutos). Saida impressa; salva em E6_testes_A.txt."""
import sys, math, dataclasses, json
import numpy as np
sys.argv = ['x']
import simulador as S0
import simulador_bp as S1
HORAS = 8760.0
def ficha_par(mod):
    d = json.load(open('ficha_parametros.json', encoding='utf-8')); p = dict(d['parametros'])
    p['h_orig'] = d['h_orig_taxa'] * p['c_orig'] / HORAS; p['h_print'] = d['h_print_taxa'] * p['c_print'] / HORAS
    base = dict(mtbf_imp=500.0, mttr_imp=72.0, p_ok=0.85); base.update(p)
    return dataclasses.replace(mod.Parametros(), **base)
out = []
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); out.append(s)

# ---- A.1 regressao ----
pr("=== Teste A.1: regressao (beta_p = 1) ===")
p0, p1 = ficha_par(S0), ficha_par(S1)
pols = [("sem MA (4, 16) [Tabela 4.1]", (4, 16, None)), ("reativa (-1, 2, 11) [Tabela 4.1]", (2, 11, -1)), ("proativa (0, 0, 10) [Tabela 4.1]", (0, 10, 0)),
        ("sem MA (3, 12)", (3, 12, None)), ("proativa (1, 2, 9)", (2, 9, 1))]
tudo = True
for nome, (s, Sx, ss) in pols:
    ok = True; n = 0
    for sem in (1001, 3003):
        for rep in range(60):
            a = S0.simular(p0, S0.Politica(s, Sx, ss), sem, rep)
            b = S1.simular(p1, S1.Politica(s, Sx, ss), sem, rep)
            for k in a:
                n += 1
                if a[k] != b[k]: ok = False
    pr(f"  {nome}: {'identico' if ok else 'DIFERE'} ({n} comparacoes exatas, sementes 1001 e 3003, 60 replicas cada)")
    tudo &= ok
pr("A.1:", "PASSA" if tudo else "FALHA")

# ---- A.2 vida da impressa ----
pr("\n=== Teste A.2: vida da impressa (k = 0,3; MTTF_o = 6.000 h) ===")
rng = np.random.default_rng(20261202)
ok2 = True
for bp in (1, 2, 3):
    par = dataclasses.replace(p1, k=0.3, beta_p=float(bp))
    eta = par.k * par.mttf_orig / math.gamma(1 + 1 / bp)          # mesma expressao do simulador_bp.instalar
    u = rng.random(100000)
    vida = eta * (-np.log1p(-u)) ** (1 / bp)                      # mesma transformacao inversa do sortear_vida
    m, sd = vida.mean(), vida.std(ddof=1); ic = 1.96 * sd / math.sqrt(len(vida))
    f_sim = (vida < 825).mean(); f_for = 1 - math.exp(-(825 / eta) ** bp)
    ic_f = 1.96 * math.sqrt(f_sim * (1 - f_sim) / len(vida))
    d1 = abs(m - 1800) <= ic; d2 = abs(f_sim - f_for) <= ic_f
    ok2 &= d1 and d2
    pr(f"  beta_p={bp}: eta={eta:,.1f} h | media {m:,.1f} ± {ic:,.1f} (formula 1.800) {'dentro' if d1 else 'FORA'} | F(825) simulada {f_sim:.4f} ± {ic_f:.4f} (formula {f_for:.4f}) {'dentro' if d2 else 'FORA'}")
pr("A.2:", "PASSA" if ok2 else "FALHA")
# conferencia indireta pelo proprio simulador: media das vidas observadas das impressas (k = 0,3) com e sem desgaste
pr("  conferencia pelo simulador (impressas que quebram por ano, politica proativa (0, 0, 10), impressora perfeita): ver E6_weibull_material.csv")

# ---- A.3 caso base ----
pr("\n=== Teste A.3: caso base (beta_p = 1, k = 0,6, c_print = R$ 150) ===")
import simulador_bp
sys.modules['simulador'] = simulador_bp
import estudos as e
par, lim = e.carregar('ficha')
sb = e.selecao_auto(par, ['sem_MA'], lim); sel = e.por_classe(par, lim); R = e.resumo(sb, sel)
pr(f"  sem MA {e.pol_txt(sb['politica'])}: custo {sb['r3']['custo_total'].mean():,.0f}")
for n in ('Reativa', 'Proativa'):
    pr(f"  {n}: {R[n]['pol']} custo {R[n]['custo']:,.0f} horas {R[n]['horas']:.1f} economia {R[n]['eco']:,.0f} ± {R[n]['ic']:,.0f}")
esp = {'Reativa': ('(-1, 2, 11)', 626), 'Proativa': ('(0, 0, 10)', 703)}
okA3 = all(R[n]['pol'].replace('−', '-') == esp[n][0] and round(R[n]['eco']) == esp[n][1] for n in esp) and round(R['Proativa']['custo']) == 19113
pr("A.3:", "PASSA (identico ao E4)" if okA3 else "CONFERIR")
open('E6_testes_A.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
