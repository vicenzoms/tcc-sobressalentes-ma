"""E6 (extensao de 02/12/2026): vida Weibull da peca impressa (beta_p) e materiais mais baratos.
Fatorial 3 x 4 x 3 = 36 pontos: beta_p in (1, 2, 3), k in (0,1; 0,2; 0,3; 0,6), c_print in (50, 100, 150) R$ por tentativa,
com h_print = 25% a.a. de c_print. Demais parametros: ficha v7. Selecao em tres estagios (sementes 1001, 2002, 3003; 1.000 replicas
no estagio 3), grade ampliada automaticamente se a escolhida cair na borda. A sem MA nao depende da impressa: referencia unica,
economia pareada nas replicas da semente 3003. Usa simulador_bp.py sem alterar simulador.py nem estudos.py.
Uso:  python e6_weibull_material.py   -> saidas_ficha/E6_weibull_material_selecao3estagios.csv"""
import sys, dataclasses, json, os
sys.argv = ['x']
import simulador_bp
sys.modules['simulador'] = simulador_bp          # estudos.py e estudo_m2_peca.py passam a usar simulador_bp (beta_p = 1 reproduz simulador.py: Teste A.1)
import numpy as np
import estudo_m2_peca as m2
m2.CHAVES = m2.CHAVES + ["impressas_quebram_ano"]
import estudos as e
HORAS = 8760.0
BETAS, KS, CPS = (1, 2, 3), (0.1, 0.2, 0.3, 0.6), (50, 100, 150)
CAB = ["beta_p", "k", "c_print", "classe", "politica", "custo", "horas_paradas", "IC_horas", "economia", "IC_economia",
       "tentativas_ano", "impressas_instaladas_ano", "impressas_quebram_ano", "vencidas_ano", "reprovadas_ano_esperado",
       "fracao_com_impressa", "ponte_media_h", "pol_semMA", "custo_semMA", "melhor_classe_com_MA"]
def ic(x): return float(1.96 * x.std(ddof=1) / len(x) ** .5)
def main(saida="saidas_ficha/E6_weibull_material_selecao3estagios.csv", pontos=None):
    par, lim = e.carregar('ficha')
    sb = e.selecao_auto(par, ['sem_MA'], lim)
    print("sem MA", e.pol_txt(sb['politica']), round(float(sb['r3']['custo_total'].mean())), flush=True)
    linhas = []
    pts = pontos or [(b, k, c) for b in BETAS for k in KS for c in CPS]
    for b, k, c in pts:
        p = dataclasses.replace(par, k=k, beta_p=float(b), c_print=float(c), h_print=0.25 * c / HORAS)
        sel = e.por_classe(p, lim)
        if any(v is None for v in sel.values()):
            print(f"  beta_p={b} k={k} c_print={c}: sem politica na meta", flush=True)
            for n in ("Reativa", "Proativa"):
                linhas.append([b, k, c, n, "sem política"] + [""] * 15)
            continue
        R = e.resumo(sb, sel)
        melhor = max(("Reativa", "Proativa"), key=lambda n: R[n]["eco"])
        for n in ("Reativa", "Proativa"):
            r = sel[n]["r3"]; N = p.N
            inst = float(r["impressas_inst_ano"].mean())
            ponte = float(r["fracao_com_impressa"].mean()) * N * HORAS / inst if inst > 0 else 0.0
            tent = float(r["tentativas_ano"].mean())
            linhas.append([b, k, c, n, R[n]["pol"], round(R[n]["custo"]), round(R[n]["horas"], 1), round(ic(r["horas_paradas_ano"]), 1),
                           round(R[n]["eco"]), round(R[n]["ic"]), round(tent, 2), round(inst, 2), round(float(r["impressas_quebram_ano"].mean()), 2),
                           round(float(r["vencidas_ano"].mean()), 2), round(tent * (1 - p.p_ok), 2), round(float(r["fracao_com_impressa"].mean()), 4),
                           round(ponte), e.pol_txt(sb["politica"]), round(float(sb["r3"]["custo_total"].mean())), melhor])
        print(f"  beta_p={b} k={k} c_print={c}: reativa {R['Reativa']['pol']} {R['Reativa']['eco']:,.0f}±{R['Reativa']['ic']:,.0f} | proativa {R['Proativa']['pol']} {R['Proativa']['eco']:,.0f}±{R['Proativa']['ic']:,.0f} | melhor {melhor}", flush=True)
        e.salvar_csv(saida, CAB, linhas)
    e.salvar_csv(saida, CAB, linhas)
if __name__ == "__main__":
    main()
