"""Figura: horas paradas por ano da politica (4, 9) sem MA em funcao de lambda*L (formula exata e pontos simulados)."""
import csv, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
from analitico import analitico_sS
from estudo_m2_peca import parametros_peca
dados = list(csv.reader(open("saidas_m2/M2_curva_lambdaL.csv"), delimiter=";"))[1:]
x = np.array([float(r[0]) for r in dados]); y = np.array([float(r[1]) for r in dados]); e = np.array([float(r[2]) for r in dados])
g = np.linspace(0.05, 6.2, 200)
f = [analitico_sS(4, 9, lam / 2000.0, 2000.0)["B_medio"] * 8760 for lam in g]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.axvspan(1.5, 3, color="#e8eef7", zorder=0)
ax.plot(g, f, color="#1f3b73", lw=1.6, label="Fórmula (população infinita)")
ax.errorbar(x, y, yerr=e, fmt="o", color="#c4561b", ms=4, capsize=2, lw=1, label="Simulação (200 réplicas, IC de 95%)")
par = parametros_peca(887.0)
lam_caso = par.N * par.L_rep / par.mttf_orig
h_caso = float(y[np.argmin(abs(x - lam_caso))])
ax.plot([lam_caso], [h_caso], marker="o", ms=9, mfc="none", mec="black", mew=1.2, ls="none")
ax.annotate(f"caso\n(λ·L = {lam_caso:.1f}".replace(".", ",") + ")", (lam_caso, h_caso), xytext=(0.2, 1500), arrowprops=dict(arrowstyle="-", lw=0.8), fontsize=9)
ax.text(2.25, 3.0, "faixa-alvo", ha="center", fontsize=9, color="#44546a")
ax.set_yscale("symlog", linthresh=1)
ax.set_xlim(0, 6.2); ax.set_ylim(0, 10000)
ax.yaxis.set_major_locator(FixedLocator([0, 1, 10, 100, 1000, 10000]))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{int(v):,}".replace(",", ".")))
ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xticks(range(0, 7)); ax.set_xticklabels([str(i) for i in range(0, 7)])
ax.set_xlabel("Demanda esperada no prazo de reposição, λ·L"); ax.set_ylabel("Horas-máquina paradas por ano\n(escala logarítmica acima de 1 h)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(frameon=False, fontsize=8.5, loc="lower right")
fig.tight_layout(); fig.savefig("saidas_m2/Fig_horas_paradas_x_lambdaL.png", dpi=300)
