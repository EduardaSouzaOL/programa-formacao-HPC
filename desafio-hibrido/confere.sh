#!/bin/bash
# confere.sh - valida o híbrido contra a serial, com várias combinações de
# processos (R) e threads (T). Na entrada média: R×T em 1×1, 1×4, 2×2, 4×1, 2×4,
# 4×2 e 3×3 (3 não divide o texto). Depois os casos extremos: arquivo vazio,
# "abc" (menos letras que processos × threads) e a entrada pequena.
# Opcional: RUN="docker run --rm -i ... mpi"
set -u

RUN=${RUN:-}
MPIRUN="$RUN mpirun --oversubscribe"

: > vazio.txt
printf "abc" > tres.txt

falhas=0
# confere R T ENTRADA
confere() {
    $RUN ./letters < "$3" > serial.out 2>/dev/null
    err=$($MPIRUN -x OMP_NUM_THREADS="$2" -np "$1" ./hibrido-letters "$3" 2>&1 > par.out)
    # a configuração impressa tem que ser a pedida (quando há linha de tempos)
    cfg=$(echo "$err" | sed -nE 's/.*\(ranks ([0-9]+), threads ([0-9]+)\).*/\1x\2/p')
    if diff -q serial.out par.out > /dev/null && [ "$cfg" = "$1x$2" ]; then
        printf "R=%-2d T=%-2d %-22s ok\n" "$1" "$2" "$3"
    else
        printf "R=%-2d T=%-2d %-22s FALHOU (configuração lida: %s)\n" "$1" "$2" "$3" "${cfg:-nenhuma}"
        falhas=$((falhas+1))
    fi
}

for rt in 1x1 1x4 2x2 4x1 2x4 4x2 3x3; do
    confere "${rt%x*}" "${rt#*x}" entradas/media.txt
done
confere 4 2 vazio.txt
confere 4 2 tres.txt
confere 2 8 tres.txt
confere 1 1 entradas/pequena.txt
rm -f par.out
echo "falhas: $falhas"
[ "$falhas" -eq 0 ]
