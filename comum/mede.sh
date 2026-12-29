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
#   REF=ref.out         saída padrão esperada (histograma da serial na MESMA entrada);
#                       uma execução com saída diferente conta como falha
#
# Uma execução só vale se imprimir o tempo E terminar com código 0 (os programas
# devolvem 1 quando o histograma não soma o total de letras).
#
# Se uma execução não imprimir o tempo, a saída de erro dela vai para
# SAIDA-falhas.log (ex.: resultados-falhas.log).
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
    sed -n '2,21p' "$0" | sed 's/^# \{0,1\}//' >&2
    exit 1
fi
versao=$1; procs=$2; threads=$3; shift 3

if [ ! -f "$ENTRADA" ]; then
    echo "ERRO: entrada $ENTRADA não existe (rode 'make entradas')" >&2
    exit 1
fi

[ -f "$SAIDA" ] || echo "stack,flags,versao,procs,threads,rep,tempo_s" > "$SAIDA"
echo "  ($STACK $versao procs=$procs threads=$threads: gravando em $SAIDA)" >&2

# aquecimento: carrega o arquivo no cache e deixa a CPU subir a frequência
OMP_NUM_THREADS=$threads "$@" < "$ENTRADA" > /dev/null 2>&1

for r in $(seq "$REPS"); do
    saida=$(mktemp)
    err=$(OMP_NUM_THREADS=$threads "$@" < "$ENTRADA" 2>&1 >"$saida"); rc=$?
    difere=0
    if [ -n "${REF:-}" ] && ! cmp -s "$saida" "$REF"; then difere=1; fi
    rm -f "$saida"
    linha=$(echo "$err" | grep -E '(Execution time|total) [0-9.]+' | tail -1)
    t=$(echo "$linha" | sed -nE 's/.*(Execution time|total) ([0-9.]+).*/\2/p')
    if [ -z "$t" ] || [ "$rc" -ne 0 ] || [ "$difere" -eq 1 ]; then
        echo "FALHOU: $versao procs=$procs threads=$threads rep=$r (código $rc; detalhes em ${SAIDA%.csv}-falhas.log)" >&2
        { echo "== $(date '+%F %T') $STACK $versao procs=$procs threads=$threads rep=$r código=$rc"
          echo "$err"; } >> "${SAIDA%.csv}-falhas.log"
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
