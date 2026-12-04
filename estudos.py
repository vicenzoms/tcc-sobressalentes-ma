"""Pacote 4: experimentos E1 a E5, selecao em tres estagios e fronteira de Pareto.
Uso:  python estudos.py provisorio     -> parametros provisorios (conferencia contra a referencia do Pacote 4)
      python estudos.py ficha          -> parametros de ficha_parametros.json (resultados do TCC)
      acrescente --rapido para testar o script em poucos segundos (numeros sem valor)
Reaproveita de estudo_m2_peca.py: grade, pool de processos, selecao em tres estagios e diferenca pareada.
Tudo que vai para o TCC sai deste script (CSVs e PNGs em saidas_<versao>/)."""
import sys, os, json, math, dataclasses, csv, time
from multiprocessing import Pool
import numpy as np
from simulador import Parametros, Politica, simular, media_ic, HORAS_ANO

META = 0.9995
COMPS = ["custo_compra", "custo_pedidos", "custo_posse", "custo_posse_impressas", "custo_impressao", "custo_intervencao"]
CHAVES = ["custo_total", "disponibilidade", "horas_paradas_ano", "tentativas_ano", "fracao_com_impressa"] + COMPS

# ---------- funcoes reaproveitadas do estudo_m2_peca.py (grade, pool, selecao em tres estagios, diferenca pareada) ----------
from estudo_m2_peca import grade, avaliar_lista, pol_txt, selecao3, diff_pareada

CPRINT_VALS = (150, 600, 1500, 3000)            # na versao da ficha entram tambem 100 e 300 (faixa da ficha)
SEL = {"n1": 40, "n2": 400, "n3": 1000}      # replicas dos tres estagios (a opcao --rapido reduz, so para teste)
LIM_PROV = {"sem_MA": {"s_max": 8, "S_max": 14}, "reativa": {"s_max": 6, "S_max": 12}, "proativa": {"s_max": 6, "S_max": 12}}
LIM_FICHA = {k: {"s_max": 8, "S_max": 18} for k in LIM_PROV}

def estrategia_de(pol):
    return "sem_MA" if pol.s_star is None else ("reativa" if pol.s_star == -1 else "proativa")

def selecao_auto(par, keys, lim):
    """Selecao em tres estagios sobre as estrategias 'keys'. Se a escolhida cair na borda da grade, amplia em 2 e refaz."""
    import copy
    lim = copy.deepcopy(lim)
    res, mudou = None, False
    for _ in range(6):
        pols = []
        for k in keys:
            pols += grade(k, lim[k])
        res = selecao3(par, pols, meta=META, **SEL)
        mudou = False
        if res is None:
            for k in keys:
                lim[k]["S_max"] += 2
            mudou = True
            continue
        l = lim[estrategia_de(res["politica"])]
        if res["politica"].S >= l["S_max"]:
            l["S_max"] += 2; mudou = True
        if res["politica"].s >= l["s_max"]:
            l["s_max"] += 2; mudou = True
        if not mudou:
            break
    if res is not None:
        res["lim"] = lim; res["borda_residual"] = mudou
    return res

# ---------- Pareto (Passo 4) ----------
def pareto(items):
    ordem = sorted(items, key=lambda r: (r["custo_total"], -r["disponibilidade"]))
    front, melhor = [], -1.0
    for r in ordem:
        if r["disponibilidade"] > melhor:
            front.append(r); melhor = r["disponibilidade"]
    return front

# ---------- helpers ----------
def Lef(par):
    if math.isinf(par.mtbf_imp) or par.mttr_imp <= 0:
        return par.t_print / par.p_ok
    A = par.mtbf_imp / (par.mtbf_imp + par.mttr_imp)
    return (1 - A) * par.mttr_imp + par.t_print / (par.p_ok * A)

def A_imp(par):
    return 1.0 if (math.isinf(par.mtbf_imp) or par.mttr_imp <= 0) else par.mtbf_imp / (par.mtbf_imp + par.mttr_imp)

def salvar_csv(caminho, cab, linhas):
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cab)
        for l in linhas:
            w.writerow([str(x).replace(".", ",") if isinstance(x, float) else x for x in l])

def fmt(x, d=1):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")

def borda(pol, lim, grade_lim):
    avisos = []
    if pol.S >= grade_lim["S_max"]:
        avisos.append("S na borda da grade")
    if pol.s >= grade_lim["s_max"]:
        avisos.append("s na borda da grade")
    return avisos

# ---------- experimentos ----------
def E2(par, out, lim):
    linhas = []
    for mttr in [0, 24, 72, 168, 336, 720]:
        p = dataclasses.replace(par, mttr_imp=float(mttr))
        pols = grade("reativa", lim["reativa"]) + grade("proativa", lim["proativa"])
        r1 = avaliar_lista(p, pols, 40, 1001)
        ok = [(r["custo_total"], pol, r) for pol, r in zip(pols, r1) if r["disponibilidade"] >= META]
        c, pol, r = min(ok, key=lambda x: x[0])
        linhas.append([mttr, round(A_imp(p), 3), round(Lef(p), 1), pol_txt(pol), round(c), pol.s_star])
        print(f"  E2 mttr={mttr}: A={A_imp(p):.3f} Lef={Lef(p):.1f} pol={pol_txt(pol)} custo={c:,.0f}")
    salvar_csv(f"{out}/E2_s_estrela_x_impressora.csv", ["mttr_imp", "A_impressora", "E_Lef_h", "politica", "custo", "s_estrela"], linhas)
    return linhas

def E3(par, out, lim):
    perf = dataclasses.replace(par, mtbf_imp=math.inf, mttr_imp=0.0, p_ok=1.0)
    sel_r = selecao_auto(perf, ["reativa"], lim)
    sel_p = selecao_auto(perf, ["proativa"], lim)
    pr, pp = sel_r["politica"], sel_p["politica"]
    print(f"  E3 reativa(perfeita)={pol_txt(pr)} proativa(perfeita)={pol_txt(pp)}")
    cols = [("Perfeita", perf)] + [(f"mttr={m}", dataclasses.replace(par, mttr_imp=float(m))) for m in (72, 168, 336, 720)]
    linhas = []
    for nome, pol in [("Reativa", pr), ("Proativa", pp)]:
        row = [nome, pol_txt(pol)]
        for _, p in cols:
            r = avaliar_lista(p, [pol], 400, 3003)[0]
            row.append(round(r["horas_paradas_ano"], 1))
        linhas.append(row)
    cab = ["estrategia", "politica"] + [f"{n} (A={A_imp(p):.3f})" for n, p in cols]
    salvar_csv(f"{out}/E3_custo_de_supor_perfeita.csv", cab, linhas)
    for l in linhas:
        print("  E3", l)
    return linhas, [A_imp(p) for _, p in cols]

def E4(par, out, lim):
    estr = {"Sem MA": "sem_MA", "Reativa": "reativa", "Proativa": "proativa"}
    sel = {k: selecao_auto(par, [v], lim) for k, v in estr.items()}
    base = sel["Sem MA"]["r3"]
    linhas, decomp = [], []
    for k, s_ in sel.items():
        r = s_["r3"]; pol = s_["politica"]
        eco, ic = (0.0, 0.0) if k == "Sem MA" else diff_pareada(base["custo_total"], r["custo_total"])
        l0 = lim[estr[k]]; l1 = s_["lim"][estr[k]]
        aviso = "grade ampliada" if l0 != l1 else ""
        linhas.append([k, pol_txt(pol), round(float(r["custo_total"].mean())), round(float(r["horas_paradas_ano"].mean()), 1),
                       round(eco), round(ic), round(float(r["fracao_com_impressa"].mean()), 3), aviso])
        decomp.append([k] + [round(float(r[c].mean())) for c in COMPS])
        print(f"  E4 {k}: {pol_txt(pol)} custo={r['custo_total'].mean():,.0f} horas={r['horas_paradas_ano'].mean():.1f} economia={eco:,.0f} ± {ic:,.0f} {aviso}")
    salvar_csv(f"{out}/E4_comparacao_na_meta.csv", ["estrategia", "escolhida", "custo", "horas_paradas_ano", "economia_vs_semMA", "IC95", "fracao_com_impressa", "avisos"], linhas)
    salvar_csv(f"{out}/E4_decomposicao_custo.csv", ["estrategia"] + COMPS, decomp)
    dif = [["Proativa - Sem MA"] + [round(d - b_) for d, b_ in zip(decomp[2][1:], decomp[0][1:])]]
    salvar_csv(f"{out}/E4_diferenca_decomposicao_proativa.csv", ["comparacao"] + COMPS, dif)
    print("  E4 diferenca proativa - sem MA:", dif[0])
    return linhas, decomp, sel

