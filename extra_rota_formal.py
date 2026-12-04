"""Pontos adicionais do E5 complementar para a rota de importacao formal (retorno de 01/12/2026).
Roda K = 3.150 e K = 5.670 R$/pedido (centro e maximo composto da rota formal, Ficha v7) e c_int = 73 R$/troca
(mao de obra pura, Ficha v7), com o mesmo procedimento de E5compl() em estudos.py, sem alterar o codigo congelado. A grade de S foi ampliada
(S_max = 26) porque com K = 5.670 a politica reativa tocava a borda S = 18 da grade da ficha.
Uso:  python extra_rota_formal.py      -> saidas_ficha/E5_rota_formal.csv"""
import sys, dataclasses
sys.argv = ['x']
import estudos as e
par, lim = e.carregar('ficha')
import copy
# grade ampliada: com K = 5.670 a reativa tocava a borda S = 18 da grade da ficha; aqui S_max = 26 em todos os pontos
lim = copy.deepcopy(lim)
for k in lim: lim[k]['S_max'] = 26
pts = [("K", v, dataclasses.replace(par, K=float(v))) for v in (3150, 5670)]
pts += [("c_int", 73, dataclasses.replace(par, c_int=73.0))]
linhas = []
for var, val, p in pts:
    sb = e.selecao_auto(p, ["sem_MA"], lim); sel = e.por_classe(p, lim)
    R = e.resumo(sb, sel)
    linhas.append([var, val, e.pol_txt(sb["politica"]), round(float(sb["r3"]["custo_total"].mean()))] + e._cols_classes(R))
    print(f"{var}={val}: sem MA {e.pol_txt(sb['politica'])} | reativa {R['Reativa']['pol']} {R['Reativa']['eco']:,.0f}±{R['Reativa']['ic']:,.0f} h {R['Reativa']['horas']:.1f} | proativa {R['Proativa']['pol']} {R['Proativa']['eco']:,.0f}±{R['Proativa']['ic']:,.0f} h {R['Proativa']['horas']:.1f} | dif {R['dif']['dc']:,.0f}±{R['dif']['icc']:,.0f} {R['dif']['melhor']}", flush=True)
e.salvar_csv("saidas_ficha/E5_rota_formal.csv", ["variavel", "valor", "pol_semMA", "custo_semMA"] + e.CAB_CLASSES, linhas)
