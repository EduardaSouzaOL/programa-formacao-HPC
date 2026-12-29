#!/bin/bash
# valida_repetido.sh - procura erros raros (corridas) e erros de compilador antes de medir.
# Roda cada stack × flags × versão REPS vezes na entrada média e compara a saída inteira
# com a serial gcc -O2. Uma corrida aparece como erro que muda entre repetições ou com T;
# um erro de compilação aparece igual em todas as repetições, inclusive com T=1.
#   uso (dentro de desafio-stack):  ./valida_repetido.sh 2>&1 | tee valida.log
#   Variáveis: STACKS="gcc oneapi llvm"  OPTS="O2 O3 nativo fast"  REPS=10
#              THREADS="1 2 4 8 12"  VAR_OMP / VAR_HIB (ex.: omp-local, hibrido-local)
# 12 threads é mais que as 8 CPUs lógicas de propósito: mais trocas de contexto, mais
# intercalações; serve para validar, não para medir.
set -u
cd "$(dirname "$0")"
export ARQ=../desafio-hibrido/entradas/media.txt
. ./comandos.sh
STACKS=${STACKS:-"gcc oneapi llvm"}
OPTS=${OPTS:-"O2 O3 nativo fast"}
REPS=${REPS:-10}
THREADS=${THREADS:-"1 2 4 8 12"}
CSV=${CSV:-valida.csv}

prepara gcc O2 serial
"${CMD[@]}" < "$ARQ" > ref.out 2>/dev/null || { echo "ERRO: a referência falhou" >&2; exit 1; }
[ -f "$CSV" ] || echo "stack,flags,versao,procs,threads,rep,ok,total" > "$CSV"

roda() {   # roda STACK OPT VERSAO R T
    local ok=0 i out total
    prepara "$1" "$2" "$3" "$4" "$5"
    for i in $(seq "$REPS"); do
        out=$(timeout 120 "${CMD[@]}" < "$ARQ" 2>/dev/null)
        total=$(echo "$out" | tail -1 | tr -dc '0-9')
        if [ "$out" = "$(cat ref.out)" ]; then ok=$((ok+1)); r=1; else r=0; fi
        echo "$1,$2,$3,$4,$5,$i,$r,${total:-nada}" >> "$CSV"
    done
    printf "%-7s %-7s %-8s %sx%-3s %3d/%d certas\n" "$1" "$2" "$3" "$4" "$5" "$ok" "$REPS"
}

echo "== início $(date '+%H:%M')"
for s in $STACKS; do
    for o in $OPTS; do
        roda "$s" "$o" serial 1 1
        for t in $THREADS; do roda "$s" "$o" omp 1 "$t"; done
        for r in 2 4; do roda "$s" "$o" mpi "$r" 1; done
        for rt in 1x4 2x2 2x4 4x1 4x3; do roda "$s" "$o" hibrido "${rt%x*}" "${rt#*x}"; done
    done
done
echo "fim: $(date '+%H:%M')  (detalhe por repetição em $CSV)"
