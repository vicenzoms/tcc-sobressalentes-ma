"""Figura 5.1: caminho em blocos (Parte E do documento de 02/12/2026); o trecho do trabalho fica destacado."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavuserif", "font.size": 9})
et = [("1. Demanda", "vida das originais\n(Weibull, com censura)", "no trabalho: vida\ndeclarada na ficha", "parcial"),
      ("2. Réplica", "material e processo\n($k$, custo, $p_{ok}$, validade)", "no trabalho: PA6 e a sensibilidade\na $k$, $c_{print}$ e $\\beta_p$", "parcial"),
      ("3. Política por\ncomponente", "($s^*$, $s$, $S$) com\nimpressora que falha,\nna meta", "núcleo do trabalho:\nsimulador e E1 a E5", "tcc"),
      ("4. Carteira", "carga das impressoras,\npedidos conjuntos, fila", "no trabalho: conta de\nescala e capacidade", "parcial"),
      ("5. Aplicativo", "integra as etapas\npara uso na empresa", "fora do trabalho", "fora")]
fig, ax = plt.subplots(figsize=(11, 3.2)); ax.set_xlim(0, 11.3); ax.set_ylim(0, 3.2); ax.axis("off")
cor = {"tcc": ("#d95f02", "#fde3cf", 2.2), "parcial": ("#1f77b4", "#e3eef8", 1.2), "fora": ("#888888", "#f1f1f1", 1.0)}
w, g = 1.9, 0.38
for i, (t, d, n, k) in enumerate(et):
    x = 0.1 + i * (w + g); ec, fc, lw = cor[k]
    ax.add_patch(FancyBboxPatch((x, 0.9), w, 1.9, boxstyle="round,pad=0.02,rounding_size=0.08", ec=ec, fc=fc, lw=lw, ls="--" if k == "fora" else "-"))
    ax.text(x + w / 2, 2.5, t, ha="center", va="center", fontweight="bold", fontsize=9)
    ax.text(x + w / 2, 1.75, d, ha="center", va="center", fontsize=8)
    ax.text(x + w / 2, 0.45, n, ha="center", va="center", fontsize=8, color=ec if k != "fora" else "#555555")
    if i < 4: ax.add_patch(FancyArrowPatch((x + w + 0.02, 1.85), (x + w + g - 0.02, 1.85), arrowstyle="-|>", mutation_scale=12, color="k", lw=1))
ax.text(0.1 + 2 * (w + g) + w / 2, 3.05, "parte central do trabalho", ha="center", fontsize=8, color="#d95f02")
fig.savefig("saidas_ficha/fig_5_1_caminho.png", dpi=200, bbox_inches="tight")
