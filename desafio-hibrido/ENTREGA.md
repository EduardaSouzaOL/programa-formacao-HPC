# Projeto híbrido MPI+OpenMP: histograma de letras

Autora: Maria Eduarda S Oliveira (Duda) · CESAR School · Formação HPC 2026/2027
Data: 09/12/2026, Ubuntu nativo. Decisões e incidentes: `../REGISTRO.md`.

## Como usar

```bash
docker build --network=host -t mpi .                                            # mesma imagem do desafio MPI
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/work -w /work mpi make        # binários usados nos dois lados
make entradas                     # gera entradas/{pequena,media,grande}.txt e confere SHA-256
./confere.sh                      # valida contra a serial (várias combinações R×T)
CHECA=1 ./mede_fase3.sh           # mostra onde cada rank e cada thread ficou preso
./mede_fase3.sh 2>&1 | tee medicao.log    # nativo e Docker alternados, 30 repetições
python3 ../comum/analise.py resultados.csv
```

Execução: `mpirun -np R -x OMP_NUM_THREADS=T ./hibrido-letters entradas/grande.txt`. A linha de
tempos (saída de erro) termina com a configuração que de fato rodou:

```
ler 0.040 contar 0.287 combinar 0.004 total 0.327 (ranks 4, threads 1)
```

## O código

`hibrido-letters.c` parte da minha versão `arquivo` do desafio MPI, a mais rápida lá, e muda três
coisas:

- **Dentro do processo:** `make_hist()` divide o pedaço do rank entre as threads com
  `reduction(+:nlet)` e `reduction(+:hist[:ALPHA_LEN])`, a melhor versão do desafio OpenMP.
- **Entre processos:** igual à `arquivo`. Cada rank lê só o seu pedaço com `fseeko`, e os
  histogramas se juntam com `MPI_Reduce`.
- **Threads e MPI:** só a thread principal chama MPI, então basta `MPI_THREAD_FUNNELED`. O programa
  pede esse nível com `MPI_Init_thread` e aborta se a biblioteca não oferecer.

A leitura do pedaço continua numa thread só, dentro de cada rank. Isso é de propósito, e é o que
os resultados mostram (ver Análise 1).

## Afinidade

| R×T | `mpirun` | OpenMP | onde fica |
| --- | --- | --- | --- |
| 1×4, 2×2, 4×1 | `--map-by slot:PE=T --bind-to core` | `OMP_PLACES=cores`, `close` | uma thread por núcleo físico |
| 1×8, 2×4, 4×2 | `--map-by slot:PE=4/R --bind-to core` | `OMP_PLACES=threads`, `close` | duas threads por núcleo (hyperthreading) |
| 8×1 | `--use-hwthread-cpus --map-by hwthread --bind-to hwthread` | — | um rank por CPU lógica |

Conferido com `--report-bindings` e `OMP_DISPLAY_AFFINITY` (`CHECA=1 ./mede_fase3.sh`), no nativo e
no Docker: em todas as configurações, ranks em núcleos separados e threads em CPUs diferentes.

## Validação

`confere.sh` compara com a serial na entrada média com R×T = 1×1, 1×4, 2×2, 4×1, 2×4, 4×2 e 3×3 (3
não divide o texto), arquivo vazio (4×2), `abc` com 4×2 e 2×8 (menos letras que threads) e a entrada
pequena. Além do `diff`, confere se a configuração impressa é a pedida. **`falhas: 0`** no nativo e
no Docker.

## Ambiente e protocolo

Mesmos do desafio MPI: i7-11390H (4 núcleos, 8 lógicos), Ubuntu 26.04.1, GCC 15.2, Open MPI 5.0.10,
governador `performance`, turbo desligado, navegador fechado, Docker com `--cap-add=SYS_NICE`. 1
aquecimento + 30 repetições, nativo e Docker alternados, mesmos binários, mediana com IQR. Dados:
`resultados.csv`, `fases.csv`, `medicao.log`, `tabela.csv`, `speedup.png`.

## Resultados (entrada grande)

Serial: 1,051 s (nativo) e 1,053 s (Docker). Mediana em segundos; S = T_serial / T.