def E5_conferencia(par, out, lim):
    """Modo de CONFERENCIA com a referencia do Pacote 4: so o estagio 1 (40 replicas, semente 1001).
    Economia = custo da melhor sem MA - custo da melhor com MA, ambas escolhidas e medidas nas mesmas 40 replicas.
    Esse estimador e otimista (as duas medias sao minimos de muitas candidatas); serve para conferir, nao para o TCC."""
    def melhor(p, keys):
        pols = []
        for k in keys:
            pols += grade(k, lim[k])
        rs = avaliar_lista(p, pols, 40, 1001)
        ok = [(r["custo_total"], pol) for pol, r in zip(pols, rs) if r["disponibilidade"] >= META]
        return min(ok, key=lambda x: x[0])
    cb, pb = melhor(par, ["sem_MA"])
    casos = [("k", k, dataclasses.replace(par, k=k)) for k in (0.1, 0.3, 0.6, 1.0)]
    casos += [("c_print", c, dataclasses.replace(par, c_print=float(c), h_print=0.25 * c / HORAS_ANO)) for c in (150, 600, 1500, 3000)]
    linhas = []
    for var, val, p in casos:
        cm, pm = melhor(p, ["reativa", "proativa"])
        eco = cb - cm
        linhas.append([var, val, pol_txt(pm), round(eco), round(100 * eco / cb, 1)])
        print(f"  E5-conferencia {var}={val}: {pol_txt(pm)} economia={eco:,.0f} ({100*eco/cb:.1f}%) [baseline estagio 1: {pol_txt(pb)} {cb:,.0f}]")
    salvar_csv(f"{out}/E5_conferencia_estagio1.csv", ["variavel", "valor", "politica_MA", "economia_vs_semMA", "economia_pct"], linhas)
    return linhas

def pareto_dados(par, out, lim, n=100):
    dados = {}
    for k, key in [("Sem MA", "sem_MA"), ("Reativa", "reativa"), ("Proativa", "proativa")]:
        pols = grade(key, lim[key])
        rs = avaliar_lista(par, pols, n, 4004)
        itens = [dict(r, pol=pol_txt(p)) for p, r in zip(pols, rs)]
        dados[k] = pareto(itens)
    linhas = []
    for k, f in dados.items():
        for r in f:
            linhas.append([k, r["pol"], round(r["custo_total"]), round(r["horas_paradas_ano"], 2), round(r["disponibilidade"], 5)])
    salvar_csv(f"{out}/E4_pareto.csv", ["estrategia", "politica", "custo", "horas_paradas_ano", "disponibilidade"], linhas)
    return dados

def E5(par, out, lim):
    estr_ma = grade("reativa", lim["reativa"]) + grade("proativa", lim["proativa"])
    selb = selecao_auto(par, ["sem_MA"], lim)
    base = selb["r3"]
    def ma_otima(p):
        return selecao_auto(p, ["reativa", "proativa"], lim)
    linhas = []
    casos = [("k", k, dataclasses.replace(par, k=k)) for k in (0.1, 0.3, 0.6, 1.0)]
    casos += [("c_print", c, dataclasses.replace(par, c_print=float(c), h_print=0.25 * c / HORAS_ANO)) for c in CPRINT_VALS]
    for var, val, p in casos:
        s = ma_otima(p)
        if s is None:
            linhas.append([var, val, "-", "nenhuma atinge a meta", "-", "-"]); continue
        eco, ic = diff_pareada(base["custo_total"], s["r3"]["custo_total"])
        linhas.append([var, val, pol_txt(s["politica"]), round(eco), round(ic), round(100 * eco / float(base["custo_total"].mean()), 1)])
        if s["lim"] != lim: print("    (grade ampliada)")
        print(f"  E5 {var}={val}: {pol_txt(s['politica'])} economia={eco:,.0f} ± {ic:,.0f} ({100*eco/float(base['custo_total'].mean()):.1f}%)")
    salvar_csv(f"{out}/E5_sensibilidade.csv", ["variavel", "valor", "politica_MA", "economia_vs_semMA", "IC95", "economia_pct"], linhas)
    return linhas

# ---------- figuras ----------
def figuras(out, par, par_E2, par_E3, par_E4, par_E5, pareto_d, e3, e4, e5):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    vc = FuncFormatter(lambda x, _: fmt(x, 0 if abs(x - round(x)) < 1e-9 else 1).replace("-", MENOS))
    meta_h = (1 - META) * par.N * HORAS_ANO
    cores = {"Sem MA": "#555555", "Reativa": "#1f77b4", "Proativa": "#d95f02"}
    # 1 Pareto
    fig, ax = plt.subplots(figsize=(6.2, 4))
    for k, f in pareto_d.items():
        ax.plot([r["horas_paradas_ano"] for r in f], [r["custo_total"] for r in f], "-o", ms=3, color=cores[k], label=k)
    ax.axvline(meta_h, color="k", ls="--", lw=1); ax.text(meta_h, ax.get_ylim()[1], " meta", va="top", ha="left")
    ax.set_xscale("symlog", linthresh=1); ax.set_xlim(0, None); ax.set_xticks([0, 1, 10, 100, 1000]); ax.set_xlabel("Horas-máquina paradas por ano (h/ano)"); ax.set_ylabel("Custo anual (R$/ano)")
    ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(f"{out}/fig1_pareto.png", dpi=200); plt.close(fig)
    # 2 s* x A
    e2 = list(csv.reader(open(f"{out}/E2_s_estrela_x_impressora.csv", encoding="utf-8-sig"), delimiter=";"))[1:]
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    A = [float(r[1].replace(",", ".")) for r in e2]; ss = [int(r[5]) for r in e2]
    ax.plot(A, ss, "-o", color="#d95f02"); ax.set_xlabel("Disponibilidade da impressora"); ax.set_ylabel("s* da política escolhida")
    ax.invert_xaxis(); ax.set_yticks(sorted(set(ss) | {-1, 0}))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x, 2)))
    fig.tight_layout(); fig.savefig(f"{out}/fig2_sstar_x_impressora.png", dpi=200); plt.close(fig)
    # 3 E3
    linhas, As = e3
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    for l in linhas:
        ax.plot(As, l[2:], "-o", color=cores["Reativa" if l[0] == "Reativa" else "Proativa"], label=f"{l[0]} {l[1]}")
    ax.axhline(meta_h, color="k", ls="--", lw=1); ax.text(As[-1], meta_h, " meta", va="bottom", ha="right")
    ax.set_yscale("symlog", linthresh=1); ax.set_ylim(0, None); ax.set_yticks([0, 1, 10, 100]); ax.invert_xaxis()
    ax.set_xlabel("Disponibilidade da impressora"); ax.set_ylabel("Horas-máquina paradas por ano (h/ano)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x, 2))); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(f"{out}/fig3_horas_x_impressora.png", dpi=200); plt.close(fig)
    # 4 decomposicao
    dec = list(csv.reader(open(f"{out}/E4_decomposicao_custo.csv", encoding="utf-8-sig"), delimiter=";"))
    cab, rows = dec[0][1:], dec[1:]
    nomes = ["Compra", "Pedidos", "Posse de originais", "Posse de impressas", "Impressão", "Intervenção"]
    paleta = ["#4c78a8", "#9ecae9", "#59a14f", "#b6d7a8", "#f28e2b", "#e15759"]
    fig, ax = plt.subplots(figsize=(6, 4)); base = np.zeros(len(rows))
    for j, (n, c) in enumerate(zip(nomes, paleta)):
        v = np.array([float(r[j + 1].replace(",", ".")) for r in rows]); ax.bar([r[0] for r in rows], v, bottom=base, label=n, color=c); base += v
    ax.set_ylabel("Custo anual (R$/ano)"); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.tight_layout(); fig.savefig(f"{out}/fig4_decomposicao.png", dpi=200); plt.close(fig)
    # 5 sensibilidade
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.6))
    for ax, var, xl in [(axs[0], "k", "Fator de vida da impressa, k"), (axs[1], "c_print", "Custo por tentativa, c_print (R$)")]:
        pts = [(float(str(r[1]).replace(",", ".")), float(r[3])) for r in e5 if r[0] == var and r[2] != "-"]
        ax.plot(*zip(*pts), "-o", color="#d95f02"); ax.axhline(0, color="k", lw=0.8)
        ax.set_xlabel(xl); ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc)
        if var == "c_print":
            eq = equilibrio(par); ax.axvline(eq, color="k", ls="--", lw=1)
            ax.text(eq, ax.get_ylim()[1], f" equilíbrio por hora de uso\n R$ {fmt(eq, 0)}", va="top", ha="left", fontsize=8)
            from matplotlib.ticker import NullFormatter
            ax.set_xscale("log"); ax.set_xticks([100, 300, 1000, 3000] if 100 in CPRINT_VALS else [150, 600, 1500, 3000]); ax.xaxis.set_minor_formatter(NullFormatter())
            ax.xaxis.set_major_formatter(vc)
    axs[0].set_ylabel("Economia vs. sem MA (R$/ano)")
    fig.tight_layout(); fig.savefig(f"{out}/fig5_sensibilidade.png", dpi=200); plt.close(fig)


