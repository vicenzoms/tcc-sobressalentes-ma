import sys, dataclasses
sys.argv=['x']
import estudos as e
from estudo_m2_peca import avaliar_lista, diff_pareada
par, lim = e.carregar('ficha')
sb = e.selecao_auto(par, ['sem_MA'], lim); sel = e.por_classe(par, lim)
pol415 = [p for p in e.grade('sem_MA', sb['lim']['sem_MA']) if e.pol_txt(p) == '(4, 15)']
alt = avaliar_lista(par, pol415, e.SEL['n3'], 3003, completo=True)[0]
esc = sb['r3']
print('(4,16): custo', esc['custo_total'].mean(), 'horas', esc['horas_paradas_ano'].mean())
m=alt['horas_paradas_ano']; import numpy as np
print('(4,15): custo', alt['custo_total'].mean(), 'horas %.1f ± %.1f' % (m.mean(), 1.96*m.std(ddof=1)/len(m)**.5))
m=esc['horas_paradas_ano']; print('(4,16): horas %.1f ± %.1f' % (m.mean(), 1.96*m.std(ddof=1)/len(m)**.5))
for n in ('Reativa','Proativa'):
    r = sel[n]['r3']
    d,ic = diff_pareada(alt['custo_total'], r['custo_total'])
    d0,ic0 = diff_pareada(esc['custo_total'], r['custo_total'])
    print(n, 'economia vs (4,16): %.0f ± %.0f ; vs (4,15): %.0f ± %.0f' % (d0,ic0,d,ic))
    h=r['horas_paradas_ano']; print('  horas %.1f ± %.1f' % (h.mean(), 1.96*h.std(ddof=1)/len(h)**.5))
d,ic=diff_pareada(sel['Proativa']['r3']['custo_total'], sel['Reativa']['r3']['custo_total']); print('pro-rea', d, ic)
