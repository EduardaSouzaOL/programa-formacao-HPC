# comandos.sh - incluído por confere_stacks.sh e mede_stacks.sh (não roda sozinho).
# Monta, em CMD=( ... ), o comando completo de um programa numa stack:
#   prepara STACK OPT PROGRAMA [R T]
#   STACK    gcc | oneapi | llvm
#   OPT      O2 | O3 | nativo | fast     (binários em bin/STACK-OPT/)
#   PROGRAMA serial | omp (1 processo, T threads) | mpi (R processos) | hibrido (R × T)
# Os programas MPI leem o arquivo $ARQ (padrão: entrada grande).
# Com CHECA=1, o mpirun também mostra onde cada processo e thread ficou preso.
# Com LOCAL=1 roda sem Docker (só para testar os scripts com a stack gcc).

RAIZ=$(cd .. && pwd)
ENT=../desafio-hibrido/entradas
ARQ=${ARQ:-$ENT/grande.txt}

# O -i (repassar o stdin) só vai para serial e OpenMP, que leem o texto pelo stdin.
# As versões MPI abrem o arquivo pelo nome; com -i, o mpirun do Intel MPI encaminha
# o stdin redirecionado ao rank 0, que nunca o lê, e a execução trava. Sem -i nas
# duas stacks, para a comparação continuar justa.
docker_de() {   # docker_de STACK [VAR=valor ...]: variáveis de ambiente para o contêiner
    local s=$1 v stdin=-i; shift
    [ "${SEM_STDIN:-}" ] && stdin=
    if [ -n "${LOCAL:-}" ]; then DOCK=(env "$@"); return; fi
    DOCK=(docker run --rm $stdin --cap-add=SYS_NICE --shm-size=1g -u "$(id -u):$(id -g)"
          -v "$RAIZ":/work -w /work/desafio-stack)
    for v in "$@"; do DOCK+=(-e "$v"); done
    DOCK+=("stack-$s")
}

prepara() {
    local s=$1 o=$2 prog=$3 r=${4:-1} t=${5:-1}
    local b=bin/$s-$o
    local ver=() dbg=()
    if [ -n "${CHECA:-}" ]; then
        case $s in
            gcc)    ver=(--report-bindings -x OMP_DISPLAY_AFFINITY=TRUE) ;;
            oneapi) ver=(-genv I_MPI_DEBUG=4 -genv OMP_DISPLAY_AFFINITY=TRUE) ;;
            llvm)   ver=(-genv OMP_DISPLAY_AFFINITY TRUE); dbg=(HYDRA_TOPO_DEBUG=1) ;;
        esac
    fi
    case $prog in
        serial)
            docker_de "$s"
            CMD=("${DOCK[@]}" "$b/letters") ;;
        omp)
            # até 4 threads: uma por núcleo físico; acima disso, as 8 CPUs lógicas
            local pl=cores; [ "$t" -gt 4 ] && pl=threads
            docker_de "$s" OMP_NUM_THREADS="$t" OMP_PLACES="$pl" OMP_PROC_BIND=close
            CMD=("${DOCK[@]}" "$b/${VAR_OMP:-omp-reduction}") ;;
        mpi)   # um processo por núcleo físico
            SEM_STDIN=1 docker_de "$s" "${dbg[@]}"
            if [ "$s" = gcc ]; then
                CMD=("${DOCK[@]}" mpirun "${ver[@]}" --bind-to core -np "$r" "$b/mpi-arquivo" "$ARQ")
            elif [ "$s" = llvm ]; then
                CMD=("${DOCK[@]}" mpirun "${ver[@]}" -bind-to core -np "$r" "$b/mpi-arquivo" "$ARQ")
            else
                CMD=("${DOCK[@]}" mpirun "${ver[@]}" -genv I_MPI_PIN_DOMAIN=core -np "$r" "$b/mpi-arquivo" "$ARQ")
            fi ;;
        hibrido)   # R processos; cada um com T threads em 8/R CPUs lógicas vizinhas
            SEM_STDIN=1 docker_de "$s" "${dbg[@]}"
            if [ "$s" = gcc ]; then
                CMD=("${DOCK[@]}" mpirun "${ver[@]}" --map-by "slot:PE=$((4/r))" --bind-to core
                     -x OMP_NUM_THREADS="$t" -x OMP_PLACES=threads -x OMP_PROC_BIND=close
                     -np "$r" "$b/${VAR_HIB:-hibrido}" "$ARQ")
            elif [ "$s" = llvm ]; then   # MPICH (hydra): core:N = N núcleos físicos por processo
                CMD=("${DOCK[@]}" mpirun "${ver[@]}" -bind-to "core:$((4/r))"
                     -genv OMP_NUM_THREADS "$t" -genv OMP_PLACES threads -genv OMP_PROC_BIND close
                     -np "$r" "$b/${VAR_HIB:-hibrido}" "$ARQ")
            else
                CMD=("${DOCK[@]}" mpirun "${ver[@]}" -genv I_MPI_PIN_DOMAIN="$((8/r))" -genv I_MPI_PIN_ORDER=compact
                     -genv OMP_NUM_THREADS="$t" -genv OMP_PLACES=threads -genv OMP_PROC_BIND=close
                     -np "$r" "$b/${VAR_HIB:-hibrido}" "$ARQ")
            fi ;;
    esac
}