# ---------- valorizacao (retorno do M3, item 3.3): so na versao da ficha ----------
def valorizacao(par, out, lim, rapido=False):
    """(a) economia na meta ao longo de L_rep, uma curva por preco da original; (b) selecao para as metas de 99,9, 99,95 e 99,99%."""
    global META
    meta0 = META
    taxa = par.h_orig * HORAS_ANO / par.c_orig
    Ls = (1000, 2000, 3000) if rapido else (1000, 1500, 2000, 2500, 3000)
    precos = (887, 1500, 2500)
    linhas = []
    for c in precos:
        for L in Ls:
            p = dataclasses.replace(par, L_rep=float(L), c_orig=float(c), h_orig=taxa * c / HORAS_ANO)
            sb = selecao_auto(p, ["sem_MA"], lim); sm = selecao_auto(p, ["reativa", "proativa"], lim)
            if sb is None or sm is None:
                print(f"  mapa c_orig={c} L_rep={L}: nenhuma politica atinge a meta na grade (ampliacao esgotada)", flush=True)
                continue
            eco, ic = diff_pareada(sb["r3"]["custo_total"], sm["r3"]["custo_total"])
            lamL = p.N * L / p.mttf_orig
            linhas.append([c, L, round(lamL, 2), pol_txt(sb["politica"]), round(float(sb["r3"]["custo_total"].mean())), pol_txt(sm["politica"]),
                           round(float(sm["r3"]["custo_total"].mean())), round(eco), round(ic), round(float(sm["r3"]["horas_paradas_ano"].mean()), 1)])
            print(f"  mapa c_orig={c} L_rep={L} (lambda*L={lamL:.2f}): semMA {linhas[-1][3]} MA {linhas[-1][5]} economia {eco:,.0f} +- {ic:,.0f}", flush=True)
    salvar_csv(f"{out}/V1_mapa_economia_x_Lrep.csv", ["c_orig", "L_rep", "lambda_L", "politica_semMA", "custo_semMA", "politica_MA", "custo_MA", "economia", "IC95", "horas_paradas_ano_MA"], linhas)
    # (b) metas
    lm = []
    for meta in (0.999, 0.9995, 0.9999):
        META = meta
        sel = {k: selecao_auto(par, [v], lim) for k, v in (("Sem MA", "sem_MA"), ("Reativa", "reativa"), ("Proativa", "proativa"))}
        if sel["Sem MA"] is None:
            print(f"  meta {meta}: sem MA nao atinge a meta na grade", flush=True); continue
        base = sel["Sem MA"]["r3"]
        sel = {k: v for k, v in sel.items() if v is not None}
        for k, s_ in sel.items():
            r = s_["r3"]; eco, ic = (0.0, 0.0) if k == "Sem MA" else diff_pareada(base["custo_total"], r["custo_total"])
            lm.append([f"{100*meta:.2f}".replace(".", ","), k, pol_txt(s_["politica"]), round(float(r["custo_total"].mean())), round(float(r["horas_paradas_ano"].mean()), 1), round(eco), round(ic)])
            print(f"  meta {meta}: {lm[-1]}", flush=True)
    META = meta0
    salvar_csv(f"{out}/V2_metas.csv", ["meta_pct", "estrategia", "politica", "custo", "horas_paradas_ano", "economia_vs_semMA", "IC95"], lm)
    return linhas, lm

def figuras_valorizacao(out, par, mapa):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    vc = FuncFormatter(lambda x, _: fmt(x, 0))
    fig, ax = plt.subplots(figsize=(6, 3.9))
    cores = {887: "#1f77b4", 1500: "#59a14f", 2500: "#d95f02"}
    for c in cores:
        pts = [(r[1], r[7]) for r in mapa if r[0] == c]
        ax.errorbar(*zip(*pts), yerr=[r[8] for r in mapa if r[0] == c], fmt="-o", ms=4, capsize=2, color=cores[c], label=f"R$ {fmt(c, 0)}")
    ax.axhline(0, color="k", lw=0.8)
    ax.plot([par.L_rep], [next(r[7] for r in mapa if r[0] == 887 and r[1] == par.L_rep)], "s", ms=9, mfc="none", mec="k", label="cenário provisório")
    ax.set_xlabel("Tempo de reposição, L_rep (h)"); ax.set_ylabel("Economia vs. sem MA (R$/ano)")
    ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, title="Preço da original", fontsize=8)
    fig.tight_layout(); fig.savefig(f"{out}/fig6_economia_x_Lrep.png", dpi=200); plt.close(fig)

def equilibrio(par):
    """Ponto de equilibrio por hora de uso: c_print* = k (c_orig + c_int) - c_int."""
    return par.k * (par.c_orig + par.c_int) - par.c_int


# =====================================================================================
# v2 (retorno ao Marco 4): comparacao por classe, tres estagios em tudo, zona de indiferenca.
# So vale para a versao "ficha"; o que gera saidas_provisorio/ (conferencia) nao muda.
# =====================================================================================
DELTA = 50.0                    # zona de indiferenca (R$/ano), Nelson et al. (2001); justificada no texto (3.5)
CLASSES = (("Reativa", "reativa"), ("Proativa", "proativa"))
SEM_VALIDADE = 1e12             # h; maior que o horizonte simulado, equivale a "sem validade"
SEMENTES = {"estagio1": 1001, "estagio2": 2002, "estagio3": 3003, "pareto": 3003}
MENOS = "−"

def _eq(d, ic):
    return "sim" if (abs(d) <= ic or abs(d) < DELTA) else "nao"

def por_classe(par, lim):
    return {n: selecao_auto(par, [k], lim) for n, k in CLASSES}

def resumo(sb, sel):
    """Por classe: politica, custo, horas, economia vs sem MA (pareada); diferenca proativa - reativa."""
    R = {}
    for n, _ in CLASSES:
        s_ = sel[n]; r = s_["r3"]
        eco, ic = diff_pareada(sb["r3"]["custo_total"], r["custo_total"])
        R[n] = dict(pol=pol_txt(s_["politica"]), custo=float(r["custo_total"].mean()), horas=float(r["horas_paradas_ano"].mean()),
                    eco=eco, ic=ic, eq0=_eq(eco, ic), r=r)
    dc, icc = diff_pareada(sel["Proativa"]["r3"]["custo_total"], sel["Reativa"]["r3"]["custo_total"])
    dh, ich = diff_pareada(sel["Proativa"]["r3"]["horas_paradas_ano"], sel["Reativa"]["r3"]["horas_paradas_ano"])
    eqv = _eq(dc, icc)
    R["dif"] = dict(dc=dc, icc=icc, dh=dh, ich=ich, equiv=eqv, melhor=("equivalentes" if eqv == "sim" else ("Reativa" if dc > 0 else "Proativa")))
    return R

def _cols_classes(R):
    return [R["Reativa"]["pol"], round(R["Reativa"]["custo"]), round(R["Reativa"]["horas"], 1), round(R["Reativa"]["eco"]), round(R["Reativa"]["ic"]),
            R["Proativa"]["pol"], round(R["Proativa"]["custo"]), round(R["Proativa"]["horas"], 1), round(R["Proativa"]["eco"]), round(R["Proativa"]["ic"]),
            round(R["dif"]["dc"]), round(R["dif"]["icc"]), round(R["dif"]["dh"], 1), round(R["dif"]["ich"], 1), R["dif"]["melhor"]]

CAB_CLASSES = ["pol_reativa", "custo_reativa", "horas_reativa", "economia_reativa", "IC_reativa",
               "pol_proativa", "custo_proativa", "horas_proativa", "economia_proativa", "IC_proativa",
               "dif_custo_pro_menos_rea", "IC_dif_custo", "dif_horas_pro_menos_rea", "IC_dif_horas", "melhor_ou_equivalentes"]

def E2v2(par, out, lim, sb):
    linhas = []
    for mttr in (0, 24, 72, 168, 336, 720):
        p = dataclasses.replace(par, mttr_imp=float(mttr))
        R = resumo(sb, por_classe(p, lim))
        linhas.append([mttr, round(A_imp(p), 3), round(Lef(p), 1)] + _cols_classes(R) + [round(A_imp(p), 4)])
        print(f"  E2 mttr={mttr} A={A_imp(p):.3f}: reativa {R['Reativa']['pol']} {R['Reativa']['eco']:,.0f}±{R['Reativa']['ic']:,.0f} | proativa {R['Proativa']['pol']} {R['Proativa']['eco']:,.0f}±{R['Proativa']['ic']:,.0f} | {R['dif']['melhor']}", flush=True)
    salvar_csv(f"{out}/E2_por_classe.csv", ["mttr_imp", "A_impressora", "E_Lef_h"] + CAB_CLASSES + ["A_exato"], linhas)
    return linhas

def _extra(par, pol):
    """Metricas de uso da impressa nas mesmas 1.000 replicas do estagio 3 (semente 3003)."""
    r = avaliar_lista(par, [pol], SEL["n3"], SEMENTES["estagio3"], completo=True)[0]
    return {k: float(r[k].mean()) for k in ("tentativas_ano", "impressas_inst_ano", "vencidas_ano", "P_medio", "fracao_com_impressa")} | {
        "intervencoes_ano": float((r["custo_intervencao"] / par.c_int).mean())}

