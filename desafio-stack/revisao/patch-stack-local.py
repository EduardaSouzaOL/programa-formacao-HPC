# patch-stack-local.py - desafio-stack ganha as variantes "local" (histograma privado por
# thread + critical), que não passam pela reduction de vetor que o icx -march=native erra.
# comandos.sh: VAR_OMP e VAR_HIB escolhem o binário (padrão: omp-reduction e hibrido).
import sys
def troca(arq, pares):
    s = open(arq, encoding="utf-8").read()
    for velho, novo in pares:
        if s.count(velho) != 1:
            sys.exit(f"ERRO em {arq}: trecho não encontrado: {velho[:60]}")
        s = s.replace(velho, novo, 1)
    open(arq, "w", encoding="utf-8").write(s)
    print("ok", arq)

troca("Makefile", [
("PROG = $(D)/letters $(D)/omp-reduction $(D)/mpi-arquivo $(D)/hibrido",
 "PROG = $(D)/letters $(D)/omp-reduction $(D)/mpi-arquivo $(D)/hibrido \\\n       $(D)/omp-local $(D)/hibrido-local"),
("""$(D)/hibrido: ../desafio-hibrido/hibrido-letters.c | $(D)
> $(MPICC) $(CFLAGS) $(OMP) $< -o $@
""",
"""$(D)/hibrido: ../desafio-hibrido/hibrido-letters.c | $(D)
> $(MPICC) $(CFLAGS) $(OMP) $< -o $@

# variantes sem reduction de vetor (contornam o erro do icx com AVX-512)
$(D)/omp-local: ../desafio-openmp/omp-letters-local.c | $(D)
> $(CC) $(CFLAGS) $(OMP) $< -o $@

$(D)/hibrido-local: ../desafio-hibrido/hibrido-letters.c | $(D)
> $(MPICC) $(CFLAGS) $(OMP) -DHIST_LOCAL $< -o $@
"""),
])

s = open("comandos.sh", encoding="utf-8").read()
n = s.count('"$b/hibrido" "$ARQ")')
if n < 2 or s.count('"$b/omp-reduction"') != 1:
    sys.exit("ERRO em comandos.sh: trechos não encontrados")
s = s.replace('"$b/omp-reduction"', '"$b/${VAR_OMP:-omp-reduction}"')
s = s.replace('"$b/hibrido" "$ARQ")', '"$b/${VAR_HIB:-hibrido}" "$ARQ")')
open("comandos.sh", "w", encoding="utf-8").write(s)
print(f"ok comandos.sh ({n} linhas do híbrido)")
