#!/bin/bash
# mede.sh - mede um programa várias vezes e grava os tempos num CSV.
#
# uso: comum/mede.sh VERSAO PROCS THREADS comando...
#   VERSAO   nome que vai para a coluna "versao" (ex.: reduction, p2p, hibrido-2x2)
#   PROCS    número de processos MPI (1 para serial e OpenMP)
#   THREADS  número de threads OpenMP (vira OMP_NUM_THREADS)
#   comando  o que rodar (ex.: ./omp-letters-reduction  ou  mpirun -np 4 ./mpi-letters-p2p)
#
# Variáveis opcionais (com o valor padrão):
#   SAIDA=resultados.csv   ENTRADA=entradas/grande.txt   REPS=10
#   STACK=gcc15-ompi5-nativo   FLAGS=O2
#   FASES=arquivo.csv   grava também as fases do MPI (distribuir ou ler, contar,
#                       combinar, total) quando o programa as imprime
#
# Faz 1 execução de aquecimento (descartada) e depois REPS execuções medidas.
# O tempo vem da saída de erro do programa: "Execution time X s" (serial e OpenMP)
# ou "... total X" (MPI e híbrido).
set -u

SAIDA=${SAIDA:-resultados.csv}
ENTRADA=${ENTRADA:-entradas/grande.txt}
REPS=${REPS:-10}
STACK=${STACK:-gcc15-ompi5-nativo}
FLAGS=${FLAGS:-O2}

if [ $# -lt 4 ]; then
    sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//' >&2
    exit 1
fi
versao=$1; procs=$2; threads=$3; shift 3

if [ ! -f "$ENTRADA" ]; then
    echo "ERRO: entrada $ENTRADA não existe (rode 'make entradas')" >&2
    exit 1
fi

[ -f "$SAIDA" ] || echo "stack,flags,versao,procs,threads,rep,tempo_s" > "$SAIDA"

# aquecimento: carrega o arquivo no cache e deixa a CPU subir a frequência
OMP_NUM_THREADS=$threads "$@" < "$ENTRADA" > /dev/null 2>&1

for r in $(seq "$REPS"); do
    linha=$(OMP_NUM_THREADS=$threads "$@" < "$ENTRADA" 2>&1 >/dev/null \
        | grep -E '(Execution time|total) [0-9.]+' | tail -1)
    t=$(echo "$linha" | sed -nE 's/.*(Execution time|total) ([0-9.]+).*/\2/p')
    if [ -z "$t" ]; then
        echo "FALHOU: $versao procs=$procs threads=$threads rep=$r" >&2
        continue
    fi
    echo "$STACK,$FLAGS,$versao,$procs,$threads,$r,$t" >> "$SAIDA"
    if [ -n "${FASES:-}" ]; then
        f=$(echo "$linha" | sed -nE 's/^(distribuir|ler) ([0-9.]+) contar ([0-9.]+) combinar ([0-9.]+) total.*/\2,\3,\4/p')
        if [ -n "$f" ]; then
            [ -f "$FASES" ] || echo "stack,flags,versao,procs,threads,rep,distribuir,contar,combinar,total" > "$FASES"
            echo "$STACK,$FLAGS,$versao,$procs,$threads,$r,$f,$t" >> "$FASES"
        fi
    fi
    printf '  %-14s procs=%-2s threads=%-2s rep=%-2s %s s\n' "$versao" "$procs" "$threads" "$r" "$t"
done