def E4v2(par, out, lim, sb, sel):
    R = resumo(sb, sel)
    linhas, decomp, extra = [], [], []
    base = sb["r3"]
    linhas.append(["Sem MA", pol_txt(sb["politica"]), round(float(base["custo_total"].mean())), round(float(base["horas_paradas_ano"].mean()), 1), 0, 0, 0.0, "", ""])
    decomp.append(["Sem MA"] + [round(float(base[c].mean())) for c in COMPS])
    for n, _ in CLASSES:
        r = sel[n]["r3"]
        linhas.append([n, R[n]["pol"], round(R[n]["custo"]), round(R[n]["horas"], 1), round(R[n]["eco"]), round(R[n]["ic"]),
                       round(float(r["fracao_com_impressa"].mean()), 3), R[n]["eq0"], "grade ampliada" if sel[n]["lim"] != lim else ""])
        decomp.append([n] + [round(float(r[c].mean())) for c in COMPS])
        ex = _extra(par, sel[n]["politica"])
        extra.append([n, R[n]["pol"], round(ex["tentativas_ano"], 2), round(ex["impressas_inst_ano"], 2), round(ex["vencidas_ano"], 2),
                      round(ex["P_medio"], 2), round(ex["intervencoes_ano"], 2), round(ex["fracao_com_impressa"], 4)])
        print(f"  E4 {n}: {R[n]['pol']} custo={R[n]['custo']:,.0f} horas={R[n]['horas']:.1f} economia={R[n]['eco']:,.0f}±{R[n]['ic']:,.0f}", flush=True)
    salvar_csv(f"{out}/E4_comparacao_na_meta.csv", ["estrategia", "escolhida", "custo", "horas_paradas_ano", "economia_vs_semMA", "IC95", "fracao_com_impressa", "economia_equivalente_a_zero", "avisos"], linhas)
    salvar_csv(f"{out}/E4_decomposicao_custo.csv", ["estrategia"] + COMPS, decomp)
    dif = [["Reativa - Sem MA"] + [d - b for d, b in zip(decomp[1][1:], decomp[0][1:])],
           ["Proativa - Sem MA"] + [d - b for d, b in zip(decomp[2][1:], decomp[0][1:])],
           ["Proativa - Reativa"] + [d - b for d, b in zip(decomp[2][1:], decomp[1][1:])]]
    salvar_csv(f"{out}/E4_diferenca_decomposicao.csv", ["comparacao"] + COMPS, dif)
    D = R["dif"]
    salvar_csv(f"{out}/E4_diferenca_pareada_proativa_menos_reativa.csv", ["dif_custo", "IC95_custo", "dif_horas", "IC95_horas", "melhor_ou_equivalentes"],
               [[round(D["dc"]), round(D["icc"]), round(D["dh"], 1), round(D["ich"], 1), D["melhor"]]])
    salvar_csv(f"{out}/E4_metricas_impressa.csv", ["estrategia", "politica", "tentativas_ano", "impressas_instaladas_ano", "vencidas_ano", "P_medio_impressas_guardadas", "intervencoes_ano", "fracao_tempo_com_impressa"], extra)
    print(f"  E4 proativa - reativa: custo {D['dc']:,.0f} ± {D['icc']:,.0f}; horas {D['dh']:.1f} ± {D['ich']:.1f} -> {D['melhor']}", flush=True)
    return R, decomp, dif

def E3v2(par, out, lim, sb, sel_caso):
    """Politicas escolhidas com impressora perfeita; horas em cada impressora (400 replicas, semente 3003);
    e o custo do erro: perfeita avaliada na impressora do caso contra a escolhida com a impressora do caso (estagio 3)."""
    pp = dataclasses.replace(par, mtbf_imp=math.inf, mttr_imp=0.0, p_ok=1.0)
    perf = por_classe(pp, lim)
    cols = [pp] + [dataclasses.replace(par, mttr_imp=float(m)) for m in (72, 168, 336, 720)]
    As = [1.0] + [round(A_imp(c), 3) for c in cols[1:]]
    meta_h = (1 - META) * par.N * HORAS_ANO
    horas, erro = [], []
    for n, _ in CLASSES:
        pol = perf[n]["politica"]
        horas.append([n, pol_txt(pol)] + [round(float(avaliar_lista(c, [pol], 400, 3003)[0]["horas_paradas_ano"]), 1) for c in cols])
        rc = avaliar_lista(par, [pol], SEL["n3"], 3003, completo=True)[0]
        ro = sel_caso[n]["r3"]
        dc, ic = diff_pareada(rc["custo_total"], ro["custo_total"])
        dh, ih = diff_pareada(rc["horas_paradas_ano"], ro["horas_paradas_ano"])
        h_perf_caso = float(rc["horas_paradas_ano"].mean())
        erro.append([n, pol_txt(pol), round(float(rc["custo_total"].mean())), round(h_perf_caso, 1), "sim" if h_perf_caso <= meta_h else "nao",
                     pol_txt(sel_caso[n]["politica"]), round(float(ro["custo_total"].mean())), round(float(ro["horas_paradas_ano"].mean()), 1),
                     round(dc), round(ic), round(dh, 1), round(ih, 1)])
        print(f"  E3 {n}: perfeita {pol_txt(pol)} -> {h_perf_caso:.1f} h na impressora do caso (meta {meta_h:.1f} h); custo do erro {dc:,.0f} ± {ic:,.0f}", flush=True)
    salvar_csv(f"{out}/E3_custo_de_supor_perfeita.csv", ["estrategia", "politica_escolhida_com_perfeita"] + [f"A={fmt(a, 3)}" for a in As], horas)
    salvar_csv(f"{out}/E3_custo_do_erro.csv", ["estrategia", "pol_perfeita", "custo_na_impressora_do_caso", "horas_na_impressora_do_caso", "dentro_da_meta",
                                               "pol_escolhida_no_caso", "custo", "horas", "custo_do_erro", "IC95", "dif_horas", "IC95_horas"], erro)
    return horas, As, erro

def pareto_v2(par, out, lim, n, sel_todas):
    """Fronteira de Pareto com semente 3003 e 1.000 replicas; marca as tres politicas escolhidas (as mesmas replicas do estagio 3)."""
    dados = {}
    for k, key in [("Sem MA", "sem_MA"), ("Reativa", "reativa"), ("Proativa", "proativa")]:
        pols = grade(key, sel_todas[k]["lim"][key])
        rs = avaliar_lista(par, pols, n, 3003)
        dados[k] = pareto([dict(r, pol=pol_txt(p)) for p, r in zip(pols, rs)])
    linhas = [[k, r["pol"], round(r["custo_total"]), round(r["horas_paradas_ano"], 2), round(r["disponibilidade"], 5), "escolhida" if r["pol"] == pol_txt(sel_todas[k]["politica"]) else ""]
              for k, f in dados.items() for r in f]
    salvar_csv(f"{out}/E4_pareto.csv", ["estrategia", "politica", "custo", "horas_paradas_ano", "disponibilidade", "marca"], linhas)
    return dados

def E5v2(par, out, lim, sb):
    pontos = [("k", k, dataclasses.replace(par, k=k)) for k in (0.1, 0.3, 0.6, 1.0)]
    pontos += [("c_print", c, dataclasses.replace(par, c_print=float(c), h_print=par.h_print * c / par.c_print)) for c in (100, 150, 300, 600, 800, 1000, 1200, 1500, 3000)]
    pontos += [("shelf_life", v, dataclasses.replace(par, shelf_life=(SEM_VALIDADE if v == "sem validade" else float(v)))) for v in (4380, 8760, 17520, "sem validade")]
    linhas = []
    for var, val, p in pontos:
        sel = por_classe(p, lim)
        R = resumo(sb, sel)
        venc = [round(_extra(p, sel[n]["politica"])["vencidas_ano"], 2) if var == "shelf_life" else "" for n, _ in CLASSES]
        linhas.append([var, val] + _cols_classes(R) + venc)
        print(f"  E5 {var}={val}: reativa {R['Reativa']['pol']} {R['Reativa']['eco']:,.0f}±{R['Reativa']['ic']:,.0f} | proativa {R['Proativa']['pol']} {R['Proativa']['eco']:,.0f}±{R['Proativa']['ic']:,.0f} | {R['dif']['melhor']}", flush=True)
    salvar_csv(f"{out}/E5_sensibilidade.csv", ["variavel", "valor"] + CAB_CLASSES + ["vencidas_ano_reativa", "vencidas_ano_proativa"], linhas)
    return linhas

