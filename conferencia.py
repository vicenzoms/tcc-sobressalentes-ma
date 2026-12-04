"""Conferencia do Pacote 4 contra as tabelas de referencia do enunciado (parametros provisorios).
Uso: python conferencia.py      (le saidas_provisorio/ gerada por 'python estudos.py provisorio')
Criterios do enunciado: custos dentro de cerca de 2%; politica escolhida pode variar +-1 em s ou S.
Criterios adicionais declarados aqui: horas paradas dentro de 5% ou 1 h; economia dentro do IC publicado ou 2%."""
import csv, dataclasses, math, re, sys
from simulador import Politica
from estudos import carregar, avaliar_lista
import estudos

D = "saidas_provisorio"
def ler(nome):
    return list(csv.reader(open(f"{D}/{nome}", encoding="utf-8-sig"), delimiter=";"))[1:]
def num(x): return float(str(x).replace(",", "."))
def pol(txt):
    v = [int(x) for x in re.findall(r"-?\d+", txt)]
    return Politica(v[-2], v[-1], v[0] if len(v) == 3 else None)
def pol_ok(a, b):
    return a.s_star == b.s_star and abs(a.s - b.s) <= 1 and abs(a.S - b.S) <= 1

linhas, falhas = [], 0
def reg(item, med, ref, ok, nota=""):
    global falhas
    falhas += (not ok)
    linhas.append(f"{'OK ' if ok else 'FALHA'} {item}: medido {med} | referencia {ref} {nota}")

# E2
ref2 = [("(0, 0, 7)", 29872), ("(0, 0, 7)", 29872), ("(0, 0, 7)", 29792), ("(0, 0, 8)", 30022), ("(1, 1, 6)", 30318), ("(2, 2, 9)", 30714)]
for r, (pr, cr) in zip(ler("E2_s_estrela_x_impressora.csv"), ref2):
    ok = pol_ok(pol(r[3]), pol(pr)) and abs(num(r[4]) - cr) <= 0.02 * cr
    reg(f"E2 mttr={r[0]}", f"{r[3]} custo {r[4]}", f"{pr} custo {cr}", ok)
# E3: politicas escolhidas e as politicas de referencia avaliadas aqui
ref3 = {"Reativa": ("(-1, 1, 9)", [19.1, 37.4, 83.0, 163.6, 298.9]), "Proativa": ("(0, 0, 7)", [0.6, 5.3, 29.5, 113.7, 346.3])}
par, lim = carregar("provisorio")
cols = [dataclasses.replace(par, mtbf_imp=math.inf, mttr_imp=0.0, p_ok=1.0)] + [dataclasses.replace(par, mttr_imp=float(m)) for m in (72, 168, 336, 720)]
for r in ler("E3_custo_de_supor_perfeita.csv"):
    pr, horas = ref3[r[0]]
    reg(f"E3 {r[0]} politica escolhida", r[1], pr, pol_ok(pol(r[1]), pol(pr)))
    h = [round(avaliar_lista(p, [pol(pr)], 400, 3003)[0]["horas_paradas_ok" if False else "horas_paradas_ano"], 1) for p in cols]
    for hm, hr, c in zip(h, horas, ["perfeita", "A=0,874", "A=0,749", "A=0,598", "A=0,410"]):
        reg(f"E3 {r[0]} {pr} avaliada aqui, {c}", f"{hm} h", f"{hr} h", abs(hm - hr) <= max(0.05 * hr, 1.0))
# E4
ref4 = {"Sem MA": ("(5, 11)", 31720, 13.4, None), "Reativa": ("(-1, 2, 9)", 30159, 18.6, (1562, 70)), "Proativa": ("(0, 0, 8)", 29691, 4.5, (2029, 118))}
for r in ler("E4_comparacao_na_meta.csv"):
    pr, c, h, e = ref4[r[0]]
    ok = pol_ok(pol(r[1]), pol(pr)) and abs(num(r[2]) - c) <= 0.02 * c and abs(num(r[3]) - h) <= max(0.05 * h, 1.0)
    if e: ok = ok and abs(num(r[4]) - e[0]) <= max(e[1], 0.02 * e[0])
    reg(f"E4 {r[0]}", f"{r[1]} custo {r[2]} horas {r[3]} economia {r[4]} +- {r[5]}", f"{pr} custo {c} horas {h} economia {e}", ok)
dif = ler("E4_diferenca_decomposicao_proativa.csv")[0][1:]
refd = [-772, -605, -2280, None, 572, 1022]
for nome, m, rf in zip(["compra", "pedidos", "posse de originais", "posse de impressas", "impressao", "intervencao"], dif, refd):
    if rf is not None:
        reg(f"E4 proativa - sem MA, {nome}", m, rf, abs(num(m) - rf) <= max(0.02 * abs(rf), 25))
# E5 (o enunciado usa o estagio 1, ver E5_conferencia_estagio1.csv)
ref5 = [("(0, 2, 10)", 1098), ("(0, 0, 7)", 1896), ("(0, 0, 7)", 2257), ("(0, 0, 7)", 2286), ("(0, 0, 7)", 1896), ("(-1, 2, 9)", 1019), ("(-1, 3, 10)", 200), ("(-1, 4, 11)", -46)]
for r, (pr, er) in zip(ler("E5_conferencia_estagio1.csv"), ref5):
    ok = pol_ok(pol(r[2]), pol(pr)) and abs(num(r[3]) - er) <= max(0.02 * abs(er), 10)
    reg(f"E5 (estagio 1) {r[0]}={r[1]}", f"{r[2]} economia {r[3]}", f"{pr} economia {er}", ok)

cab = [f"Conferencia do Pacote 4 contra a referencia (parametros provisorios). {len(linhas) - falhas} de {len(linhas)} itens dentro do criterio.", ""]
txt = "\n".join(cab + linhas)
open(f"{D}/conferencia_M4.txt", "w", encoding="utf-8").write(txt + "\n")
print(txt)
assert falhas == 0, f"{falhas} itens fora do criterio"
