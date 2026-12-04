"""Script que gera os CSVs do M2 com a peca KHK PSA3-45J35 (impressora perfeita) e a curva de horas paradas x lambda*L.

Uso:  python estudo_m2_peca.py          (cerca de 20 s com 2 nucleos)
Saida: pasta saidas_m2/ (CSVs). Todo numero citado vem destes CSVs.

Metodo (igual ao do Pacote 4):
  Estagio 1: 40 replicas, semente 1001, todas as politicas da grade; filtra as que atingem a meta.
  Estagio 2: 400 replicas, semente 2002, nas candidatas em ordem de custo, em lotes de 8, ate achar um lote com alguma politica na meta (extensao do pacote: ele avalia as candidatas em ordem de custo ate achar uma que atinja a meta); escolhe-se a de menor custo do lote.
  Estagio 3: 1000 replicas, semente 3003, na escolhida; economia = diferenca pareada (numeros aleatorios comuns) contra a sem MA.
Grade (declarada): s de 0 a 8 e S de s+1 a 18, para as tres estrategias; na proativa, s* de 0 a min(s, 3).
Se a escolhida cair na borda (s = 8 ou S = 18), a grade e ampliada em 2 e o estudo e refeito.
"""
import os, sys, math, dataclasses, csv
from multiprocessing import Pool
import numpy as np
from simulador import Parametros, Politica, simular, media_ic, HORAS_ANO
from analitico import analitico_sS

OUT = "saidas_m2"
META = 0.9995
LIM0 = {"s_max": 8, "S_max": 18}
COMPS = ["custo_compra", "custo_pedidos", "custo_posse", "custo_posse_impressas", "custo_impressao", "custo_intervencao"]
CHAVES = ["custo_total", "disponibilidade", "horas_paradas_ano", "tentativas_ano", "fracao_com_impressa", "impressas_inst_ano", "vencidas_ano", "P_medio", "pedidos_ano"] + COMPS


def grade(estrategia, lim):
    pols = []
    for s in range(0, lim["s_max"] + 1):
        for S in range(s + 1, lim["S_max"] + 1):
            if estrategia == "sem_MA":
                pols.append(Politica(s, S, None))
            elif estrategia == "reativa":
                pols.append(Politica(s, S, -1))
            else:
                for ss in range(0, min(s, 3) + 1):
                    pols.append(Politica(s, S, ss))
    return pols


def _aval(args):
    par, pol, n, semente, completo = args
    res = [simular(par, pol, semente, rep) for rep in range(n)]
    if completo:
        return {k: np.array([r[k] for r in res]) for k in CHAVES}
    return {k: float(np.mean([r[k] for r in res])) for k in CHAVES}


_pool = None
def avaliar_lista(par, pols, n, semente, completo=False):
    global _pool
    if _pool is None:
        _pool = Pool(2)
    return _pool.map(_aval, [(par, p, n, semente, completo) for p in pols], chunksize=4)


def pol_txt(p):
    return f"({p.s_star}, {p.s}, {p.S})" if p.s_star is not None else f"({p.s}, {p.S})"


def selecao3(par, pols, meta=META, n1=40, n2=400, n3=1000):
    r1 = avaliar_lista(par, pols, n1, 1001)
    ok = sorted([(r["custo_total"], p) for p, r in zip(pols, r1) if r["disponibilidade"] >= meta], key=lambda x: x[0])
    if not ok:
        return None
    cand = [p for _, p in ok]
    escolhida = None
    for i in range(0, len(cand), 8):
        lote = cand[i:i + 8]
        r2 = avaliar_lista(par, lote, n2, 2002)
        bons = [(r["custo_total"], p) for p, r in zip(lote, r2) if r["disponibilidade"] >= meta]
        if bons:
            escolhida = min(bons, key=lambda x: x[0])[1]
            break
    if escolhida is None:
        return None
    return {"politica": escolhida, "n_politicas": len(pols), "n_atingem_meta_estagio1": len(ok),
            "r3": avaliar_lista(par, [escolhida], n3, 3003, completo=True)[0]}


