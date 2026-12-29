#!/bin/bash
# confere_stacks.sh - diferença numérica entre as stacks e flags.
# Roda as 4 versões (serial, OpenMP 8 threads, MPI 4 processos, híbrido 2×4), em cada
# stack e cada conjunto de flags, na entrada média, e compara a saída padrão inteira
# (contagens e porcentagens) com a da serial gcc -O2, a referência.
#   uso (de dentro de desafio-stack):  ./confere_stacks.sh
#   Variáveis: STACKS="gcc oneapi"  OPTS="O2 O3 nativo fast"
set -u
cd "$(dirname "$0")"
export ARQ=../desafio-hibrido/entradas/media.txt
. ./comandos.sh
STACKS=${STACKS:-"gcc oneapi"}
OPTS=${OPTS:-"O2 O3 nativo fast"}

prepara gcc O2 serial
"${CMD[@]}" < "$ARQ" > ref.out 2>/dev/null || { echo "ERRO: a referência (gcc O2 serial) falhou" >&2; exit 1; }

falhas=0
for s in $STACKS; do
    for o in $OPTS; do
        for p in "serial 1 1" "omp 1 8" "mpi 4 1" "hibrido 2 4"; do
            set -- $p
            prepara "$s" "$o" "$1" "$2" "$3"
            err=$("${CMD[@]}" < "$ARQ" 2>&1 > teste.out)
            if diff -q ref.out teste.out > /dev/null; then
                printf "%-7s %-7s %-8s idêntica\n" "$s" "$o" "$1"
            else
                printf "%-7s %-7s %-8s DIFERENTE (%s linhas)\n" "$s" "$o" "$1" \
                    "$(diff ref.out teste.out | grep -c '^>')"
                diff ref.out teste.out | head -6
                echo "$err" | tail -3
                falhas=$((falhas+1))
            fi
        done
    done
done
rm -f teste.out
echo "diferentes: $falhas"
