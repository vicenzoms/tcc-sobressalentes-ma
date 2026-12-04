"""Figuras E6.1 e E6.2 e k minimo por material, a partir de saidas_ficha/E6_weibull_material.csv.
Uso: python e6_figuras.py -> saidas_ficha/fig_E6_1_economia_x_k.png, fig_E6_2_mapa_k_cprint.png, E6_k_minimo.csv"""
import csv, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
D = "saidas_ficha/"
n = lambda s: float(str(s).replace(",", "."))
rows = list(csv.DictReader(open(D + "E6_weibull_material.csv", encoding="utf-8-sig"), delimiter=";"))
BETAS, KS, CPS = (1, 2, 3), (0.1, 0.2, 0.3, 0.6), (50, 100, 150)
E = {}   # (b,k,c) -> {classe: (eco, ic)}
for r in rows: E.setdefault((int(n(r["beta_p"])), n(r["k"]), int(n(r["c_print"]))), {})[r["classe"]] = (n(r["economia"]), n(r["IC_economia"]))
best = {key: max(v.values(), key=lambda t: t[0]) for key, v in E.items()}
PA6 = best[(1, 0.6, 150)][0]             # R$ 703: caso base
PA6b = {b: best[(b, 0.6, 150)][0] for b in BETAS}  # PA6 com a mesma forma beta_p
fmt = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
plt.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavuserif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
cor = {1: "#555555", 2: "#1f77b4", 3: "#d95f02"}
# ---- E6.1
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.7), sharey=True)
for ax, c in zip(axs, CPS):
    for b in BETAS:
        ax.errorbar(KS, [best[(b, k, c)][0] for k in KS], yerr=[best[(b, k, c)][1] for k in KS], fmt="-o", ms=4, lw=1.2, capsize=2, color=cor[b], label=f"$\\beta_p$ = {b}")
    ax.axhline(PA6, color="k", ls="--", lw=0.9); ax.set_xticks(KS); ax.set_xticklabels([fmt(k, 1) for k in KS])
    ax.set_xlabel("$k$ (vida da impressa ÷ vida da original)"); ax.set_title(f"$c_{{print}}$ = R\\$ {c}", fontsize=10)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x)))
axs[0].set_ylabel("Economia da melhor classe com MA (R$/ano)")
axs[0].text(0.6, PA6 + 14, "caso base (R\\$ 703)", fontsize=8, ha="right")
axs[2].legend(frameon=False, loc="lower right", fontsize=8)
fig.tight_layout(); fig.savefig(D + "fig_E6_1_economia_x_k.png", dpi=200); plt.close(fig)
# ---- k minimo (interpolacao linear na grade de k, c_print = 100) para igualar o PA6 com a mesma forma beta_p
def kmin(b, c, alvo):
    ys = [best[(b, k, c)][0] for k in KS]
    for i in range(len(KS) - 1):
        if ys[i] < alvo <= ys[i + 1]:
            return KS[i] + (alvo - ys[i]) * (KS[i + 1] - KS[i]) / (ys[i + 1] - ys[i])
    return KS[0] if ys[0] >= alvo else None
lin = []
for b in BETAS:
    for c in CPS:
        lin.append([b, c, round(PA6b[b]), kmin(b, c, PA6b[b]) and round(kmin(b, c, PA6b[b]), 2), kmin(b, c, PA6) and round(kmin(b, c, PA6), 2)])
with open(D + "E6_k_minimo.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["beta_p", "c_print", "economia_PA6_mesmo_beta", "k_minimo_igualar_PA6_mesmo_beta", "k_minimo_igualar_703"])
    for l in lin: w.writerow([str(x).replace(".", ",") for x in l])
for l in lin: print(l)
# ---- E6.2: mapa k x c_print
fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.9), sharey=True)
for ax, b in zip(axs, BETAS):
    Z = np.array([[best[(b, k, c)][0] for k in KS] for c in CPS])
    ks = np.arange(len(KS))
    im = ax.imshow(Z - PA6b[b], origin="lower", cmap="RdBu", vmin=-500, vmax=500, aspect="auto")
    for i, c in enumerate(CPS):
        for j, k in enumerate(KS):
            ax.text(j - 0.08, i, fmt(Z[i, j]), ha="center", va="center", fontsize=8, color="k")
            if Z[i, j] > PA6b[b] + best[(b, k, c)][1]:
                ax.plot(j + 0.34, i, marker="^", ms=5, color="k")
    ax.set_xticks(ks); ax.set_xticklabels([fmt(k, 1) for k in KS]); ax.set_yticks(range(3)); ax.set_yticklabels(["R$ 50", "R$ 100\n(PLA, PETG)", "R$ 150\n(PA6 base)"])
    ax.set_xlabel("$k$ (vida relativa da impressa)"); ax.set_title(f"$\\beta_p$ = {b} (PA6: R\\$ {fmt(PA6b[b])})", fontsize=10)
    # materiais: PLA (R$ 99) e PETG (R$ 102) caem junto da linha de R$ 100
axs[0].set_ylabel("Custo por tentativa, $c_{print}$ (R\\$)")
cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.02); cb.set_label("Economia menos a do PA6 com o mesmo $\\beta_p$ (R\\$/ano)")
fig.savefig(D + "fig_E6_2_mapa_k_cprint.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("PA6 por beta:", PA6b)
