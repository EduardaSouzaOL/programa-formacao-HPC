# Desafio MPI: histograma de letras, implementação

Autora: Maria Eduarda S Oliveira (Duda) · CESAR School · Formação HPC 2026/2027
Primeira versão: 26/11/2026 (notebook, WSL2 + Docker Desktop). Medições refeitas em 09/12/2026 no Ubuntu nativo.
Decisões e incidentes da remedição: `../REGISTRO.md`. Resultados do notebook: `resultados-notebook/`.

## Como usar

```bash
make                    # compila letters (serial) e gerar_texto
make entradas           # gera entradas/{pequena,media,grande}.txt e confere SHA-256
make versoes            # compila as 3 versões MPI
./confere.sh            # valida as versões contra a serial

docker build --network=host -t mpi .
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/work -w /work mpi make all versoes   # binários usados nos dois lados
./mede_fase2.sh 2>&1 | tee medicao.log      # nativo e Docker alternados, 30 repetições, p = 1, 2, 4
python3 ../comum/analise.py resultados.csv  # tabela.csv + speedup.png
```

`mpi-letters-coletivas` e `mpi-letters-p2p` leem a entrada padrão. `mpi-letters-arquivo`
recebe o nome do arquivo por argumento: `mpirun -np 4 ./mpi-letters-arquivo entradas/grande.txt`.

Todas escrevem o histograma na saída padrão e uma linha de tempos na saída de erro, com o
maior tempo entre os processos em cada fase (`MPI_Reduce` com `MPI_MAX`):

```
distribuir 0.037140 contar 0.076838 combinar 0.019545 total 0.100451
```

Na versão `arquivo`, a primeira fase se chama `ler`. O `mede.sh` grava o total em
`resultados.csv` e as fases em `fases.csv`. Os antigos `mede.sh` e `analise.py` desta pasta
são os do notebook e ficaram só como registro.

## Versões implementadas

Cada arquivo parte de `letters.c` e muda só o `main()`. `make_hist()`, `print_hist()` e
`read_all()` são os mesmos da serial. O cabeçalho GPLv3 e `COPYING` foram preservados.

| Arquivo | Distribuir | Combinar |
| --- | --- | --- |
| `mpi-letters-coletivas.c` | `MPI_Bcast` do tamanho + `MPI_Scatterv` | `MPI_Reduce` |
| `mpi-letters-p2p.c` | `MPI_Send`/`MPI_Recv` do tamanho e dos pedaços, um rank por vez | `MPI_Recv` com `MPI_ANY_SOURCE` e soma no rank 0 |
| `mpi-letters-arquivo.c` (minha) | cada rank lê o seu pedaço do arquivo com `fseeko` | `MPI_Reduce` |

A divisão é a mesma nas três: `meu_n = n / p + (rank < n % p)`, então o resto vai para os
primeiros ranks, uma letra para cada, e nenhum byte fica de fora.

Detalhes:

- Os `count` e deslocamentos do `Scatterv` e do `Send` são `int`. O rank 0 confere se a
  entrada cabe em `INT_MAX` (a grande tem 268.435.456 bytes) e aborta se não couber.
- `malloc(meu_n > 0 ? meu_n : 1)`: com o arquivo vazio, `malloc(0)` pode devolver `NULL`.
- Na p2p, o pedaço do rank 0 não viaja (ele conta direto em `text`), e o total de letras
  vai na mesma mensagem do histograma, na posição 26. Tags diferentes para tamanho, pedaço
  e histograma. Não há risco de deadlock: o rank 0 só manda e depois só recebe, e os
  outros fazem o contrário.
- Na `arquivo`, o tamanho vem de `ftello` no rank 0 e vai por `MPI_Bcast` como
  `long long`/`MPI_LONG_LONG`, então não há limite de 2 GB.

**Por que escolhi ler direto do arquivo.** Nas outras duas versões, o rank 0 lê o texto
inteiro e manda cada pedaço: essa é a parte serial que não encolhe com p. Na minha versão,
cada processo lê só o que vai contar, e nenhum guarda o texto inteiro, que é o que seria
preciso com o texto espalhado em várias máquinas.

**Comparação justa.** Nas versões `coletivas` e `p2p`, a leitura (`read_all`) fica fora do
tempo, como pede o enunciado. Na `arquivo`, ler é o próprio jeito de distribuir, então
entra no tempo: ela sai em desvantagem.

## Contêiner

