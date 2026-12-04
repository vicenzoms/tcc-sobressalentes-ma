"""Partes C e D do documento de 02/12/2026: horas paradas evitadas (em horas e em valor) e escala para uma carteira de itens.
Tudo sai dos CSVs ja existentes (sem simulacao nova): E4_pareto.csv (1.000 replicas por politica, semente 3003), E4_comparacao_na_meta.csv,
V2_metas.csv, E4_metricas_impressa.csv, E3_tres_linhas.csv e ficha_parametros.json.
Uso: python extra_C_D.py  -> saidas_ficha/C_horas_em_valor_escolha.csv (so a escolha, sem IC; a tabela com IC vem de extra_C_ic.py), C_D_resumo.txt, D_escala.csv"""
import csv, json, math
D = "saidas_ficha/"
def le(nome):
    with open(D + nome, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))
num = lambda s: float(str(s).replace(",", "."))
fmt = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
ficha = json.load(open("ficha_parametros.json", encoding="utf-8")); P = ficha["parametros"]
out = []
# ---------------- Parte C ----------------
comp = {r["estrategia"]: r for r in le("E4_comparacao_na_meta.csv")}
h_sem, h_pro, h_rea = num(comp["Sem MA"]["horas_paradas_ano"]), num(comp["Proativa"]["horas_paradas_ano"]), num(comp["Reativa"]["horas_paradas_ano"])
out.append(f"Horas paradas por ano na meta de 99,95%: sem MA {fmt(h_sem,1)}; reativa {fmt(h_rea,1)}; proativa {fmt(h_pro,1)}.")
out.append(f"Proativa: {fmt(h_sem-h_pro,1)} h a menos por ano ({fmt(100*(h_sem-h_pro)/h_sem,0)}%); reativa: {fmt(h_sem-h_rea,1)} h a menos.")
meta_h = (1 - ficha["meta_disponibilidade"]) * P["N"] * 8760
v2 = {(r["meta_pct"], r["estrategia"]): r for r in le("V2_metas.csv")}
h9999 = (1 - 0.9999) * P["N"] * 8760
sem9999, pro9999 = v2[("99,99", "Sem MA")], v2[("99,99", "Proativa")]
out.append(f"Mesmo servico: meta de 99,99% = {fmt(h9999,1)} h. Sem MA {sem9999['politica']}: R$ {fmt(num(sem9999['custo']))}/ano e {fmt(num(sem9999['horas_paradas_ano']),1)} h; proativa {pro9999['politica']}: R$ {fmt(num(pro9999['custo']))}/ano e {fmt(num(pro9999['horas_paradas_ano']),1)} h (a proativa do caso, na meta de 99,95%, tem {fmt(h_pro,1)} h, abaixo de {fmt(h9999,1)} h, a R$ {fmt(num(comp['Proativa']['custo']))}). A sem MA custa R$ {fmt(num(sem9999['custo'])-num(comp['Proativa']['custo']))} a mais por ano que a proativa do caso para entregar horas parecidas.")
# valor da hora parada: parcela de parada em c_int
mao = 73.0; parada = P["c_int"] - mao; h_troca = 3.0
v_ref = round(parada / h_troca)
out.append(f"Valor de referencia da hora parada: R$ {fmt(parada)} (c_int {fmt(P['c_int'])} - mao de obra {fmt(mao)}) / {fmt(h_troca)} h = R$ {fmt(parada/h_troca,1)}/h, arredondado a R$ {v_ref}/h (derivado do c_int declarado, nao e medida independente).")
par = {}
for r in le("E4_pareto.csv"):
    par.setdefault(r["estrategia"], []).append((r["politica"], num(r["custo"]), num(r["horas_paradas_ano"])))