def figuras_v2(out, par, e2, e3, e4, e5, pareto_d, sel_todas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, NullFormatter
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    vc = FuncFormatter(lambda x, _: fmt(x, 0 if abs(x - round(x)) < 1e-9 else 1).replace("-", MENOS))
    meta_h = (1 - META) * par.N * HORAS_ANO
    cores = {"Sem MA": "#555555", "Reativa": "#1f77b4", "Proativa": "#d95f02"}
    mk = lambda t: t.replace("-", MENOS)
    # Fig 1: fronteira de Pareto
    fig, ax = plt.subplots(figsize=(6.2, 4))
    for k, f in pareto_d.items():
        ax.plot([r["horas_paradas_ano"] for r in f], [r["custo_total"] for r in f], "-o", ms=3, color=cores[k], label=k)
        e = sel_todas[k]; rr = e["r3"]
        ax.plot([float(rr["horas_paradas_ano"].mean())], [float(rr["custo_total"].mean())], "*", ms=13, mec="k", mfc=cores[k], zorder=5)
        ax.annotate(mk(pol_txt(e["politica"])), (float(rr["horas_paradas_ano"].mean()), float(rr["custo_total"].mean())), textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.axvline(meta_h, color="k", ls="--", lw=1); ax.text(meta_h, ax.get_ylim()[1], " meta", va="top", ha="left")
    ax.set_xscale("symlog", linthresh=1); ax.set_xlim(0, None); ax.set_xticks([0, 1, 10, 100, 1000])
    ax.set_xlabel("Horas-máquina paradas por ano (h/ano)"); ax.set_ylabel("Custo anual (R$/ano)")
    ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, loc="upper right")
    fig.tight_layout(); fig.savefig(f"{out}/fig1_pareto.png", dpi=200); plt.close(fig)
    # Fig 2: E2 por classe
    fig, ax = plt.subplots(figsize=(6, 3.9))
    A = [r[1] for r in e2]
    for n, c0, c1 in (("Reativa", 6, 7), ("Proativa", 11, 12)):
        ax.errorbar(A, [r[{"Reativa": 6, "Proativa": 11}[n]] for r in e2],
                    yerr=[r[{"Reativa": 7, "Proativa": 12}[n]] for r in e2], fmt="-o", ms=4, capsize=2, color=cores[n], label=n)
    ax.axvline(A_imp(par), color="k", ls="--", lw=1); ax.text(A_imp(par), ax.get_ylim()[1], " impressora do caso", va="top", ha="left", fontsize=8)
    ax.axhline(0, color="k", lw=0.8); ax.invert_xaxis()
    ax.set_xlabel("Disponibilidade da impressora"); ax.set_ylabel("Economia vs. sem MA (R$/ano)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x, 2))); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(f"{out}/fig2_E2_por_classe.png", dpi=200); plt.close(fig)
    # Fig 3: E3
    horas, As, erro = e3
    if erro is None: horas = []
    fig, ax = plt.subplots(figsize=(6, 3.9))
    for l in horas:
        ax.plot(As, l[2:], "-o", color=cores[l[0]], label=f"{l[0]} {mk(l[1])}")
    ax.axhline(meta_h, color="k", ls="--", lw=1); ax.text(As[0], meta_h, "meta ", va="bottom", ha="left", fontsize=9)
    ax.axvline(A_imp(par), color="k", ls=":", lw=1); ax.text(A_imp(par), 0.3, " impressora do caso", va="bottom", ha="left", fontsize=8, rotation=90)
    ax.set_yscale("symlog", linthresh=1); ax.set_ylim(0, None); ax.set_yticks([0, 1, 10, 100]); ax.invert_xaxis()
    ax.set_xlabel("Disponibilidade da impressora"); ax.set_ylabel("Horas-máquina paradas por ano (h/ano)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x, 2))); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, loc="upper right", fontsize=8)
    fig.tight_layout(); fig.savefig(f"{out}/fig3_E3_horas_x_impressora.png", dpi=200); plt.close(fig)
    # Fig 4: diferencas de custo por componente, em relacao a sem MA
    nomes = ["Compra", "Pedidos", "Posse\noriginais", "Posse\nimpressas", "Impressão", "Inter-\nvenção"]
    fig, ax = plt.subplots(figsize=(7.2, 3.9)); w = 0.38; x = np.arange(len(nomes))
    for i, (n, rowi) in enumerate((("Reativa", 0), ("Proativa", 1))):
        ax.bar(x + (i - 0.5) * w, e4[2][rowi][1:], w, color=cores[n], label=f"{n} − sem MA")
    ax.axhline(0, color="k", lw=0.8); ax.set_xticks(x); ax.set_xticklabels(nomes, fontsize=9)
    ax.set_ylabel("Diferença de custo em relação\nà sem MA (R$/ano)"); ax.yaxis.set_major_formatter(vc)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    fig.tight_layout(); fig.savefig(f"{out}/fig4_diferencas_por_componente.png", dpi=200); plt.close(fig)
    # Fig 5: E5, tres paineis
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.6), sharey=True)
    for ax, var, xl in ((axs[0], "k", "Fator de vida da impressa, k"), (axs[1], "c_print", "Custo por tentativa, c_print (R$)"), (axs[2], "shelf_life", "Validade da impressa (h)")):
        rows = [r for r in e5 if r[0] == var]
        xs = list(range(len(rows))) if var == "shelf_life" else [float(str(r[1]).replace(",", ".")) for r in rows]
        for n, ie, ii in (("Reativa", 5, 6), ("Proativa", 10, 11)):
            ax.errorbar(xs, [r[ie] for r in rows], yerr=[r[ii] for r in rows], fmt="-o", ms=4, capsize=2, color=cores[n], label=n)
        ax.axhline(0, color="k", lw=0.8); ax.set_xlabel(xl)
        if var == "c_print":
            eq_ = equilibrio(par); ax.axvline(eq_, color="k", ls="--", lw=1)
            ax.text(eq_, ax.get_ylim()[1], f" equilíbrio por\n hora de uso\n R$ {fmt(eq_, 0)}", va="top", ha="left", fontsize=8)
            ax.set_xscale("log"); ax.set_xticks([100, 300, 1000, 3000]); ax.xaxis.set_major_formatter(vc); ax.xaxis.set_minor_formatter(NullFormatter())
        elif var == "shelf_life":
            ax.set_xticks(xs); ax.set_xticklabels([fmt(float(r[1]), 0) if r[1] != "sem validade" else "sem\nvalidade" for r in rows], fontsize=8)
        else:
            ax.set_xticks([0.1, 0.3, 0.6, 1.0]); ax.xaxis.set_major_formatter(vc)
    axs[0].set_ylabel("Economia vs. sem MA (R$/ano)"); axs[0].yaxis.set_major_formatter(vc); axs[0].legend(frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(f"{out}/fig5_sensibilidade.png", dpi=200); plt.close(fig)

def valorizacao_v2(par, out, lim, rapido=False):
    """V1: economia em % do custo sem MA, com a classe escolhida (a mais barata das duas) no marcador; V2: metas de disponibilidade."""
    global META
    meta0 = META
    taxa = par.h_orig * HORAS_ANO / par.c_orig
    Ls = (1000, 2000, 3000) if rapido else (1000, 1500, 2000, 2500, 3000)
    precos = tuple(sorted(set([round(par.c_orig), 2500] + ([round(EXTRA["c_orig_fob"])] if EXTRA["c_orig_fob"] else []))) ) if EXTRA["c_orig_fob"] else (round(par.c_orig), 1500, 2500)
    mapa = []
    for c in precos:
        for L in Ls:
            p = dataclasses.replace(par, L_rep=float(L), c_orig=float(c), h_orig=taxa * c / HORAS_ANO)
            sb = selecao_auto(p, ["sem_MA"], lim); sel = por_classe(p, lim)
            if sb is None or any(v is None for v in sel.values()):
                print(f"  V1 c_orig={c} L_rep={L}: nenhuma politica atinge a meta na grade (so no modo rapido)", flush=True); continue
            R = resumo(sb, sel)
            melhor = min(("Reativa", "Proativa"), key=lambda n: R[n]["custo"])
            cb = float(sb["r3"]["custo_total"].mean())
            mapa.append([c, L, round(p.N * L / p.mttf_orig, 2), pol_txt(sb["politica"]), round(cb), R[melhor]["pol"], melhor, round(R[melhor]["custo"]),
                         round(R[melhor]["eco"]), round(R[melhor]["ic"]), round(100 * R[melhor]["eco"] / cb, 2), R["dif"]["melhor"]])
            print(f"  V1 c_orig={c} L_rep={L}: {melhor} {R[melhor]['pol']} economia {R[melhor]['eco']:,.0f}±{R[melhor]['ic']:,.0f} ({100*R[melhor]['eco']/cb:.2f}%) | {R['dif']['melhor']}", flush=True)
    salvar_csv(f"{out}/V1_mapa_economia_x_Lrep.csv", ["c_orig", "L_rep", "lambda_L", "politica_semMA", "custo_semMA", "politica_MA", "classe_MA", "custo_MA", "economia", "IC95", "economia_pct", "reativa_vs_proativa"], mapa)
    lm = []
    for meta in (0.999, 0.9995, 0.9999):
        META = meta
        sb = selecao_auto(par, ["sem_MA"], lim); sel = por_classe(par, lim)
        if sb is None or any(v is None for v in sel.values()):
            print(f"  V2 meta {meta}: nenhuma politica atinge a meta na grade (so no modo rapido)", flush=True); continue
        R = resumo(sb, sel)
        lm.append([f"{100*meta:.2f}".replace(".", ","), "Sem MA", pol_txt(sb["politica"]), round(float(sb["r3"]["custo_total"].mean())), round(float(sb["r3"]["horas_paradas_ano"].mean()), 1), 0, 0, ""])
        for n, _ in CLASSES:
            lm.append([f"{100*meta:.2f}".replace(".", ","), n, R[n]["pol"], round(R[n]["custo"]), round(R[n]["horas"], 1), round(R[n]["eco"]), round(R[n]["ic"]), R["dif"]["melhor"] if n == "Proativa" else ""])
        print(f"  V2 meta {meta}: {R['dif']['melhor']}", flush=True)
    META = meta0
    salvar_csv(f"{out}/V2_metas.csv", ["meta_pct", "estrategia", "politica", "custo", "horas_paradas_ano", "economia_vs_semMA", "IC95", "reativa_vs_proativa"], lm)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    vc = FuncFormatter(lambda x, _: fmt(x, 0))
    fig, ax = plt.subplots(figsize=(6.2, 4)); cor = {c: ["#1f77b4", "#59a14f", "#d95f02", "#9467bd"][i % 4] for i, c in enumerate(precos)}
    for c in precos:
        pts = [r for r in mapa if r[0] == c]
        ax.plot([r[1] for r in pts], [r[10] for r in pts], "-", color=cor[c], label=f"R$ {fmt(c, 0)}")
        for r in pts:
            ax.errorbar(r[1], r[10], yerr=100 * r[9] / r[4], fmt="o" if r[6] == "Reativa" else "^", ms=6, capsize=2, color=cor[c])
    ax.plot([], [], "ok", label="reativa"); ax.plot([], [], "^k", label="proativa")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xlabel(r"Tempo de reposição, $L_{\mathrm{rep}}$ (h)"); ax.set_ylabel("Economia vs. sem MA (% do custo)")
    ax.xaxis.set_major_formatter(vc); ax.legend(frameon=False, title="Preço da original", fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(f"{out}/fig6_economia_x_Lrep.png", dpi=200); plt.close(fig)
    return mapa, lm

def ambiente(out):
    import platform
    txt = f"estudos.py v2 | Python {platform.python_version()} | numpy {np.__version__} | {platform.system()} {platform.machine()}\nsementes: estagio 1 = {SEMENTES['estagio1']}, estagio 2 = {SEMENTES['estagio2']}, estagio 3 = {SEMENTES['estagio3']}, Pareto = {SEMENTES['pareto']}\nzona de indiferenca delta = R$ {DELTA:.0f}/ano\n"
    open(f"{out}/ambiente.txt", "w", encoding="utf-8").write(txt); print(txt)

def main_v2(par, lim, out, rapido):
    ambiente(out)
    sb = selecao_auto(par, ["sem_MA"], lim)
    print("Sem MA:", pol_txt(sb["politica"]), f"{sb['r3']['custo_total'].mean():,.0f}", flush=True)
    sel = por_classe(par, lim)
    sel_todas = {"Sem MA": sb, "Reativa": sel["Reativa"], "Proativa": sel["Proativa"]}
    print("E4"); R, decomp, dif = E4v2(par, out, lim, sb, sel)
    print("E3"); e3 = E3v2(par, out, lim, sb, sel)
    print("E2"); e2 = E2v2(par, out, lim, sb)
    print("E5"); e5 = E5v2(par, out, lim, sb)
    print("Pareto"); pd_ = pareto_v2(par, out, lim, 100 if rapido else SEL["n3"], sel_todas)
    figuras_v2(out, par, e2, e3, (R, decomp, dif), e5, pd_, sel_todas)
    print("Valorizacao"); valorizacao_v2(par, out, lim, rapido)


# =====================================================================================
# v2.1 (retorno de 29/11): E3 em tres linhas, equivalentes, E5 complementar, curva de c_orig, figuras.
# =====================================================================================
EXTRA = {"c_orig_fob": None, "c_orig_curva": (887, 1200, 1500, 2000, 2500)}
VERSAO = "v2.1"

def _medias(r):
    return {k: float(np.mean(v)) for k, v in r.items()}

def E3v21(par, out, lim, sb, sel_caso):
    """Tres linhas por classe, 1.000 replicas (semente 3003) em todas as colunas.
    projetada = politica escolhida com impressora perfeita (A = 1, p_ok = 1), avaliada nela;
    erro = a mesma politica avaliada na impressora do caso; correta = escolhida para a impressora do caso."""
    pp = dataclasses.replace(par, mtbf_imp=math.inf, mttr_imp=0.0, p_ok=1.0)
    perf = por_classe(pp, lim)
    base = sb["r3"]
    meta_h = (1 - META) * par.N * HORAS_ANO
    linhas, conf, hv, corr = [], [], {}, {}
    for n, _ in CLASSES:
        pol = perf[n]["politica"]
        r_proj = perf[n]["r3"]
        r_err = avaliar_lista(par, [pol], SEL["n3"], 3003, completo=True)[0]
        r_cor = sel_caso[n]["r3"]
        for nome, p_, av, r in (("projetada", pol, "perfeita", r_proj), ("erro", pol, "caso", r_err), ("correta", sel_caso[n]["politica"], "caso", r_cor)):
            eco, ic = diff_pareada(base["custo_total"], r["custo_total"])
            h = float(r["horas_paradas_ano"].mean())
            linhas.append([n, nome, pol_txt(p_), av, round(float(r["custo_total"].mean())), round(h, 1), "sim" if h <= meta_h else "nao", round(eco), round(ic)])
        pc, ipc = diff_pareada(r_cor["custo_total"], r_proj["custo_total"])      # preco da confiabilidade
        ec, iec = diff_pareada(r_cor["custo_total"], r_err["custo_total"])       # efeito da correcao no custo
        eh, ieh = diff_pareada(r_err["horas_paradas_ano"], r_cor["horas_paradas_ano"])
        conf.append([n, round(pc), round(ipc), round(ec), round(iec), round(eh, 1), round(ieh, 1)])
        print(f"  E3 {n}: projetada {pol_txt(pol)} | preco da confiabilidade {pc:,.0f} ± {ipc:,.0f} | correcao custa {ec:,.0f} ± {iec:,.0f} e tira {eh:.1f} ± {ieh:.1f} h", flush=True)
        # horas x disponibilidade da impressora, tres politicas, 1.000 replicas
    pols3 = [("Reativa, projetada com impressora perfeita", perf["Reativa"]["politica"], "Reativa"),
             ("Reativa, corrigida para a impressora do caso", sel_caso["Reativa"]["politica"], "Reativa"),
             ("Proativa", perf["Proativa"]["politica"], "Proativa")]
    cols = [pp] + [dataclasses.replace(par, mttr_imp=float(m)) for m in (72, 168, 336, 720)]
    As = [1.0] + [round(A_imp(c), 3) for c in cols[1:]]
    horas = []
    for nome, pol, cl in pols3:
        horas.append([nome, pol_txt(pol)] + [round(float(avaliar_lista(c, [pol], SEL["n3"], 3003)[0]["horas_paradas_ano"]), 1) for c in cols])
    salvar_csv(f"{out}/E3_tres_linhas.csv", ["classe", "linha", "politica", "avaliada_com", "custo", "horas_paradas_ano", "dentro_da_meta", "economia_vs_semMA", "IC95"], linhas)
    salvar_csv(f"{out}/E3_preco_da_confiabilidade.csv", ["classe", "preco_da_confiabilidade", "IC95", "custo_da_correcao", "IC95_correcao", "horas_evitadas_pela_correcao", "IC95_horas"], conf)
    salvar_csv(f"{out}/E3_horas_x_impressora.csv", ["politica", "escolha"] + [f"A={fmt(a, 3)}" for a in As], horas)
    return horas, As, linhas, conf

def grade_completa(par, out, lim, sel_todas, n):
    """Avalia TODA a grade de cada estrategia (semente 3003, n replicas) uma vez: serve ao Pareto e ao conjunto de equivalentes."""
    dados, eqs, resumo_eq = {}, [], []
    for k, key in [("Sem MA", "sem_MA"), ("Reativa", "reativa"), ("Proativa", "proativa")]:
        pols = grade(key, sel_todas[k]["lim"][key])
        rs_ = avaliar_lista(par, pols, n, 3003, completo=True)
        dados[k] = pareto([dict(_medias(r), pol=pol_txt(p)) for p, r in zip(pols, rs_)])
        esc = pol_txt(sel_todas[k]["politica"])
        ie = next((i for i, p in enumerate(pols) if pol_txt(p) == esc), None)
        if ie is None:
            continue
        r0 = rs_[ie]
        neq, melhor = 0, 0.0
        for p, r in zip(pols, rs_):
            if float(r["disponibilidade"].mean()) < META:
                continue
            d_, ic_ = diff_pareada(r0["custo_total"], r["custo_total"])      # >0: a outra e mais barata
            eq = abs(d_) < DELTA or abs(d_) < ic_
            if eq and pol_txt(p) != esc:
                neq += 1
            melhor = max(melhor, d_) if float(r["horas_paradas_ano"].mean()) <= (1 - META) * par.N * HORAS_ANO else melhor
            if eq:
                eqs.append([k, esc, pol_txt(p), round(float(r["custo_total"].mean())), round(float(r["horas_paradas_ano"].mean()), 1), round(-d_ if d_ else 0.0, 1), round(ic_, 1), "escolhida" if pol_txt(p) == esc else "equivalente"])
        resumo_eq.append([k, esc, neq, round(melhor, 1)])
        print(f"  Equivalentes {k}: {neq} politicas na meta equivalentes a {esc}; erro de escolha maximo R$ {melhor:,.0f}/ano", flush=True)
    linhas = [[k, r["pol"], round(r["custo_total"]), round(r["horas_paradas_ano"], 2), round(r["disponibilidade"], 5), "escolhida" if r["pol"] == pol_txt(sel_todas[k]["politica"]) else ""]
              for k, f in dados.items() for r in f]
    salvar_csv(f"{out}/E4_pareto.csv", ["estrategia", "politica", "custo", "horas_paradas_ano", "disponibilidade", "marca"], linhas)
    salvar_csv(f"{out}/E4_equivalentes.csv", ["estrategia", "escolhida", "politica_equivalente", "custo", "horas_paradas_ano", "dif_custo_outra_menos_escolhida", "IC95", "marca"], eqs)
    salvar_csv(f"{out}/E4_erro_de_escolha.csv", ["estrategia", "escolhida", "n_equivalentes", "erro_de_escolha_maximo_R$_ano"], resumo_eq)
    return dados

def E5compl(par, out, lim):
    """Parametros que ficam como hipotese: extremos da faixa; a selecao da sem MA e refeita em cada ponto."""
    taxa = par.h_orig * HORAS_ANO / par.c_orig
    pts = [("K", v, dataclasses.replace(par, K=float(v))) for v in (500, 3000)]
    pts += [("c_int", v, dataclasses.replace(par, c_int=float(v))) for v in (200, 800)]
    pts += [("h_orig_pct", v, dataclasses.replace(par, h_orig=v / 100 * par.c_orig / HORAS_ANO)) for v in (15, 30)]
    pts += [("p_ok", v, dataclasses.replace(par, p_ok=v)) for v in (0.75, 0.95)]
    linhas = []
    for var, val, p in pts:
        sb = selecao_auto(p, ["sem_MA"], lim); sel = por_classe(p, lim)
        if sb is None or any(v is None for v in sel.values()):
            print(f"  E5c {var}={val}: sem politica na meta (modo rapido)", flush=True); continue
        R = resumo(sb, sel)
        linhas.append([var, val, pol_txt(sb["politica"]), round(float(sb["r3"]["custo_total"].mean()))] + _cols_classes(R))
        print(f"  E5c {var}={val}: sem MA {pol_txt(sb['politica'])} | reativa {R['Reativa']['pol']} {R['Reativa']['eco']:,.0f}±{R['Reativa']['ic']:,.0f} | proativa {R['Proativa']['pol']} {R['Proativa']['eco']:,.0f}±{R['Proativa']['ic']:,.0f} | {R['dif']['melhor']}", flush=True)
    salvar_csv(f"{out}/E5_complementar.csv", ["variavel", "valor", "pol_semMA", "custo_semMA"] + CAB_CLASSES, linhas)
    return linhas

def curva_corig(par, out, lim, rapido=False):
    """Economia na meta das duas classes em funcao do preco da original (L_rep do caso)."""
    taxa = par.h_orig * HORAS_ANO / par.c_orig
    precos = sorted(set([float(x) for x in EXTRA["c_orig_curva"]] + [float(par.c_orig)] + ([float(EXTRA["c_orig_fob"])] if EXTRA["c_orig_fob"] else [])))
    if rapido: precos = precos[:3]
    linhas = []
    for c in precos:
        p = dataclasses.replace(par, c_orig=c, h_orig=taxa * c / HORAS_ANO)
        sb = selecao_auto(p, ["sem_MA"], lim); sel = por_classe(p, lim)
        if sb is None or any(v is None for v in sel.values()):
            continue
        R = resumo(sb, sel)
        linhas.append([round(c), pol_txt(sb["politica"]), round(float(sb["r3"]["custo_total"].mean()))] + _cols_classes(R))
        print(f"  c_orig={c:,.0f}: reativa {R['Reativa']['pol']} {R['Reativa']['eco']:,.0f}±{R['Reativa']['ic']:,.0f} ({R['Reativa']['horas']:.1f} h) | proativa {R['Proativa']['pol']} {R['Proativa']['eco']:,.0f}±{R['Proativa']['ic']:,.0f} ({R['Proativa']['horas']:.1f} h) | {R['dif']['melhor']}", flush=True)
    salvar_csv(f"{out}/V3_economia_x_corig.csv", ["c_orig", "pol_semMA", "custo_semMA"] + CAB_CLASSES, linhas)
    return linhas

def figuras_v21(out, par, e3, e4, e5, pareto_d, sel_todas, v3):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, NullFormatter
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    vc = FuncFormatter(lambda x, _: fmt(x, 0 if abs(x - round(x)) < 1e-9 else 1).replace("-", MENOS))
    meta_h = (1 - META) * par.N * HORAS_ANO
    cores = {"Sem MA": "#555555", "Reativa": "#1f77b4", "Proativa": "#d95f02"}
    mk = lambda t: t.replace("-", MENOS)
    # Pareto
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    desl = {"Sem MA": (8, 8), "Reativa": (8, -16), "Proativa": (-52, 12)}
    for k, f in pareto_d.items():
        ax.plot([r["horas_paradas_ano"] for r in f], [r["custo_total"] for r in f], "-o", ms=3, color=cores[k], label=k)
        e = sel_todas[k]; rr = e["r3"]
        x, y = float(rr["horas_paradas_ano"].mean()), float(rr["custo_total"].mean())
        ax.plot([x], [y], "*", ms=13, mec="k", mfc=cores[k], zorder=5)
        ax.annotate(mk(pol_txt(e["politica"])), (x, y), textcoords="offset points", xytext=desl[k], fontsize=8, bbox=dict(fc="white", ec="none", pad=0.5))
    ax.axvline(meta_h, color="k", ls="--", lw=1); ax.text(meta_h, ax.get_ylim()[1], f" meta ({fmt(meta_h, 1)} h)", va="top", ha="left", fontsize=9)
    ax.set_xscale("symlog", linthresh=1); ax.set_xlim(0, None); ax.set_xticks([0, 1, 10, 100, 1000])
    ax.set_xlabel("Horas-máquina paradas por ano (h/ano)"); ax.set_ylabel("Custo anual (R$/ano)")
    ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, loc="upper right")
    fig.tight_layout(); fig.savefig(f"{out}/fig1_pareto.png", dpi=200); plt.close(fig)
    # E3: tres politicas
    horas, As, _, _ = e3
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    est = [("#1f77b4", "--"), ("#1f77b4", "-"), ("#d95f02", "-")]
    for l, (c, ls) in zip(horas, est):
        ax.plot(As, l[2:], ls, marker="o", color=c, label=f"{l[0]} {mk(l[1])}")
    ax.axhline(meta_h, color="k", ls=":", lw=1); ax.text(0.42, meta_h * 1.15, f"meta ({fmt(meta_h, 1)} h)", fontsize=9, ha="left", va="bottom")
    ax.axvline(A_imp(par), color="gray", ls="--", lw=0.8); ax.text(A_imp(par) - 0.005, 150, "impressora do caso", rotation=90, fontsize=8, ha="right", va="center", color="gray")
    ax.set_yscale("symlog", linthresh=1); ax.set_ylim(0, 400); ax.set_yticks([0, 1, 10, 100]); ax.invert_xaxis()
    ax.set_xlabel("Disponibilidade da impressora, $A$"); ax.set_ylabel("Horas-máquina paradas por ano (h/ano)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x, 2))); ax.yaxis.set_major_formatter(vc)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=8, ncol=1)
    fig.tight_layout(); fig.savefig(f"{out}/fig3_E3_tres_politicas.png", dpi=200); plt.close(fig)
    # diferencas por componente + total
    nomes = ["Compra", "Pedidos", "Posse\noriginais", "Posse\nimpressas", "Impressão", "Interven-\nção", "Total"]
    fig, ax = plt.subplots(figsize=(7.8, 4.0)); w = 0.38; x = np.arange(len(nomes))
    for i, (n, rowi) in enumerate((("Reativa", 0), ("Proativa", 1))):
        vals = list(e4[2][rowi][1:]); vals.append(sum(vals))
        ax.bar(x + (i - 0.5) * w, vals, w, color=cores[n], label=f"{n} {MENOS} sem MA")
    ax.axhline(0, color="k", lw=0.8); ax.set_xticks(x); ax.set_xticklabels(nomes, fontsize=7.5)
    ax.set_ylabel("Diferença de custo\nvs. sem MA (R$/ano)"); ax.yaxis.set_major_formatter(vc)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=9)
    fig.tight_layout(); fig.savefig(f"{out}/fig4_diferencas_por_componente.png", dpi=200); plt.close(fig)
    # E5, tres paineis com notacao matematica
    fig, axs = plt.subplots(1, 3, figsize=(10.6, 3.7), sharey=True)
    for ax, var, xl in ((axs[0], "k", r"Fator de vida da impressa, $k$"), (axs[1], "c_print", r"Custo por tentativa, $c_{\mathrm{print}}$ (R\$)"), (axs[2], "shelf_life", r"Validade da impressa, $\tau$ (h)")):
        rows = [r for r in e5 if r[0] == var]
        xs = list(range(len(rows))) if var == "shelf_life" else [float(str(r[1]).replace(",", ".")) for r in rows]
        for n, ie, ii in (("Reativa", 5, 6), ("Proativa", 10, 11)):
            ax.errorbar(xs, [r[ie] for r in rows], yerr=[r[ii] for r in rows], fmt="-o", ms=4, capsize=2, color=cores[n], label=n)
        ax.axhline(0, color="k", lw=0.8); ax.set_xlabel(xl)
        if var == "c_print":
            eq_ = equilibrio(par); ax.axvline(eq_, color="k", ls="--", lw=1)
            ax.text(eq_ * 1.05, ax.get_ylim()[1], f"equilíbrio por\nhora de uso\nR$ {fmt(eq_, 0)}", va="top", ha="left", fontsize=8)
            ax.set_xscale("log"); ax.set_xticks([100, 300, 1000, 3000]); ax.xaxis.set_major_formatter(vc); ax.xaxis.set_minor_formatter(NullFormatter())
        elif var == "shelf_life":
            ax.set_xticks(xs); ax.set_xticklabels([fmt(float(r[1]), 0) if r[1] != "sem validade" else "sem\nvalidade" for r in rows], fontsize=8)
        else:
            ax.set_xticks([0.1, 0.3, 0.6, 1.0]); ax.xaxis.set_major_formatter(vc)
    axs[0].set_ylabel("Economia vs. sem MA (R$/ano)"); axs[0].yaxis.set_major_formatter(vc); axs[0].legend(frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(f"{out}/fig5_sensibilidade.png", dpi=200); plt.close(fig)
    # curva de c_orig
    if v3:
        fig, ax = plt.subplots(figsize=(6.2, 4.0))
        xs = [r[0] for r in v3]
        for n, ie, ii in (("Reativa", 6, 7), ("Proativa", 11, 12)):
            ax.errorbar(xs, [r[ie] for r in v3], yerr=[r[ii] for r in v3], fmt="-o", ms=4, capsize=2, color=cores[n], label=n)
        ax.axhline(0, color="k", lw=0.8)
        fob = EXTRA["c_orig_fob"] or par.c_orig
        ax.axvline(fob, color="gray", ls="--", lw=0.9); ax.text(fob, ax.get_ylim()[1], " FOB", va="top", ha="left", fontsize=8, color="gray")
        if EXTRA["c_orig_fob"] and abs(par.c_orig - fob) > 1:
            ax.axvline(par.c_orig, color="k", ls="--", lw=0.9); ax.text(par.c_orig, ax.get_ylim()[1], " internado", va="top", ha="left", fontsize=8)
        ax.set_xlabel(r"Preço da original, $c_{\mathrm{orig}}$ (R\$)"); ax.set_ylabel("Economia vs. sem MA (R$/ano)")
        ax.xaxis.set_major_formatter(vc); ax.yaxis.set_major_formatter(vc); ax.legend(frameon=False, loc="upper left")
        fig.tight_layout(); fig.savefig(f"{out}/fig7_economia_x_corig.png", dpi=200); plt.close(fig)

def figura_v1(out, par, mapa):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    vc = FuncFormatter(lambda x, _: fmt(x, 0))
    precos = sorted(set(r[0] for r in mapa)); pal = ["#1f77b4", "#59a14f", "#d95f02", "#9467bd"]
    cor = {c: pal[i % 4] for i, c in enumerate(precos)}
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for c in precos:
        pts = [r for r in mapa if r[0] == c]
        ax.plot([r[1] for r in pts], [r[10] for r in pts], "-", color=cor[c], label=f"R$ {fmt(c, 0)}")
        for r in pts:
            ax.errorbar(r[1], r[10], yerr=100 * r[9] / r[4], fmt="o" if r[6] == "Reativa" else "^", ms=6, capsize=2, color=cor[c])
    ax.plot([], [], "ok", label="reativa"); ax.plot([], [], "^k", label="proativa")
    ax.axvline(par.L_rep, color="gray", ls="--", lw=0.8); ax.text(par.L_rep, ax.get_ylim()[1], " caso", va="top", ha="left", fontsize=8, color="gray")
    ax.axhline(0, color="k", lw=0.8); ax.set_xticks(sorted(set(r[1] for r in mapa)))
    ax.set_xlabel(r"Tempo de reposição, $L_{\mathrm{rep}}$ (h)"); ax.set_ylabel("Economia vs. sem MA (% do custo)")
    ax.xaxis.set_major_formatter(vc); ax.legend(frameon=False, title="Preço da original", fontsize=8, loc="upper left")
    sec = ax.secondary_xaxis("top", functions=(lambda L: par.N * np.asarray(L) / par.mttf_orig, lambda l: np.asarray(l) * par.mttf_orig / par.N))
    sec.set_xlabel(r"Demanda no prazo, $\lambda L$"); sec.set_xticks([1, 1.5, 2, 2.5, 3]); sec.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x, 1)))
    sec.spines["top"].set_visible(True)
    fig.tight_layout(); fig.savefig(f"{out}/fig6_economia_x_Lrep.png", dpi=200); plt.close(fig)

