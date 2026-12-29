#!/bin/bash
# mede_stacks.sh - fase 4: tempo de cada versão em cada stack × flags, só em Docker.
# Para cada configuração e cada conjunto de flags, alterna as stacks (gcc, oneapi),
# para que as duas sofram as mesmas condições da máquina. Usa ../comum/mede.sh.
#   serial · omp 1×8 · mpi 4×1 · hibrido 2×4   (as melhores de cada fase)
#
# uso (de dentro de desafio-stack):
#   CHECA=1 ./mede_stacks.sh              só mostra onde cada processo e thread ficou preso
#   ./mede_stacks.sh 2>&1 | tee medicao.log
# Variáveis: REPS=30  SAIDA=resultados.csv  STACKS="gcc oneapi" (ou "gcc llvm")  OPTS="O2 O3 nativo fast"
# Na saída, a coluna stack vale STACK-OPT (ex.: oneapi-nativo), para o analise.py
# calcular o speedup contra a serial da mesma stack e das mesmas flags.
set -u
cd "$(dirname "$0")"
. ./comandos.sh

export REPS=${REPS:-30}
export SAIDA=${SAIDA:-resultados.csv}
export ENTRADA=$ENT/grande.txt
unset FASES
STACKS=${STACKS:-"gcc oneapi"}
OPTS=${OPTS:-"O2 O3 nativo fast"}
CONFIGS=${CONFIGS:-"serial:1x1 omp:1x8 mpi:4x1 hibrido:2x4"}
MEDE=../comum/mede.sh

for s in $STACKS; do for o in $OPTS; do
    [ -x "bin/$s-$o/hibrido" ] || { echo "ERRO: falta bin/$s-$o (compile a stack $s)" >&2; exit 1; }
done; done
[ -f "$ENTRADA" ] || { echo "ERRO: falta $ENTRADA (rode 'make entradas' em ../desafio-hibrido)" >&2; exit 1; }

# protocolo: governador performance e turbo desligado (o reboot desfaz os dois)
gov=$(cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort -u)
turbo=$(cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null || echo "?")
if [ -z "${CHECA:-}" ] && { [ "$gov" != performance ] || [ "$turbo" != 1 ]; }; then
    echo "ERRO: governador=$gov no_turbo=$turbo (precisa performance e 1). Veja REGISTRO, Protocolo." >&2
    exit 1
fi

if [ -n "${CHECA:-}" ]; then
    export ARQ=$ENT/pequena.txt
    for s in $STACKS; do
        for c in "mpi 4 1" "hibrido 2 4"; do
            set -- $c
            prepara "$s" O2 "$1" "$2" "$3"
            echo "== $s $1 $2x$3"
            "${CMD[@]}" 2>&1 | grep -iE "bound|binding|affinity|pin| total [0-9]" \
                | sed -E 's/^.*\] //; s/thread 0x[0-9a-f]+ //' | sort
        done
    done
    exit 0
fi

echo "== início $(date '+%H:%M')"
for c in $CONFIGS; do
    prog=${c%%:*}; rt=${c#*:}; r=${rt%x*}; t=${rt#*x}
    for o in $OPTS; do
        echo "== $prog ${r}x$t $o"
        top -bn1 -o %CPU | sed -n "8,10p"   # quem mais usa CPU agora
        for s in $STACKS; do
            prepara "$s" "$o" "$prog" "$r" "$t"
            STACK=$s-$o FLAGS=$o "$MEDE" "$prog" "$r" "$t" "${CMD[@]}"
        done
    done
done
echo "fim: $(date '+%H:%M')"
