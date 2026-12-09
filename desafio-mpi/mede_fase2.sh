#!/bin/bash
# mede_fase2.sh - fase 2 (MPI): mede serial e as três versões MPI com 1, 2 e 4
# processos, nativo e Docker alternados em cada configuração, com os MESMOS
# binários (compilados no contêiner). Usa ../comum/mede.sh.
#
# uso (de dentro de desafio-mpi):  ./mede_fase2.sh 2>&1 | tee medicao.log
# Variáveis: REPS=30  SAIDA=resultados.csv  FASES=fases.csv  PROCS="1 2 4"
set -u
cd "$(dirname "$0")"

export REPS=${REPS:-30}
export SAIDA=${SAIDA:-resultados.csv}
export FASES=${FASES:-fases.csv}
PROCS=${PROCS:-"1 2 4"}
MEDE=../comum/mede.sh
G=entradas/grande.txt
DOCKER=(docker run --rm -i --cap-add=SYS_NICE -u "$(id -u):$(id -g)" -v "$PWD":/work -w /work mpi)
MPI=(mpirun --bind-to core)
NAT=gcc15-ompi5-nativo
DOC=gcc15-ompi5-docker

for b in letters mpi-letters-coletivas mpi-letters-p2p mpi-letters-arquivo; do
    [ -x "$b" ] || { echo "ERRO: falta ./$b (rode o passo de compilação)" >&2; exit 1; }
done
[ -f "$G" ] || { echo "ERRO: falta $G (rode 'make entradas')" >&2; exit 1; }

echo "== serial"
top -bn1 -o %CPU | sed -n "8,10p"
STACK=$NAT "$MEDE" serial 1 1 ./letters
STACK=$DOC "$MEDE" serial 1 1 "${DOCKER[@]}" ./letters

for p in $PROCS; do
    for v in coletivas p2p arquivo; do
        arg=(); [ "$v" = arquivo ] && arg=("$G")
        echo "== $v p=$p"
        top -bn1 -o %CPU | sed -n "8,10p"   # quem mais usa CPU agora
        STACK=$NAT "$MEDE" "$v" "$p" 1 "${MPI[@]}" -np "$p" "./mpi-letters-$v" "${arg[@]}"
        STACK=$DOC "$MEDE" "$v" "$p" 1 "${DOCKER[@]}" "${MPI[@]}" -np "$p" "./mpi-letters-$v" "${arg[@]}"
    done
done
echo "fim: $(date '+%H:%M')"