def main_v21(par, lim, out, rapido):
    ambiente(out)
    sb = selecao_auto(par, ["sem_MA"], lim)
    print("Sem MA:", pol_txt(sb["politica"]), f"{sb['r3']['custo_total'].mean():,.0f}", flush=True)
    sel = por_classe(par, lim)
    sel_todas = {"Sem MA": sb, "Reativa": sel["Reativa"], "Proativa": sel["Proativa"]}
    print("E4"); R, decomp, dif = E4v2(par, out, lim, sb, sel)
    print("E3"); e3 = E3v21(par, out, lim, sb, sel)
    print("E2"); e2 = E2v2(par, out, lim, sb)
    print("E5"); e5 = E5v2(par, out, lim, sb)
    print("E5 complementar"); E5compl(par, out, lim)
    print("Pareto e equivalentes"); pd_ = grade_completa(par, out, lim, sel_todas, 100 if rapido else SEL["n3"])
    print("Curva de c_orig"); v3 = curva_corig(par, out, lim, rapido)
    figuras_v2(out, par, e2, (e3[0], e3[1], None), (R, decomp, dif), e5, pd_, sel_todas)   # gera as figuras v2 (sobrescritas abaixo)
    figuras_v21(out, par, e3, (R, decomp, dif), e5, pd_, sel_todas, v3)
    print("Valorizacao"); mapa, _ = valorizacao_v2(par, out, lim, rapido)
    figura_v1(out, par, mapa)
    for f in ("fig2_E2_por_classe.png",):
        pass
    for f in ("E3_custo_de_supor_perfeita.csv", "E3_custo_do_erro.csv", "fig3_E3_horas_x_impressora.png"):
        try: os.remove(f"{out}/{f}")
        except OSError: pass

