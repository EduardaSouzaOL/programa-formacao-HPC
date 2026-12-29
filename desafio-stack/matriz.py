#!/usr/bin/env python3
"""matriz.py - a matriz de desempenho da fase 4 (stack × flags × versão).

uso: python3 matriz.py resultados.csv

Para cada versão, mostra a mediana (s), o IQR/mediana (%) e o speedup contra UMA
referência fixa, a serial gcc -O2, para que stacks e flags fiquem comparáveis.
Escreve matriz.csv e imprime a matriz em Markdown, pronta para a ENTREGA.
"""
import sys
import pandas as pd

if len(sys.argv) != 2:
    sys.exit(__doc__)

df = pd.read_csv(sys.argv[1])
df["pilha"] = df["stack"].str.split("-").str[0]          # gcc-nativo -> gcc
df["config"] = df["versao"] + " " + df["procs"].astype(str) + "×" + df["threads"].astype(str)
g = df.groupby(["config", "pilha", "flags"])["tempo_s"]
tab = g.agg(n="count", mediana="median").reset_index()
tab["iqr_%"] = (100 * (g.quantile(0.75) - g.quantile(0.25)) / g.median()).values

ref = tab.query("config == 'serial 1×1' and pilha == 'gcc' and flags == 'O2'")["mediana"]
if ref.empty:
    sys.exit("ERRO: falta a serial gcc O2, a referência do speedup")
tab["speedup"] = ref.iloc[0] / tab["mediana"]
tab.to_csv("matriz.csv", index=False)

ordem_cfg = [c for c in ["serial 1×1", "omp 1×8", "mpi 4×1", "hibrido 2×4"] if c in set(tab["config"])]
ordem_cfg += sorted(set(tab["config"]) - set(ordem_cfg))
flags = [f for f in ["O2", "O3", "nativo", "fast"] if f in set(tab["flags"])]
pilhas = [p for p in ["gcc", "oneapi", "llvm"] if p in set(tab["pilha"])]

print(f"Mediana em s (IQR %) [speedup contra a serial gcc -O2 = {ref.iloc[0]:.3f} s]\n")
print("| versão | flags | " + " | ".join(pilhas) + " |")
print("| --- | --- |" + " --- |" * len(pilhas))
for c in ordem_cfg:
    for f in flags:
        cel = []
        for p in pilhas:
            l = tab[(tab["config"] == c) & (tab["pilha"] == p) & (tab["flags"] == f)]
            cel.append("-" if l.empty else
                       f"{l.mediana.iloc[0]:.3f} ({l['iqr_%'].iloc[0]:.1f}%) [{l.speedup.iloc[0]:.2f}]")
        print(f"| {c} | {f} | " + " | ".join(cel) + " |")

melhor = tab[tab["config"] != "serial 1×1"].sort_values("mediana").head(3)
print("\nTrês melhores:")
print(melhor[["config", "pilha", "flags", "mediana", "iqr_%", "speedup"]].round(3).to_string(index=False))
ruins = tab[tab["iqr_%"] > 5]
if len(ruins):
    print("\nIQR/mediana acima de 5%:")
    print(ruins[["config", "pilha", "flags", "iqr_%"]].round(1).to_string(index=False))