| R×T | Docker: ler | contar | total | S | IQR | nativo: contar | total | S |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1×4 | 0,120 | 0,270 | 0,391 | 2,69 | 1,0% | 0,269 | 0,382 | 2,75 |
| 2×2 | 0,068 | 0,272 | 0,340 | 3,10 | 1,2% | 0,323 | 0,382 | 2,75 |
| 4×1 | 0,040 | 0,287 | 0,327 | 3,22 | 1,5% | 0,327 | 0,357 | 2,94 |
| 1×8 | 0,119 | 0,197 | 0,316 | 3,33 | 10,1% | 0,211 | 0,323 | 3,25 |
| 2×4 | 0,067 | 0,194 | **0,261** | **4,03** | 4,0% | 0,285 | 0,341 | 3,08 |
| 4×2 | 0,040 | 0,237 | 0,275 | 3,82 | 11,7% | 0,262 | **0,292** | **3,61** |
| 8×1 | 0,027 | 0,234 | **0,260** | **4,04** | 10,9% | 0,262 | 0,313 | 3,36 |

**Qualidade.** No Docker, as configurações de 4 e o 2×4 ficaram com IQR ≤ 4%. As outras de 8
ficaram entre 9 e 12%, nativo e Docker, como no OpenMP: com todas as CPUs lógicas ocupadas,
qualquer atividade do sistema atrapalha. Uma execução nativa falhou sem mensagem (1×4, repetição 23).

## Análise

**1. Qual combinação é melhor com 4 núcleos? Por quê?** O 4×1 (0,327 s), seguido do 2×2 (0,340) e
do 1×4 (0,391). A conta é a mesma nas três: `contar` fica entre 0,27 e 0,29 s. O que muda é a
leitura do arquivo, que é serial dentro de cada rank: com 1 processo, uma thread lê os 256 MiB
(0,12 s), e com 4 processos cada um lê 64 MiB ao mesmo tempo (0,04 s). É Amdahl de novo, agora
dentro do processo. Para o 1×4 empatar, a leitura teria que ser paralela entre as threads também.

**2. Hyperthreading.** Com 8 threads em 4 núcleos, `contar` cai de 17 a 29% em relação à mesma
distribuição com 4 (por exemplo, 2×2 → 2×4: 0,272 → 0,194 s), coerente com o OpenMP, em que o
tempo caiu 30% (0,282 → 0,198 s). O melhor resultado da noite é o 2×4 no Docker:
0,261 s, speedup 4,03, com IQR de 4%. O 8×1 empata na mediana (0,260 s), mas com IQR de 11%.

**3. Comparação com as fases anteriores.**

- O `contar` do 2×4 (0,194 s) é igual ao `make_hist()` do OpenMP com 8 threads (0,198 s). A
  diferença de tempo total entre o híbrido e o OpenMP é toda leitura, que o OpenMP não mede.
- O 4×1 do Docker (0,327 s) reproduz a `arquivo` com 4 processos do desafio MPI (0,323 s), medida
  cerca de 40 minutos antes, em outra execução: o protocolo é reprodutível entre sessões.

**4. A penalidade do nativo com vários processos.** No 1×4, que tem um processo só, o `contar`
nativo é igual ao do Docker (0,269 contra 0,270 s). A partir de 2 processos, o nativo fica mais
lento (2×2: 0,323 contra 0,272 s; 2×4: 0,285 contra 0,194 s). Isso confirma o padrão visto no MPI e
no OpenMP: a penalidade aparece quando há vários processos no host, e não dentro do contêiner. A
causa segue em aberto (ver `../desafio-mpi/ENTREGA.md`).

**5. O híbrido vale a pena aqui?** Numa máquina só, com 4 núcleos, ele não supera o melhor MPI puro
com hyperthreading (8×1: 0,260 s, igual ao 2×4). A vantagem do híbrido aparece em cluster: menos
processos por nó significa menos mensagens e menos cópias do que for compartilhado por nó, e as
threads dividem a memória do nó sem copiar. O 2×4 empatar com o 8×1 usando 4 vezes menos
processos é o indício disso nesta escala.