- `Dockerfile`: `ubuntu:26.04`, GCC 15.2 e Open MPI 5.0.10, as mesmas versões do host, com
  `OMPI_ALLOW_RUN_AS_ROOT`. Construído com `--network=host` (o DNS do host só responde por
  IPv6, e a rede padrão do Docker não tem IPv6).
- Na medição, o contêiner roda com `--cap-add=SYS_NICE`: sem essa permissão, o seccomp do
  Docker bloqueia `mbind`/`set_mempolicy` e o `mpirun --bind-to core` aborta.
- `mpi.def` (Apptainer) ficou como no notebook (`ubuntu:24.04`, Open MPI 4.1.6) e não foi
  usado nesta medição.

## Validação

`confere.sh` compara com `diff` a saída de cada versão com a da serial: entrada média com
p = 1, 2, 3, 4, 8 (3 não divide o texto), arquivo vazio com 4 processos, `abc` com 4 e 8
processos (menos letras que processos) e a entrada pequena com 1 processo. **`falhas: 0`**,
no nativo e no Docker.

## Ambiente da medição

| Item | Valor |
| --- | --- |
| CPU | Intel Core i7-11390H (Tiger Lake, notebook): 4 núcleos físicos, 8 lógicos, um nó NUMA |
| Sistema | Ubuntu 26.04.1 LTS nativo, kernel 7.0.0-42, 14 GiB |
| Compilador | GCC 15.2.0 com `mpicc` (Open MPI 5.0.10), `-std=c99 -Wall -Wextra -Wpedantic -O2` |
| Contêiner | Docker Engine 29.1.3, imagem `mpi` (mesmos GCC e Open MPI) |
| Energia | governador `performance`, turbo desligado (`no_turbo = 1`), na tomada |
| Execução | `mpirun --bind-to core` (ranks 0 a 3 nos núcleos 0 a 3, conferido com `--report-bindings`) |
| Entrada | `entradas/grande.txt` (256 MiB, SHA-256 conferido), em disco local |

**Protocolo** (decidido antes de medir): 1 aquecimento + 30 repetições por configuração,
nativo e Docker alternados, mesmos binários; mediana com IQR; critério IQR/mediana ≤ 5%.
Dados: `resultados.csv`, `fases.csv`, `medicao.log` (com os 3 processos que mais usavam CPU
no início de cada configuração), `tabela.csv`, `speedup.png`, `ambiente.txt`.

**Medição descartada (v1).** A primeira passada (`resultados-v1.csv`) tinha tempos saltando
entre dois patamares em blocos de repetições seguidas (por exemplo, `arquivo` com 4
processos: 0,33 s nas repetições 1 a 8 e 0,72 s da 9 em diante). Causa: uma aba do Firefox
usando meio núcleo durante os 25 minutos. Com `--bind-to core` e 4 processos, cada rank tem
um núcleo, e quem dividir o núcleo com outro programa atrasa o trabalho todo. A v2 foi
feita com o navegador fechado.

## Resultados (nativo, entrada grande)

T_serial (`letters`, mediana de `make_hist()`) = **1,055 s**.

Mediana das fases e do total em segundos; S = T_serial / T(p); E = S / p. Em cada fase vale
o processo mais lento, e os máximos podem vir de processos diferentes.

| versão | p | distribuir | contar | combinar | T(p) | S | E |
| --- | --- | --- | --- | --- | --- | --- | --- |
| coletivas | 1 | 0,118 | 1,073 | 0,000 | 1,192 | 0,88 | 0,88 |
| coletivas | 2 | 0,118 | 0,538 | 0,000 | 0,655 | 1,61 | 0,81 |
| coletivas | 4 | 0,131 | 0,322 | 0,062 | 0,430 | 2,46 | 0,61 |
| p2p | 1 | 0,000 | 1,056 | 0,000 | 1,056 | 1,00 | 1,00 |
| p2p | 2 | 0,055 | 0,528 | 0,000 | 0,584 | 1,81 | 0,90 |
| p2p | 4 | 0,096 | 0,325 | 0,008 | 0,394 | 2,68 | 0,67 |
| arquivo (minha) | 1 | 0,112 | 1,074 | 0,000 | 1,187 | 0,89 | 0,89 |
| arquivo (minha) | 2 | 0,057 | 0,535 | 0,002 | 0,592 | 1,78 | 0,89 |
| arquivo (minha) | 4 | 0,032 | 0,299 | 0,018 | **0,330** | **3,20** | 0,80 |