def selecao_auto(par, estrategia, lim=LIM0):
    lim = dict(lim)
    for _ in range(5):
        res = selecao3(par, grade(estrategia, lim))
        if res is None:
            lim["S_max"] += 2
            continue
        p = res["politica"]; mudou = False
        if p.S >= lim["S_max"]:
            lim["S_max"] += 2; mudou = True
        if p.s >= lim["s_max"]:
            lim["s_max"] += 2; mudou = True
        if not mudou:
            break
    res["lim"] = lim
    return res


def diff_pareada(a, b):
    d = a - b
    return float(d.mean()), float(1.96 * d.std(ddof=1) / math.sqrt(len(d)))


def parametros_peca(c_orig):
    """Parametros do caso com a peca KHK PSA3-45J35 (impressora perfeita). Origem de cada valor na ficha v3."""
    return Parametros(N=6, mttf_orig=6000.0, L_rep=2000.0, c_orig=c_orig, h_orig=0.25 * c_orig / HORAS_ANO,
                      c_int=400.0, K=1500.0, k=0.6, t_print=25.1, c_print=150.0, h_print=37.5 / HORAS_ANO,
                      shelf_life=HORAS_ANO, p_ok=1.0, mtbf_imp=math.inf, mttr_imp=0.0)


def salvar(nome, cab, linhas):
    os.makedirs(OUT, exist_ok=True)
    with open(f"{OUT}/{nome}", "w", newline="") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(cab); w.writerows(linhas)


def curva_lambdaL():
    """Horas paradas por ano da politica (4, 9) sem MA em funcao de lambda*L, com a formula exata (populacao infinita)."""
    par0 = parametros_peca(887.0)
    L = par0.L_rep; linhas = []
    for lamL in [0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6]:
        par = dataclasses.replace(par0, mttf_orig=par0.N * L / lamL)
        r = avaliar_lista(par, [Politica(4, 9, None)], 200, 7, completo=True)[0]
        hm, hi = media_ic(r["horas_paradas_ano"])
        formula = analitico_sS(4, 9, par.N / par.mttf_orig, L)["B_medio"] * HORAS_ANO
        linhas.append([lamL, round(float(hm), 1), round(float(hi), 1), round(float(formula), 1)])
        print("lambda*L", linhas[-1], flush=True)
    salvar("M2_curva_lambdaL.csv", ["lambda_L", "horas_paradas_ano_simulado", "IC95", "horas_paradas_ano_formula"], linhas)


def comparacao(c_orig, nome_arq):
    par = parametros_peca(c_orig)
    estr = {"Sem MA": "sem_MA", "Reativa": "reativa", "Proativa": "proativa"}
    sel = {k: selecao_auto(par, v) for k, v in estr.items()}
    base = sel["Sem MA"]["r3"]; linhas = []
    for k, s_ in sel.items():
        r = s_["r3"]; p = s_["politica"]
        eco, ic = (0.0, 0.0) if k == "Sem MA" else diff_pareada(base["custo_total"], r["custo_total"])
        l = s_["lim"]
        linhas.append([k, pol_txt(p), round(float(r["custo_total"].mean())), round(float(r["horas_paradas_ano"].mean()), 1),
                       round(eco), round(ic), round(float(r["tentativas_ano"].mean()), 2), round(float(r["fracao_com_impressa"].mean()), 3),
                       f"s<= {l['s_max']}, S<= {l['S_max']}", s_["n_politicas"], s_["n_atingem_meta_estagio1"]])
        print(linhas[-1], flush=True)
    salvar(nome_arq, ["estrategia", "politica", "custo_R$/ano", "horas_paradas_ano", "economia_vs_semMA", "IC95", "tentativas_ano",
                      "fracao_com_impressa", "grade_final", "politicas_na_grade", "atingem_meta_no_estagio1"], linhas)


if __name__ == "__main__":
    curva_lambdaL()
    comparacao(887.0, "M2_comparacao_na_meta_c_orig_887.csv")
    comparacao(2500.0, "M2_comparacao_na_meta_c_orig_2500_internado.csv")
