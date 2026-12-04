"""E6 - avaliacao cruzada em toda a grade (fechamento de 05/12/2026).
A selecao em tres estagios do E6 (e6_weibull_material.py -> E6_weibull_material_selecao3estagios.csv) e feita ponto a ponto, e o estagio 2 pode
parar num lote em que a melhor candidata nao esta (erro de escolha, como o da Tabela 4.2 na sem MA). Aqui:
1) Candidatas: por classe, todas as politicas que a selecao escolheu em algum dos 36 pontos.
2) Meta: em cada (beta_p, k), cada candidata e avaliada como no estagio 2 (400 replicas, semente 2002) e so fica se a disponibilidade >= 99,95%
   (a disponibilidade nao depende de c_print, mas depende de beta_p e de k).
3) Escolha: em cada (beta_p, k, c_print), a de menor custo medio em 1.000 replicas da semente 3003 (simulacao direta em cada c_print), com a economia
   pareada contra a (4, 16).
4) Conferencia: a economia nunca sobe com c_print; registra-se se ela cai quando k sobe.
Entrada: saidas_ficha/E6_weibull_material_selecao3estagios.csv. Saidas: saidas_ficha/E6_weibull_material.csv, E6_envelope_log.txt.
Uso (em ordem): python e6_weibull_material.py; python e6_envelope.py; python e6_figuras.py"""
import sys, dataclasses, csv, ast
sys.argv = ['x']
import simulador_bp
sys.modules['simulador'] = simulador_bp
import numpy as np
import estudo_m2_peca as m2
m2.CHAVES = m2.CHAVES + ["impressas_quebram_ano"]
import estudos as e
from simulador_bp import Politica
import e6_weibull_material as E6
HORAS = 8760.0
ENT = "saidas_ficha/E6_weibull_material_selecao3estagios.csv"; SAI = "saidas_ficha/E6_weibull_material.csv"
def pol_de(txt):
    t = ast.literal_eval(txt.replace("−", "-"))
    return Politica(t[1], t[2], t[0]) if len(t) == 3 else Politica(t[0], t[1], None)
def main():
    rows = list(csv.DictReader(open(ENT, encoding="utf-8-sig"), delimiter=";"))
    par, lim = e.carregar('ficha')
    sbp = Politica(4, 16, None)
    log = open("saidas_ficha/E6_envelope_log.txt", "w", encoding="utf-8")
    POOL = {n: [] for n in ("Reativa", "Proativa")}
    for r in rows:
        p = pol_de(r["politica"])
        if all((p.s, p.S, p.s_star) != (q.s, q.S, q.s_star) for q in POOL[r["classe"]]): POOL[r["classe"]].append(p)
    log.write("candidatas: " + "; ".join(f"{n}: " + ", ".join(m2.pol_txt(p) for p in POOL[n]) for n in POOL) + "\n")
    out = []; mudou = []
    for b in E6.BETAS:
        for k in E6.KS:
            sub = [r for r in rows if int(r["beta_p"]) == b and r["k"] == str(k).replace(".", ",")]
            pool = {n: [p for p in POOL[n]] for n in ("Reativa", "Proativa")}
            pc0 = dataclasses.replace(par, k=k, beta_p=float(b))
            for n in pool:   # meta como no estagio 2
                r2 = m2.avaliar_lista(pc0, pool[n], 400, 2002)
                pool[n] = [p for p, r in zip(pool[n], r2) if r["disponibilidade"] >= m2.META]
            for c in E6.CPS:
                pc = dataclasses.replace(par, k=k, beta_p=float(b), c_print=float(c), h_print=0.25 * c / HORAS)
                sb = m2.avaliar_lista(pc, [sbp], 1000, 3003, completo=True)[0]
                sel = {}
                for n in ("Reativa", "Proativa"):
                    rs = m2.avaliar_lista(pc, pool[n], 1000, 3003, completo=True)
                    i = int(np.argmin([r["custo_total"].mean() for r in rs]))
                    sel[n] = {"politica": pool[n][i], "r3": rs[i]}
                    log.write(f"beta_p={b} k={k} c={c} {n}: " + "; ".join(f"{m2.pol_txt(p)} {r['custo_total'].mean():.0f}" for p, r in zip(pool[n], rs)) + f" -> {m2.pol_txt(pool[n][i])}\n")
                R = e.resumo({"politica": sbp, "r3": sb}, sel)
                melhor = max(("Reativa", "Proativa"), key=lambda n: R[n]["eco"])
                for n in ("Reativa", "Proativa"):
                    r = sel[n]["r3"]; inst = float(r["impressas_inst_ano"].mean()); N = pc.N
                    ponte = float(r["fracao_com_impressa"].mean()) * N * HORAS / inst if inst > 0 else 0.0
                    tent = float(r["tentativas_ano"].mean())
                    nova = [b, str(k).replace(".", ","), c, n, R[n]["pol"].replace("-", "-"), round(R[n]["custo"]), round(R[n]["horas"], 1), round(E6.ic(r["horas_paradas_ano"]), 1),
                            round(R[n]["eco"]), round(R[n]["ic"]), round(tent, 2), round(inst, 2), round(float(r["impressas_quebram_ano"].mean()), 2),
                            round(float(r["vencidas_ano"].mean()), 2), round(tent * (1 - pc.p_ok), 2), round(float(r["fracao_com_impressa"].mean()), 4), round(ponte),
                            "(4, 16)", round(float(sb["custo_total"].mean())), melhor]
                    old = [x for x in sub if int(x["c_print"]) == c and x["classe"] == n][0]
                    if old["politica"].replace("−", "-") != nova[4]: mudou.append((b, k, c, n, old["politica"], old["economia"], nova[4], nova[8], nova[9]))
                    out.append(nova)
                print(b, k, c, flush=True)
    log.write("\nMUDARAM:\n" + "\n".join(map(str, mudou)) + "\n"); log.close()
    # verificacao: economia nao sobe com c_print
    viol = []
    for b in E6.BETAS:
        for k in E6.KS:
            for n in ("Reativa", "Proativa"):
                ec = [x[8] for c in E6.CPS for x in out if x[0] == b and x[1] == str(k).replace(".", ",") and x[2] == c and x[3] == n]
                if not (ec[0] >= ec[1] >= ec[2]): viol.append((b, k, n, ec))
    print("violacoes (economia sobe com c_print):", viol)
    cai = []
    for b in E6.BETAS:
        for c in E6.CPS:
            for n in ("Reativa", "Proativa"):
                ec = [x[8] for k in E6.KS for x in out if x[0] == b and x[1] == str(k).replace(".", ",") and x[2] == c and x[3] == n]
                if any(ec[i] > ec[i + 1] for i in range(len(ec) - 1)): cai.append((b, c, n, ec))
    print("economia cai quando k sobe:", cai)
    open("saidas_ficha/E6_envelope_log.txt", "a", encoding="utf-8").write("violacoes (sobe com c_print): " + str(viol) + "\ncai quando k sobe: " + str(cai) + "\n")
    e.salvar_csv(SAI, E6.CAB, out)
if __name__ == "__main__":
    main()
