# patch-mede-valida.py - comum/mede.sh passa a recusar execuções erradas.
# Antes: uma execução que imprimia o tempo entrava no CSV mesmo com código de saída 1
# (o caso do icx -march=native: "ERRO: ... histograma soma 52642912", e o tempo valia).
# Depois: código != 0 é falha; com REF=arquivo, a saída padrão também tem que ser igual a ele.
import sys
arq = "comum/mede.sh"
s = open(arq, encoding="utf-8").read()
trocas = [
("""#   FASES=arquivo.csv   grava também as fases do MPI (distribuir ou ler, contar,
#                       combinar, total) quando o programa as imprime
""",
"""#   FASES=arquivo.csv   grava também as fases do MPI (distribuir ou ler, contar,
#                       combinar, total) quando o programa as imprime
#   REF=ref.out         saída padrão esperada (histograma da serial na MESMA entrada);
#                       uma execução com saída diferente conta como falha
#
# Uma execução só vale se imprimir o tempo E terminar com código 0 (os programas
# devolvem 1 quando o histograma não soma o total de letras).
"""),
("""    err=$(OMP_NUM_THREADS=$threads "$@" < "$ENTRADA" 2>&1 >/dev/null); rc=$?
    linha=$(echo "$err" | grep -E '(Execution time|total) [0-9.]+' | tail -1)
    t=$(echo "$linha" | sed -nE 's/.*(Execution time|total) ([0-9.]+).*/\\2/p')
    if [ -z "$t" ]; then""",
"""    saida=$(mktemp)
    err=$(OMP_NUM_THREADS=$threads "$@" < "$ENTRADA" 2>&1 >"$saida"); rc=$?
    difere=0
    if [ -n "${REF:-}" ] && ! cmp -s "$saida" "$REF"; then difere=1; fi
    rm -f "$saida"
    linha=$(echo "$err" | grep -E '(Execution time|total) [0-9.]+' | tail -1)
    t=$(echo "$linha" | sed -nE 's/.*(Execution time|total) ([0-9.]+).*/\\2/p')
    if [ -z "$t" ] || [ "$rc" -ne 0 ] || [ "$difere" -eq 1 ]; then"""),
]
for velho, novo in trocas:
    if s.count(velho) != 1:
        sys.exit("ERRO: trecho não encontrado: " + velho[:60])
    s = s.replace(velho, novo, 1)
open(arq, "w", encoding="utf-8").write(s)
print("ok", arq)