VS = (0, v_ref, 250, 500, 1000)
linhas = []; curvas = {"Reativa": [], "Proativa": []}
for v in VS:
    esc = {k: min(par[k], key=lambda t: t[1] + v * t[2]) for k in par}
    ref = esc["Sem MA"]; Cref = ref[1] + v * ref[2]
    for cl in ("Reativa", "Proativa"):
        p = esc[cl]; eco = Cref - (p[1] + v * p[2])
        linhas.append([v, "Sem MA", ref[0], round(ref[1]), round(ref[2], 1), "", ""])
        linhas.append([v, cl, p[0], round(p[1]), round(p[2], 1), round(eco), round(ref[2] - p[2], 1)])
        curvas[cl].append((v, eco))
    out.append(f"v = R$ {v}/h: sem MA {ref[0]} ({fmt(ref[2],1)} h); reativa {esc['Reativa'][0]} ({fmt(esc['Reativa'][2],1)} h), economia R$ {fmt(curvas['Reativa'][-1][1])}; proativa {esc['Proativa'][0]} ({fmt(esc['Proativa'][2],1)} h), economia R$ {fmt(curvas['Proativa'][-1][1])}")
# deduplica linhas sem MA
vistos, ll = set(), []
for l in linhas:
    k = (l[0], l[1])
    if l[1] == "Sem MA":
        if k in vistos: continue
        vistos.add(k)
    ll.append(l)
with open(D + "C_horas_em_valor_escolha.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["v_R$_por_h", "classe", "politica_escolhida", "custo", "horas_paradas", "economia_em_valor", "horas_evitadas"])
    for l in ll: w.writerow([str(x).replace(".", ",") if isinstance(x, float) else x for x in l])
# E3 em valor
e3 = {r["politica"] if "politica" in r else list(r.values())[0]: r for r in le("E3_tres_linhas.csv")}
pc = le("E3_preco_da_confiabilidade.csv")[0]
h_perda = num(pc["horas_evitadas_pela_correcao"])
out.append(f"E3 em valor: a reativa projetada com impressora perfeita perde {fmt(h_perda,1)} h por ano; a R$ {v_ref}/h sao R$ {fmt(h_perda*v_ref)} por ano, contra R$ {pc['custo_da_correcao']} ± {pc['IC95_correcao']} para corrigir.")
# ---------------- Parte D ----------------
met = {r["estrategia"]: r for r in le("E4_metricas_impressa.csv")}
A = P["mtbf_imp"] / (P["mtbf_imp"] + P["mttr_imp"]); disp = A * 8760
out.append(f"\nParte D. A = {fmt(A,3)}; horas disponiveis da impressora = A x 8.760 = {fmt(disp)} h/ano.")
eco_item = {c: num(comp[c]["economia_vs_semMA"]) for c in ("Reativa", "Proativa")}
hev = {"Reativa": h_sem - h_rea, "Proativa": h_sem - h_pro}
LD = []
for cl in ("Proativa", "Reativa"):
    tent = num(met[cl]["tentativas_ano"]); h_item = tent * P["t_print"]
    out.append(f"{cl}: {fmt(tent,2)} tentativas/ano x {P['t_print']} h = {fmt(h_item,1)} h/item/ano; maximo de itens por impressora a 100%: {fmt(disp/h_item,0)}; a 50%: {fmt(0.5*disp/h_item,0)}.")
    for M in (10, 50, 100, 300):
        LD.append([cl, M, round(M * eco_item[cl]), round(M * hev[cl]), round(M * h_item), round(M * h_item / disp, 2), math.ceil(M * h_item / (0.5 * disp)), math.ceil(M * h_item / disp)])
with open(D + "D_escala.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["classe", "itens", "economia_R$_ano", "horas_evitadas_ano", "horas_impressora_ano", "ocupacao_de_uma_impressora", "impressoras_a_50pct", "impressoras_a_100pct"])
    for l in LD: w.writerow([str(x).replace(".", ",") if isinstance(x, float) else x for x in l])
for l in LD:
    if l[0] == "Proativa": out.append(f"  {l[1]} itens: economia R$ {fmt(l[2])}/ano; horas evitadas {fmt(l[3])}; impressoras a 50%: {l[6]} (a 100%: {l[7]}); ocupacao de uma impressora {fmt(100*l[5],0)}%")
open(D + "C_D_resumo.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
# (a figura C e a tabela com 1.000 replicas sao geradas por extra_C_ic.py)
