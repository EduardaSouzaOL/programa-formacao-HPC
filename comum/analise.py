#!/usr/bin/env python3
"""analise.py - resume os CSVs do mede.sh: tabela, speedup e gráfico.

uso: python3 comum/analise.py resultados.csv [outro.csv ...]

Para cada (stack, flags, versao, procs, threads) calcula mediana, mínimo,
máximo, IQR e CV (coeficiente de variação). O speedup é calculado dentro de
cada stack, contra a linha "serial" daquela stack. Escreve tabela.csv e
speedup.png na pasta atual e avisa as configurações com IQR/mediana acima de 5%.
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CV_MAX = 5.0  # %: acima disso, a medição está ruidosa demais

if len(sys.argv) < 2:
    sys.exit(__doc__)

df = pd.concat(pd.read_csv(f) for f in sys.argv[1:])
chave = ["stack", "flags", "versao", "procs", "threads"]
g = df.groupby(chave)["tempo_s"]

tab = g.agg(n="count", mediana="median", minimo="min", maximo="max",
            media="mean", desvio="std").reset_index()
tab["iqr"] = (g.quantile(0.75) - g.quantile(0.25)).values
tab["cv_%"] = 100 * tab["desvio"] / tab["media"]
tab["iqr_%"] = 100 * tab["iqr"] / tab["mediana"]
tab["p"] = tab["procs"] * tab["threads"]

tab["speedup"] = float("nan")
for stack, s in tab.groupby("stack"):
    serial = s.loc[s["versao"] == "serial", "mediana"]
    if serial.empty:
        print(f"AVISO: stack {stack} não tem linha 'serial'; sem speedup")
        continue
    tab.loc[s.index, "speedup"] = serial.iloc[0] / s["mediana"]
tab["eficiencia"] = tab["speedup"] / tab["p"]

tab = tab.sort_values(chave)
tab.to_csv("tabela.csv", index=False)
pd.set_option("display.width", 200)
print(tab.drop(columns=["media", "desvio"]).round(4).to_string(index=False))

ruins = tab[(tab["iqr_%"] > CV_MAX) & ~tab["versao"].isin(["atomic", "critical", "ingenua"])]
if len(ruins):
    print(f"\nREPETIR (IQR/mediana acima de {CV_MAX}%):")
    print(ruins[chave + ["iqr_%", "cv_%"]].round(1).to_string(index=False))

fig, ax = plt.subplots(figsize=(7, 4.5))
for (stack, versao), s in tab[tab["versao"] != "serial"].groupby(["stack", "versao"]):
    if s["speedup"].isna().all():
        continue
    s = s.sort_values("p")
    ax.plot(s["p"], s["speedup"], "o-", label=f"{versao} ({stack})")
pmax = int(tab["p"].max())
ax.plot([1, pmax], [1, pmax], "k--", lw=1, label="ideal")
ax.set_xlabel("p (processos × threads)")
ax.set_ylabel("speedup = T_serial / T(p)")
ax.grid(alpha=0.3)
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig("speedup.png", dpi=150)
print("\nescrevi tabela.csv e speedup.png")
