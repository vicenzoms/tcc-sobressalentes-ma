"""Checagem pedida em 02/12/2026 (retorno do v2.1): a reativa de K = R$ 3.000 (E5_complementar) ficou na borda S = 18 da grade da ficha.
Refaz a selecao da reativa em K = 3.000 e K = 3.150 com a grade ampliada (S_max = 26) e informa as horas paradas do estagio 3 contra a meta (26,28 h).
Uso: python extra_borda_K.py -> imprime (salvo em extra_borda_K_saida.txt)"""
import sys, dataclasses, copy
sys.argv = ['x']
import estudos as e
par, lim = e.carregar('ficha')
lim = copy.deepcopy(lim)
for k in lim: lim[k]['S_max'] = 26
meta_h = (1 - e.META) * par.N * 8760
out = []
for K in (3000, 3150):
    p = dataclasses.replace(par, K=float(K))
    s = e.selecao_auto(p, ['reativa'], lim)
    r = s['r3']['horas_paradas_ano']
    out.append(f"K = {K}: reativa {e.pol_txt(s['politica'])}, horas paradas no estagio 3 = {r.mean():.2f} ± {1.96 * r.std(ddof=1) / len(r) ** .5:.2f} (meta {meta_h:.2f}); S_max final da grade = {s['lim']['reativa']['S_max']}")
open('extra_borda_K_saida.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print('\n'.join(out))