**Qualidade.** 16 das 20 configurações (nativo e Docker) ficaram com IQR/mediana ≤ 5%. As 4
acima são todas nativas: `coletivas` com 2 (5,3%) e as três com 4 processos (8,4% a 11,0%).
Uma das 600 execuções medidas falhou sem mensagem (`arquivo`, nativo, p = 4, repetição 24),
e essa mediana usa 29 valores.

**Complemento: 8 processos** (medido depois, `resultados-p8.csv` e `fases-p8.csv`; 8 processos em 8
CPUs lógicas com `--use-hwthread-cpus --map-by hwthread --bind-to hwthread`; 30 repetições; nenhuma
falha). Mediana em segundos:

| versão | Docker: distribuir | contar | combinar | total | IQR | nativo: total | IQR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| coletivas | 0,244 | 0,228 | 0,197 | 0,464 | 19,8% | 0,490 | 14,5% |
| p2p | 0,208 | 0,208 | 0,000 | 0,410 | 3,7% | 0,556 | 20,8% |
| arquivo (minha) | 0,026 | 0,228 | 0,029 | **0,254** | 5,7% | 0,313 | 20,0% |

## Análise

**1. Onde está o tempo? Quando a comunicação domina?** A conta escala perfeitamente:
`contar` cai de 1,07 s para 0,54 s e 0,27 s (no Docker, onde não há a penalidade descrita
abaixo). Toda a perda está em mover dados, e cada versão perde de um jeito:

- `coletivas`: `distribuir` fica em 0,12 s para qualquer p. O rank 0 sempre copia os
  256 MiB, inclusive o próprio pedaço, que o `Scatterv` copia de `text` para `meu`. Por isso
  ela é 13% mais lenta que a serial com 1 processo. Com 4 processos, distribuir já é um
  terço do tempo: Amdahl de novo.
- `p2p`: o pedaço do rank 0 não viaja, então com 1 processo ela empata com a serial.
  `distribuir` cresce com p (0,055 e 0,096 s), porque o rank 0 manda (p−1)/p do texto,
  um rank por vez.
- `arquivo`: `ler` *encolhe* com p (0,112, 0,057 e 0,032 s), porque cada rank lê só o seu
  pedaço, em paralelo, do cache de páginas. Não há fase serial de distribuição.

O `combinar` da `coletivas` com 4 processos (0,06 s) não é custo de somar 26 inteiros. O
`Scatterv` entrega os pedaços em sequência: o primeiro rank a receber termina de contar
antes e espera os outros dentro do `MPI_Reduce`, e essa espera aparece como combinar. Na
p2p, o rank 0 só conta o próprio pedaço depois de mandar todos, então os histogramas já
chegaram quando ele vai recebê-los.

**2. MPI ou OpenMP?** OpenMP, por pouco nesta máquina: `reduction` com 4 threads levou
0,282 s, contra 0,330 s da melhor versão MPI (`arquivo`) e 0,394 s da p2p. Com 8, 0,198 s
contra 0,254 s (`arquivo`, Docker). A `contar` do MPI
com 4 processos (0,27 s no Docker) é igual ao `make_hist()` inteiro do OpenMP com 4 threads.
A diferença é mover o texto: as threads leem o mesmo `text` na memória, e os processos
precisam receber uma cópia ou ler o arquivo. No notebook a diferença era quase 2×, porque lá
a distribuição custava 0,4 a 0,5 s.

**3. A p2p é mais lenta que a de coletivas?** Não: foi mais rápida com 1, 2 e 4 processos
(0,394 contra 0,430 s com 4), como no notebook. Motivos: o pedaço do rank 0 não é copiado, e
o `Scatterv` do Open MPI entre processos da mesma máquina também manda um pedaço de cada vez,
então a coletiva não ganha uma árvore. Ela é mais curta e mais difícil de errar, mas aqui não
é mais rápida.

**4. `--report-bindings`.** Com `--bind-to core`, os 4 ranks vão para os núcleos 0 a 3, no
nativo e no contêiner. No contêiner isso exigiu `--cap-add=SYS_NICE` (ver Contêiner). O
comportamento padrão sem `--bind-to core` foi observado no notebook, com Open MPI 4.1.6
(`testes-mpirun.txt`): 2 processos presos a núcleos, 4 presos ao socket. *Não refeito com o
Open MPI 5.*

**5. Mais processos que núcleos.** Com 8 processos em 4 núcleos (`--use-hwthread-cpus`), a
resposta depende da versão (complemento acima, Docker):

