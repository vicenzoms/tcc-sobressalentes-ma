# Política de estoque de sobressalentes críticos com peças-ponte impressas e impressora sujeita a falhas

Código e saídas do TCC de Vicenzo Michalewicz Selingardi (Engenharia de Produção, UFPE).
Orientador: Prof. Dr. Cristiano Alexandre Virgínio Cavalcante.

Versão: tag `v2.1-M6b`. Python 3.13.18 e numpy 2.5.3. As saídas são reproduzidas byte a byte com as sementes do Apêndice A do trabalho (estágio 1: 1001; estágio 2: 2002; estágio 3 e Pareto: 3003).

## Arquivos principais
- `simulador.py`: simulador de eventos discretos da política (s*, s, S) com impressora sujeita a falhas.
- `simulador_bp.py`: variante com vida Weibull só na peça impressa (Seção 4.4.1).
- `estudos.py`, `ficha_parametros.json`: seleção em três estágios e experimentos E1 a E5.
- `analitico.py`: expressões analíticas usadas na verificação.
- `e6_weibull_material.py`, `e6_envelope.py`, `e6_figuras.py`: fatorial de βp, k e cprint e avaliação cruzada (Seção 4.4.1).
- `extra_*.py`, `estudo_m2_peca.py`, `figura_lambdaL.py`, `fig_5_1_caminho.py`: rodadas adicionais e figuras.
- `testes.py`, `testes2.py`, `testes3.py`, `testes_bp.py`, `conferencia.py`, `simulador_p1_ref.py`, `simulador_p2_ref.py`: testes de verificação (Apêndice B).
- `saidas_ficha/`: saídas que originam as tabelas e figuras do Capítulo 4. `saidas_provisorio/`: conferência com parâmetros provisórios.

## Como rodar
```
python estudos.py ficha        # cerca de 12 minutos; gera saidas_ficha/
python conferencia.py          # 34 de 34 itens dentro do critério
python testes_bp.py
python e6_weibull_material.py && python e6_envelope.py && python e6_figuras.py
```
Os `LEIA-ME_*.txt` descrevem cada acréscimo por versão (M4, M6, M6b).
