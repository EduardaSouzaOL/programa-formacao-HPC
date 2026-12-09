#!/bin/bash
# mede_fase3.sh - fase 3 (híbrido MPI+OpenMP): mede a serial e o híbrido em várias
# combinações de R processos × T threads, nativo e Docker alternados em cada
# configuração, com os MESMOS binários (compilados no contêiner). Usa ../comum/mede.sh.
#
#   4 núcleos, 1 thread por núcleo:  1x4  2x2  4x1
#   8 CPUs lógicas (hyperthreading): 1x8  2x4  4x2  8x1
#
# uso (de dentro de desafio-hibrido):
#   CHECA=1 ./mede_fase3.sh             só mostra onde cada rank e thread ficou preso
#   ./mede_fase3.sh 2>&1 | tee medicao.log
# Variáveis: REPS=30  SAIDA=resultados.csv  FASES=fases.csv  CONFIGS="1x4 2x2 ..."
set -u
cd "$(dirname "$0")"

export REPS=${REPS:-30}
export SAIDA=${SAIDA:-resultados.csv}
export FASES=${FASES:-fases.csv}
CONFIGS=${CONFIGS:-"1x4 2x2 4x1 1x8 2x4 4x2 8x1"}
CHECA=${CHECA:-}
MEDE=../comum/mede.sh
G=entradas/grande.txt
DOCKER=(docker run --rm -i --cap-add=SYS_NICE -u "$(id -u):$(id -g)" -v "$PWD":/work -w /work mpi)
NAT=gcc15-ompi5-nativo
DOC=gcc15-ompi5-docker
NUCLEOS=$(lscpu -p=socket,core | grep -v '^#' | sort -u | wc -l)

for b in letters hibrido-letters; do
    [ -x "$b" ] || { echo "ERRO: falta ./$b (rode o passo de compilação)" >&2; exit 1; }
done
[ -f "$G" ] || { echo "ERRO: falta $G (rode 'make entradas')" >&2; exit 1; }

# monta o mpirun de uma configuração R x T em MPI=( ... )
#   R*T <= núcleos: cada rank ganha T núcleos inteiros, uma thread por núcleo
#   R*T >  núcleos: cada rank ganha núcleos/R núcleos, duas threads por núcleo;
#                   com T = 1 (só MPI), um rank por CPU lógica
monta() {
    local r=$1 t=$2
    if [ $((r*t)) -le "$NUCLEOS" ]; then
        MPI=(mpirun --map-by "slot:PE=$t" --bind-to core
             -x OMP_NUM_THREADS="$t" -x OMP_PLACES=cores -x OMP_PROC_BIND=close)
    elif [ "$t" -eq 1 ]; then
        MPI=(mpirun --use-hwthread-cpus --map-by hwthread --bind-to hwthread
             -x OMP_NUM_THREADS=1)
    else
        MPI=(mpirun --map-by "slot:PE=$((NUCLEOS/r))" --bind-to core
             -x OMP_NUM_THREADS="$t" -x OMP_PLACES=threads -x OMP_PROC_BIND=close)
    fi
    MPI+=(-np "$r")
}

if [ -n "$CHECA" ]; then
    for c in $CONFIGS; do
        r=${c%x*}; t=${c#*x}; monta "$r" "$t"
        echo "== $c: ${MPI[*]}"
        "${MPI[@]}" --report-bindings -x OMP_DISPLAY_AFFINITY=TRUE \
            ./hibrido-letters entradas/pequena.txt 2>&1 >/dev/null \
            | grep -E "bound|affinity|total" | sed -E 's/^.*\] //; s/thread 0x[0-9a-f]+ //' | sort
    done
    exit 0
fi

echo "== serial"
top -bn1 -o %CPU | sed -n "8,10p"
STACK=$NAT "$MEDE" serial 1 1 ./letters
STACK=$DOC "$MEDE" serial 1 1 "${DOCKER[@]}" ./letters

for c in $CONFIGS; do
    r=${c%x*}; t=${c#*x}; monta "$r" "$t"
    echo "== hibrido $c"
    top -bn1 -o %CPU | sed -n "8,10p"   # quem mais usa CPU agora
    STACK=$NAT "$MEDE" hibrido "$r" "$t" "${MPI[@]}" ./hibrido-letters "$G"
    STACK=$DOC "$MEDE" hibrido "$r" "$t" "${DOCKER[@]}" "${MPI[@]}" ./hibrido-letters "$G"
done
echo "fim: $(date '+%H:%M')"