- `arquivo`: **melhora** de 0,323 para 0,254 s (speedup 4,15, o melhor do MPI). `contar` cai
  com o hyperthreading (0,285 → 0,228 s), e `ler` continua encolhendo (0,040 → 0,026 s).
- `p2p` e `coletivas`: **pioram** (0,353 → 0,410 s e 0,390 → 0,464 s). `contar` também cai, mas
  `distribuir` dobra (0,088 → 0,208 s na p2p): o rank 0 manda 7 pedaços em sequência dividindo o
  núcleo com outro processo, e na `coletivas` o `combinar` (espera pelo último rank) sobe para
  0,197 s.

É a mesma conclusão do notebook para a p2p ("passar dos núcleos físicos não ajuda"), mas agora com
a condição: só não ajuda quando existe uma distribuição central. Sem ela, como na `arquivo`, o
hyperthreading rende como no OpenMP. Com 8 processos, a dispersão no nativo fica em 14 a 21%.

**6. Se o texto estivesse em 4 máquinas.** O código de coletivas e p2p não serve: o rank 0
precisaria ter o texto inteiro na memória e mandar tudo pela rede, que é mais lenta que a
memória compartilhada daqui. A versão `arquivo` é o caminho: cada processo lê só a sua parte,
do disco local ou de um sistema de arquivos paralelo, e só os 26 contadores viajam. Para 1 TB
eu mudaria ainda: contadores e `nlet` para `long long`, com `MPI_LONG_LONG` no `MPI_Reduce`
(um `int` estoura em 2^31 letras), e leitura em blocos de alguns MiB num laço, porque um
pedaço de 250 GB não cabe na memória. O `mpirun` passaria a usar `--hostfile`.

**7. Minha versão contra a de coletivas.** No notebook, ela foi a mais lenta, porque o arquivo
estava numa pasta do Windows montada no contêiner, lida a ≈ 128 MiB/s. Aqui, com o arquivo em
disco local e no cache, ela foi **a mais rápida com 2 e 4 processos** (0,330 contra 0,430 s
com 4, speedup 3,20), mesmo com a leitura dentro do tempo e as outras sem. A conclusão do
notebook se inverteu, e o motivo é o sistema de arquivos, não o código. Isso mostra que o
resultado de uma estratégia de E/S depende do ambiente onde ela roda.

## Contêiner contra nativo

Mesmos binários, mediana (razão = Docker / nativo):

| versão | p=1 | p=2 | p=4 |
| --- | --- | --- | --- |
| serial | 1,060 / 1,055 = 1,00 | | |
| coletivas | 1,194 / 1,192 = 1,00 | 0,654 / 0,655 = 1,00 | 0,390 / 0,430 = **0,91** |
| p2p | 1,058 / 1,056 = 1,00 | 0,584 / 0,584 = 1,00 | 0,353 / 0,394 = **0,90** |
| arquivo | 1,196 / 1,187 = 1,01 | 0,604 / 0,592 = 1,02 | 0,323 / 0,330 = 0,98 |

Com 1 e 2 processos, o contêiner não muda nada (≤ 2%). Com 4, o **nativo** ficou até 10% mais
lento e mais disperso (IQR de 8 a 11%, contra ≤ 2,5% no Docker). A diferença está na fase
`contar`, que é conta pura, sem MPI (0,32 s nativo, 0,27 s Docker). O que testei para explicar
(`coletivas`, p = 4, 30 repetições cada):

| hipótese | teste | resultado |
| --- | --- | --- |
| ordem (nativo sempre primeiro) | Docker, nativo, Docker, nativo | 0,390 / 0,430 / 0,390 / 0,424 s: não é a ordem |
| binding diferente | `--report-bindings` nos dois | iguais (ranks 0–3 nos núcleos 0–3) |
| ambiente do contêiner | nativo com `HWLOC_COMPONENTS=-gl LC_ALL=C` | 0,421 s: não muda |
| transporte diferente | `ompi_info` e `pml_base_verbose` | mesmos componentes; os dois escolhem `ob1`; nativo forçado em `ob1`: 0,418 s |

A causa continua em aberto. O suspeito principal é o agente de segurança institucional
(`ds_agent`/`ds_am`, que chegou a 72% de CPU durante a medição): ele monitora processos do host
e pode não acompanhar da mesma forma os processos dentro do contêiner. Não testei porque
desligar o antivírus de um PC institucional não é uma opção. O OpenMP com 4 threads não teve
essa penalidade (nativo 0,282 s, Docker 0,289 s), o que aponta para algo que afeta só
programas com vários processos.
