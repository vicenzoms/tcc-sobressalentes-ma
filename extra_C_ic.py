"""Parte C com 1.000 replicas (complemento de 03/12/2026).
1) As escolhas (por v) vem da fronteira de Pareto (E4_pareto.csv, 1.000 replicas da semente 3003, da pareto_v2 de estudos.py); para a sem MA, a grade e ampliada (s ate 9, S ate 24) para
   que a escolhida nao fique na borda (com v = R$ 1.000 a escolhida era (7, 18), com S na borda da grade da ficha).
2) A economia em custo + v x horas e pareada, nas mesmas replicas da fronteira (1.000 da semente 3003), com a sem MA do mesmo v
   e vem com IC de 95%. A linha v = 0 sai da tabela (sem meta e sem valor na hora, a melhor politica e quase nao ter estoque).
Uso: python extra_C_ic.py -> saidas_ficha/C_horas_em_valor.csv, fig_C_valor_hora.png, C_ic_saida.txt"""
import csv, math, sys
sys.argv = ['x']
import numpy as np
import estudos as e, estudo_m2_peca as m2
from simulador import Politica
D = "saidas_ficha/"
num = lambda s: float(str(s).replace(",", "."))
fmt = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
par, lim = e.carregar('ficha')
v_ref = 109
VS = (v_ref, 250, 500, 1000)
def pol_de(t):
    import ast
    t = ast.literal_eval(t.replace("−", "-"))
    return Politica(t[1], t[2], t[0]) if len(t) == 3 else Politica(t[0], t[1], None)
pool = {}
for r in csv.DictReader(open(D + "E4_pareto.csv", encoding="utf-8-sig"), delimiter=";"):
    pool.setdefault(r["estrategia"], []).append((pol_de(r["politica"]), num(r["custo"]), num(r["horas_paradas_ano"])))
# grade ampliada da sem MA (1.000 replicas, semente 3003, como a fronteira)
gr = e.grade("sem_MA", {"s_max": 9, "S_max": 24})
rs = m2.avaliar_lista(par, gr, 1000, 3003)
ext = [(p, float(r["custo_total"]), float(r["horas_paradas_ano"])) for p, r in zip(gr, rs)]
pool["Sem MA"] = pool["Sem MA"] + ext
cache = {}
def aval(p):
    k = (p.s, p.S, p.s_star)
    if k not in cache: cache[k] = m2.avaliar_lista(par, [p], 1000, 3003, completo=True)[0]
    return cache[k]
linhas = []; log = []; curvas = {"Reativa": [], "Proativa": []}
for v in VS:
    esc = {k: min(pool[k], key=lambda t: t[1] + v * t[2]) for k in pool}
    ref = esc["Sem MA"]; rr = aval(ref[0]); Cref = rr["custo_total"] + v * rr["horas_paradas_ano"]
    borda = ref[0].S >= 24 or ref[0].s >= 9
    linhas.append([v, "Sem MA", e.pol_txt(ref[0]) if hasattr(e, "pol_txt") else m2.pol_txt(ref[0]), round(float(rr["custo_total"].mean())), round(float(rr["horas_paradas_ano"].mean()), 1), "", "", ""])
    for cl in ("Reativa", "Proativa"):
        p = esc[cl][0]; r = aval(p); C = r["custo_total"] + v * r["horas_paradas_ano"]
        eco, ic = m2.diff_pareada(Cref, C)
        linhas.append([v, cl, m2.pol_txt(p), round(float(r["custo_total"].mean())), round(float(r["horas_paradas_ano"].mean()), 1), round(eco), round(ic), round(float(rr["horas_paradas_ano"].mean() - r["horas_paradas_ano"].mean()), 1)])
        curvas[cl].append((v, eco, ic))
    log.append(f"v={v}: sem MA {m2.pol_txt(ref[0])} (borda da grade ampliada: {borda}); " + "; ".join(f"{cl} {m2.pol_txt(esc[cl][0])}" for cl in ("Reativa", "Proativa")))
with open(D + "C_horas_em_valor.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["v_R$_por_h", "classe", "politica_escolhida", "custo", "horas_paradas", "economia_em_valor", "IC_economia_em_valor", "horas_evitadas"])
    for l in linhas: w.writerow([str(x).replace(".", ",") if isinstance(x, float) else x for x in l])
open(D + "C_ic_saida.txt", "w", encoding="utf-8").write("\n".join(log) + "\n"); print("\n".join(log))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
plt.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavuserif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
vc = FuncFormatter(lambda x, _: fmt(x))
fig, ax = plt.subplots(figsize=(6.2, 3.9))
for cl, c in (("Reativa", "#1f77b4"), ("Proativa", "#d95f02")):
    ax.errorbar([a for a, _, _ in curvas[cl]], [b for _, b, _ in curvas[cl]], yerr=[i for _, _, i in curvas[cl]], fmt="-o", ms=4, capsize=2, color=c, label=cl)
ax.set_ylim(0, 1700); ax.set_xlim(0, 1050)
ax.set_xlabel("Valor da hora de máquina parada, v (R\\$/h)"); ax.set_ylabel("Economia em custo + v × horas (R$/ano)")
ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, loc="center right")
fig.tight_layout(); fig.savefig(D + "fig_C_valor_hora.png", dpi=200)