# ---------- parametros ----------
def carregar(versao):
    base = dataclasses.replace(Parametros(), mtbf_imp=500.0, mttr_imp=72.0, p_ok=0.85)
    lim = LIM_PROV
    global META
    if versao == "ficha":
        d = json.load(open("ficha_parametros.json", encoding="utf-8"))
        p = dict(d["parametros"])
        p["h_orig"] = d["h_orig_taxa"] * p["c_orig"] / HORAS_ANO
        p["h_print"] = d["h_print_taxa"] * p["c_print"] / HORAS_ANO
        base = dataclasses.replace(base, **p)
        lim = d["grade"]
        META = d["meta_disponibilidade"]
        global CPRINT_VALS
        CPRINT_VALS = (100, 150, 300, 600, 1500, 3000)
        if d.get("c_orig_fob"): EXTRA["c_orig_fob"] = d["c_orig_fob"]
        if d.get("c_orig_curva"): EXTRA["c_orig_curva"] = tuple(d["c_orig_curva"])
    return base, lim

def main(versao, rapido=False):
    global SEL
    out = f"saidas_{versao}" + ("_rapido" if rapido else ""); os.makedirs(out, exist_ok=True)
    par, lim = carregar(versao)
    if rapido:      # so para testar o script: poucas replicas e grade menor; NAO usar os numeros
        SEL = {"n1": 10, "n2": 40, "n3": 100}
        lim = {k: {"s_max": 4, "S_max": 10} for k in lim}
    print(f"Versao: {versao}{' (rapido)' if rapido else ''} | meta {META} | parametros: {par}")
    t0 = time.time()
    if versao == "ficha":
        main_v21(par, lim, out, rapido)
        print(f"Concluido em {time.time()-t0:.0f} s. Saidas em {out}/")
        return
    print("E2"); e2 = E2(par, out, lim)
    print("E3"); e3 = E3(par, out, lim)
    print("E4"); e4 = E4(par, out, lim)
    print("Pareto"); pd_ = pareto_dados(par, out, lim, 20 if rapido else 100)
    print("E5"); e5 = E5(par, out, lim)
    if versao == "provisorio" and not rapido:
        print("E5 (conferencia, estagio 1)"); E5_conferencia(par, out, lim)
    figuras(out, par, par, par, par, par, pd_, e3, e4, e5)
    if versao == "ficha":
        print("Valorizacao"); mapa, _ = valorizacao(par, out, lim, rapido); figuras_valorizacao(out, par, mapa)
    print(f"Concluido em {time.time()-t0:.0f} s. Saidas em {out}/")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else "provisorio", rapido="--rapido" in sys.argv)
