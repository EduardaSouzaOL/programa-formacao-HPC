# Desafio de stacks de software: histograma de letras

Autora: Maria Eduarda S Oliveira (Duda) · CESAR School · Formação HPC 2026/2027
Data: 10/12/2026 (texto revisado em 29/12/2026), Ubuntu nativo, i7-11390H (4 núcleos, 8 lógicos, AVX-512). Decisões e incidentes: `../REGISTRO.md`.

**Recomendação:** a configuração mais rápida medida foi a stack oneAPI (icx 2026.2.1 + libiomp5) com
`-O3`, na versão OpenMP com 8 threads: 0,194 s, speedup 5,43 contra a serial gcc -O2. Contra o gcc
`-O3` (0,210 s) a diferença é de 8%, um **empate** pelo critério de 10% deste trabalho. Definition
file: `Dockerfile.oneapi`, compilado com `make STACK=oneapi OPT=O3`. A escolha segura, sem depender do
oneAPI, é o gcc `-O2`. **Nunca** `-march=native` com o icx neste código: o resultado sai errado (seção 4).

O desafio foi adaptado pelo orientador: em vez do projeto do Encontro Zero, as stacks são comparadas
nos códigos dos desafios OpenMP, MPI e híbrido.

## Como usar

```bash
docker build --network=host -t stack-gcc    -f Dockerfile.gcc .
docker build --network=host -t stack-oneapi -f Dockerfile.oneapi .
docker build --network=host -t stack-llvm   -f Dockerfile.llvm .     # stack C, só validada
(cd ../desafio-hibrido && make entradas)     # gera os textos de entrada
D="docker run --rm -u $(id -u):$(id -g) -v $(cd .. && pwd):/work -w /work/desafio-stack"
$D stack-gcc    make STACK=gcc    todas      # bin/gcc-{O2,O3,nativo,fast}/
$D stack-oneapi make STACK=oneapi todas      # bin/oneapi-{O2,O3,nativo,fast}/
$D stack-llvm   make STACK=llvm   todas      # bin/llvm-{O2,O3,nativo,fast}/
./confere_stacks.sh                          # diferença numérica (32 combinações; 48 com STACKS="gcc oneapi llvm")
./valida_repetido.sh                         # o mesmo, repetido e com mais threads e processos
CHECA=1 ./mede_stacks.sh                     # afinidade de processos e threads
./mede_stacks.sh 2>&1 | tee medicao.log      # 30 repetições, recusa medir fora do protocolo
python3 matriz.py resultados.csv             # matriz em Markdown + matriz.csv (oficial: resultados-v2.csv)
```

O código não é copiado: o `Makefile` compila direto `../desafio-openmp/omp-letters-reduction.c`,
`../desafio-mpi/mpi-letters-arquivo.c`, `../desafio-hibrido/hibrido-letters.c` e `letters.c`. Também
compila as variantes `omp-local` e `hibrido-local`, sem `reduction` de vetor (seção 4); para usá-las nos
scripts: `VAR_OMP=omp-local VAR_HIB=hibrido-local`.

## 1. Dependências e stacks

Os três programas dependem só de compilador C99, MPI (`MPI_Init_thread` FUNNELED no híbrido,
`MPI_Reduce`), runtime OpenMP (`reduction` de vetor, `omp_get_wtime`) e libc (`fseeko`, `isalpha`,
`tolower`). Não usam BLAS/LAPACK, FFT nem outra biblioteca numérica.


| | Stack A: gcc | Stack B: oneapi |
| --- | --- | --- |
| Compilador | GCC 15.2.0 (`gcc`, `mpicc`) | Intel oneAPI DPC++/C++ 2026.2.1 (`icx`, `mpiicx`) |
| MPI | Open MPI 5.0.10 | Intel MPI 2021.19.2 |
| Runtime OpenMP | libgomp (`-fopenmp`) | libiomp5 (`-qopenmp`) |
| Base | `ubuntu:26.04` + apt | `ubuntu:26.04` + repositório apt da Intel |
| Definition file | `Dockerfile.gcc` | `Dockerfile.oneapi` |

As "bibliotecas" do desafio são aqui a implementação MPI e o runtime OpenMP: os contadores não
usam BLAS/LAPACK nem FFT. As duas mudam junto com a stack.

Uma terceira stack, **LLVM** (`Dockerfile.llvm`: clang 21.1.8, MPICH 4.3.2, libomp), foi montada depois da
medição oficial. Está validada (seção 4), mas **ainda não tem uma medição completa** (seção 9).

Versões medidas (as melhores de cada fase): serial; OpenMP `reduction` 1×8; MPI `arquivo` 4×1
(um processo por núcleo); híbrido 2×4. Tudo em Docker, nas duas stacks, para que a única diferença
seja a stack: sem instalar o oneAPI no PC institucional e longe da penalidade do MPI nativo vista
nas fases 2 e 3.

## 2. Flags e por quê

| Nome | Flags | Pergunta |
| --- | --- | --- |
| O2 | `-O2` | A base usada nas fases 1 a 3 |
| O3 | `-O3` | Otimização mais agressiva (desenrolar, vetorizar mais) ajuda? |
| nativo | `-O3 -march=native` | Usar o AVX-512 do i7-11390H ajuda? |
| fast | `-O3 -march=native -ffast-math` | Matemática rápida muda algo? (só as porcentagens são `float`) |

Todas com `-std=c99 -Wall -Wextra -Wpedantic`, sem avisos nas duas stacks.

## 3. Matriz de desempenho

`resultados-v2.csv`, 10/12, 13:44–14:07; 1 aquecimento + 30 repetições; governador `performance`,
turbo desligado; em cada célula, as 30 repetições do gcc e, em seguida, as 30 do oneAPI (em blocos, não intercaladas). Mediana em segundos (IQR/mediana) e
speedup contra a serial gcc -O2 (1,054 s). **✗ = resultado errado** (seção 4).

| Versão | Flags | gcc | oneapi |
| --- | --- | --- | --- |
| serial | O2 | 1,054 (0,5%) [1,00] | 1,013 (0,3%) [1,04] |
| serial | O3 | 1,102 (0,4%) [0,96] | 1,043 (0,2%) [1,01] |
| serial | nativo | 1,056 (0,3%) [1,00] | 1,520 (0,5%) [0,69] |
| serial | fast | 1,122 (0,8%) [0,94] | 1,526 (1,6%) [0,69] |
| OpenMP 1×8 | O2 | 0,224 (16,2%) [4,71] | 0,199 (5,0%) [5,29] |
| OpenMP 1×8 | O3 | 0,210 (7,8%) [5,02] | **0,194 (3,6%) [5,43]** |
| OpenMP 1×8 | nativo | 0,208 (9,6%) [5,06] | ✗ 0,343 (8,8%) |
| OpenMP 1×8 | fast | 0,216 (12,3%) [4,88] | ✗ 0,337 (5,1%) |
| MPI 4×1 | O2 | 0,297 (0,6%) [3,55] | 0,289 (2,2%) [3,65] |
| MPI 4×1 | O3 | 0,299 (4,6%) [3,53] | 0,315 (6,1%) [3,35] |
| MPI 4×1 | nativo | 0,529 (35,1%) [1,99] | 0,505 (11,3%) [2,09] |
| MPI 4×1 | fast | 0,311 (1,4%) [3,39] | 0,500 (6,9%) [2,11] |
| híbrido 2×4 | O2 | 0,256 (1,8%) [4,11] | 0,252 (10,4%) [4,19] |
| híbrido 2×4 | O3 | 0,261 (3,7%) [4,04] | 0,247 (8,1%) [4,27] |
| híbrido 2×4 | nativo | 0,270 (17,1%) [3,91] | ✗ 0,349 (10,1%) |
| híbrido 2×4 | fast | 0,255 (3,7%) [4,14] | ✗ 0,346 (9,9%) |

A serial passou no critério em todas as células (IQR ≤ 1,6%). Nas paralelas, 15 de 24 células
ficaram acima de 5%: execuções de 0,2–0,3 s sentem qualquer outro processo (navegador e Slack ainda
estavam abertos, e os agentes institucionais `ds_agent`/`vls_am` aparecem no `top`). Por isso,
diferenças abaixo de ~10% entre células paralelas são tratadas como empate. A célula MPI gcc nativo
é bimodal (22 execuções em ~0,53 s e 8 em ~0,33 s, ver `medicao-v2.log`): interferência, não flag.

### O que o cronômetro mede

As versões não cronometram a mesma coisa:

| Versão | Tempo medido |
| --- | --- |
| serial | só `make_hist()`; a leitura do arquivo fica fora |
| OpenMP | só `make_hist()`, que aqui inclui um `strlen()` serial do texto; a leitura fica fora |
| MPI `arquivo` e híbrido | leitura do pedaço de cada processo + contagem + `MPI_Reduce` |

Comparar **stacks e flags dentro da mesma versão** é justo. Comparar versões entre si não é: no híbrido
2×4 da fase 3 (gcc -O2, Docker), a leitura foi 0,067 dos 0,261 s, e a contagem sozinha levou 0,194 s, perto
do OpenMP. Pelo mesmo motivo, o speedup do MPI e do híbrido, calculado contra uma serial que não conta a
leitura, sai menor do que seria contando a mesma coisa nos dois lados.

### O que a matriz mostra

- **Stack, com -O2/-O3:** na serial, o oneAPI é 4 a 5% mais rápido, fora do ruído (IQR < 1%). No OpenMP
  com `-O3` ele fica 8% à frente (0,194 contra 0,210 s), empate pelo critério de 10%. Só o OpenMP `-O2`
  passa de 10% (11%, 0,199 contra 0,224 s), e ali o gcc teve IQR de 16,2%, então também não dá para
  afirmar uma vantagem. No MPI e no híbrido, empate (diferenças até 6%; no MPI `-O3` o gcc fica na frente).
- **Flags, no gcc:** nenhuma ajuda. Fora o MPI nativo (bimodal), O2, O3, nativo e fast ficam a menos de 8%
  um do outro, e o `-O3` deixa a serial 4,5% *mais lenta*. O laço é um acesso indexado a 26 contadores,
  um padrão difícil de acelerar com AVX-512.
- **Flags, no icx:** `-march=native` é o pior caso. A serial fica 50% mais lenta (1,520 contra 1,013 s), o
  MPI 75% mais lento, e o OpenMP e o híbrido saem **errados** e também mais lentos. Na serial, o icx
  vetoriza com detecção de conflito (`vpconflictd`); que essa instrução seja a causa da lentidão é
  hipótese, não medi as instruções.
- **`-ffast-math`:** nenhum ganho, como esperado num código de contagem inteira. No gcc, a serial ficou 6%
  mais lenta que com `nativo` (1,122 contra 1,056 s).
- **Melhor de cada versão:** serial oneapi O2 (1,013 s); OpenMP oneapi O3 (0,194 s); MPI oneapi O2
  (0,289 s, empatado com gcc O2); híbrido oneapi O3 (0,247 s, empatado com gcc).

### Escalabilidade (-O3)

`escala.csv` (14:14–14:21) mais os pontos de 8 threads e 4 processos de `resultados-v2.csv`. Speedup de
cada stack contra ela mesma com p = 1:

| p | OpenMP gcc | OpenMP oneapi | MPI gcc | MPI oneapi |
| --- | --- | --- | --- | --- |
| 1 | 1,091 s (1,00) | 1,098 s (1,00) | 1,183 s (1,00) | 1,175 s (1,00) |
| 2 | 0,553 s (1,97) | 0,559 s (1,97) | 0,591 s (2,00) | 0,585 s (2,01) |
| 4 | 0,284 s (3,84) | 0,290 s (3,79) | 0,299 s (3,95) | 0,315 s (3,74) |
| 8 | 0,210 s (5,20) | 0,194 s (5,66) | | |

Até 4 núcleos as stacks escalam praticamente igual: diferença de até 2% no OpenMP e no MPI com 2 processos
(IQR ≤ 1%), e de 5% no MPI com 4 processos, dentro do ruído (IQR de 4,6 e 6,1%). A diferença a favor do
oneAPI no OpenMP só aparece com 8 threads (hyperthreading), e é um empate pelo critério. Hipótese, não
medida: a libiomp5 distribui melhor o trabalho entre os dois threads de cada núcleo. Para essa
medição, o `comandos.sh` passou a usar `OMP_PLACES=cores` até 4 threads (uma por núcleo) e
`threads` acima disso.

## 4. Diferenças numéricas encontradas

`confere_stacks.sh` compara a saída inteira (26 contagens, porcentagens e total) de cada combinação,
na entrada média (64 MB), com a serial gcc -O2. **28 de 32 idênticas.** Em 17/12, já com a stack LLVM,
**44 de 48**: as 16 do clang são idênticas, e as 4 diferentes são as mesmas, todas do icx com AVX-512:

| Combinação | Total de letras | Soma do histograma |
| --- | --- | --- |
| oneapi nativo OpenMP | 57.170.256 (certo) | 52.642.912 (−7,9%) |
| oneapi nativo híbrido | 57.170.256 | 52.642.912 |
| oneapi fast OpenMP | 57.170.256 | 52.642.912 |
| oneapi fast híbrido | 57.170.256 | 52.642.912 |

`valida_repetido.sh` (17/12) repetiu 10 vezes cada uma das 156 configurações: 3 stacks, 4 conjuntos de flags, até
12 threads e 4 processos. **136 acertaram 10 de 10, e 20 erraram as 10**: exatamente o OpenMP e o híbrido do icx
nativo e fast, inclusive com 1 thread. O total errado é 52.642.912 em todas, menos com 12 threads (1×12 e 4×3), em que
a divisão do texto muda e ele varia pouco (52.643.173 e 52.643.870), também igual nas 10 repetições.

O próprio programa acusa o erro (`make_hist()` confere se o total é a soma do histograma).
Diagnóstico com `omp-letters-reduction.c` recompilado:

| Flags do icx | 1 thread | 8 threads |
| --- | --- | --- |
| `-O3 -march=native` | errado | errado |
| `-O2 -march=native` | errado | errado |
| `-O3 -march=native -mprefer-vector-width=256` | errado | errado |
| `-O3 -march=native -fno-vectorize` | certo | certo |
| `-O3 -march=core-avx2` | certo | certo |

- **Não é condição de corrida.** Trocar a `reduction` por histograma local + `critical` faz o erro sumir, o
  que sugere uma soma sem proteção. Mas no meu código essa soma é feita pelo runtime OpenMP (`reduction` de
  vetor, OpenMP 4.5), que a protege. E o erro aparece com 1 thread, com o mesmo total nas 10 repetições
  de cada configuração, o que uma corrida não faz. O gcc e o clang acertam com as mesmas flags.
- **É a vetorização do icx com AVX-512, sem detecção de conflito.** No assembly (`icx -S`), o incremento do
  histograma privado da `reduction` vira *gather* + 1 + *scatter* de 4 posições, sem a instrução
  `vpconflictd`. Quando duas ou mais das 4 letras são iguais, os incrementos se sobrescrevem e só um fica.
  A serial, com as mesmas flags, usa `vpconflictd` e acerta.
- **Padrão da perda:** cresce com a frequência da letra (e −15%, t −11%, a −10%; q, z e j abaixo de 0,2%):
  letras comuns têm mais chance de se repetir no mesmo grupo de 4.
- **Caso mínimo:** `revisao/mini-icx-bug.c` (4000 letras 'a', 1 thread) conta 1000 com
  `icx -O2 -march=tigerlake -qopenmp`.
- **Quem erra:** as versões com `reduction` de vetor (`reduction`, `sched` e o híbrido). Acertam `local`,
  `critical`, `matriz-pad`, a serial e o MPI puro.
- **Contorno:** as variantes `omp-local` e `hibrido-local` (`-DHIST_LOCAL`), ou `-march=core-avx2`, ou
  `-fno-vectorize`. No i7-11390H, a `omp-local` com icx nativo acertou 10 de 10 com 1, 2, 4 e 8 threads; a
  `hibrido-local` com icx só foi testada na outra máquina.

O assembly, o caso mínimo e a lista de quem erra foram verificados com o icx 2026.2.0 em outra máquina com
AVX-512, que reproduz o mesmo total errado; a tabela de flags é do i7-11390H com o 2026.2.1.

Na medição de 10/12 o `mede.sh` ainda aceitava execuções que terminavam com erro, e por isso as células ✗
têm tempo. Agora ele recusa execuções com código de saída diferente de 0 ou, com `REF=arquivo`, com saída
diferente da referência.

Fora isso, nenhuma diferença, nem nas porcentagens (`float`) com `-ffast-math`.

## 5. Dificuldades de compilação, linkagem e execução

| Dificuldade | Causa | Solução |
| --- | --- | --- |
| `docker build` sem DNS | DNS do host só responde por IPv6 | `--network=host` |
| `mpirun --bind-to core` abortava no contêiner | seccomp bloqueia `mbind`/`set_mempolicy` | `--cap-add=SYS_NICE` |
| `icx`/`mpirun` não encontrados no contêiner oneAPI | O oneAPI precisa do `setvars.sh` carregado | `ENTRYPOINT` que faz `source setvars.sh` antes de qualquer comando |
| `whoami: failed to get username` | Usuário do host (`-u`) não existe na imagem | Inofensivo (aviso do `setvars.sh`) |
| Intel MPI travava com 4 processos | `docker run -i` repassava o stdin redirecionado; o `mpirun` do Intel o encaminha ao rank 0, que nunca o lê | Sem `-i` nas versões MPI e híbrida, nas duas stacks |
| Afinidade diferente entre as stacks | Open MPI usa `--bind-to core`/`--map-by slot:PE=n`; Intel MPI usa `I_MPI_PIN_DOMAIN` | `comandos.sh` monta o equivalente para cada uma; conferido com `CHECA=1` |
| Primeira medição inválida | PC reiniciado: governador `powersave` e turbo ligado | Medição descartada; `mede_stacks.sh` agora se recusa a medir fora do protocolo |
| `Makefile` colado pelo chat sem TAB | Copiar texto troca TAB por espaços | `.RECIPEPREFIX = >` |

## 6. Recomendação justificada

**oneAPI, `-O3`, OpenMP com 8 threads** (`Dockerfile.oneapi` + `make STACK=oneapi OPT=O3`):

- É a célula com o menor tempo da matriz: 0,194 s, speedup 5,43, com IQR de 3,6% (passa no critério).
- Tem resultado idêntico à referência.
- **Não ganha do gcc com folga.** Os 8% contra o gcc `-O3` são empate pelo critério de 10%, e de 1 a 4 threads
  as stacks também empatam. Só na serial a vantagem (4 a 5%) está fora do ruído.
- O menor tempo é entre versões que não cronometram a mesma coisa (seção 3): ele não prova que o OpenMP
  ganha do híbrido.

Duas ressalvas, que valem tanto quanto a recomendação:

1. **Com o icx, nunca `-march=native`** (nem `-xHost`, que não testei) neste código: a contagem sai errada e
   ainda é mais lenta. Só se percebe porque o programa confere a soma do histograma; o compilador não avisa.
2. **O gcc -O2 é a escolha segura.** Fica a 15% do menor tempo no OpenMP (com IQR de 16,2%), empata no MPI e no
   híbrido, é livre, e o gcc deu o mesmo resultado com todas as flags.

A lição principal: **medir sem validar deixa passar resultado errado.** As 4 combinações inválidas entraram na
medição com tempos de aparência normal. Elas foram mais lentas que as certas, então o tempo sozinho não
levaria a recomendá-las, mas também não mostraria que contam letras a menos.

## 7. Boas práticas da aula

| Boa prática | Como ficou |
| --- | --- |
| Uma stack por build | Uma imagem e um `bin/STACK-OPT/` por stack, nada misturado |
| Registre versões | `versoes.txt` e a tabela da seção 1. Parcial: o `Dockerfile.oneapi` não fixa versão |
| Comece com -O2 | -O2 foi a base; -O3, nativo e fast vieram depois, cada um validado |
| Valide os números | `confere_stacks.sh` nas 32 combinações (48 com a LLVM) e `valida_repetido.sh`, 10 vezes cada; tolerância zero (contagem inteira) |
| Controle as threads | MPI × OpenMP nunca passa das 8 CPUs lógicas; afinidade conferida com `CHECA=1` |
| Cuidado com -march | Confirmado e pior: o binário nativo do icx errou na própria máquina |
| Automatize | Dockerfiles + `Makefile` + scripts; Spack e módulos não usados |
| Nunca Netlib | Não se aplica (sem BLAS) |
| Sempre meça | 30 repetições, mediana e IQR; a medição recusa rodar fora do protocolo |

## 8. Definition file vencedor

`Dockerfile.oneapi` (neste diretório), usado com `make STACK=oneapi OPT=O3`:

```dockerfile
FROM ubuntu:26.04
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates gnupg wget make libc6-dev && \
    wget -qO- https://apt.repos.intel.com/intel-gpg-keys/GPG-PUB-KEY-INTEL-SW-PRODUCTS.PUB \
        | gpg --dearmor -o /usr/share/keyrings/oneapi-archive-keyring.gpg && \
    echo "deb [signed-by=/usr/share/keyrings/oneapi-archive-keyring.gpg] https://apt.repos.intel.com/oneapi all main" \
        > /etc/apt/sources.list.d/oneAPI.list && \
    apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        intel-oneapi-compiler-dpcpp-cpp intel-oneapi-mpi-devel && \
    rm -rf /var/lib/apt/lists/*
ENV LC_ALL=C I_MPI_FABRICS=shm I_MPI_HYDRA_BOOTSTRAP=fork HOME=/tmp
ENTRYPOINT ["/bin/bash", "-c", "source /opt/intel/oneapi/setvars.sh --force > /dev/null && exec \"$@\"", "--"]
WORKDIR /work
```

Execução da configuração vencedora:

```bash
docker run --rm -i -e OMP_NUM_THREADS=8 -e OMP_PLACES=threads -e OMP_PROC_BIND=close \
    -v "$PWD/..":/work -w /work/desafio-stack stack-oneapi \
    bin/oneapi-O3/omp-reduction < ../desafio-hibrido/entradas/grande.txt
```

Reprodutibilidade: o repositório apt da Intel não fixa versão, então um build futuro pode trazer
outro icx. Para fixar, troque os pacotes por `intel-oneapi-compiler-dpcpp-cpp-2026.2` e
`intel-oneapi-mpi-devel-2021.19` (nomes com versão do mesmo repositório) e confira com `versoes.txt`.

## 9. Dados e pendências

| Arquivo | Conteúdo |
| --- | --- |
| `resultados-v2.csv`, `medicao-v2.log`, `matriz-v2.csv` | Medição oficial da seção 3 |
| `escala.csv`, `medicao-escala.log` | Escalabilidade |
| `resultados-v1.csv`, `medicao-v1.log` | Descartada (governador `powersave`, turbo ligado) |
| `resultados-v3-parcial.csv`, `medicao-v3-parcial.log` | Três stacks juntas, **interrompida** no MPI `-O3`. Não usada nas conclusões |
| `valida.csv`, `valida.log`, `confere*.log` | Validação das três stacks (17/12) |
| `valida-local.csv`, `valida-local.log` | Variante `omp-local` com icx, interrompida antes do híbrido |
| `apresentacao/` | Slides em PDF e o gerador (`gera-apresentacao.py`) |

Para refazer a matriz: `python3 matriz.py resultados-v2.csv`. Para refazer os slides, dentro de `apresentacao/`, com
pandas e Chrome: `python3 gera-apresentacao.py .. ../ENTREGA.md` (gera `deck.pdf`).

A medição parcial reforça o empate: nela, no OpenMP com 8 threads, o oneAPI `-O3` ficou em 0,249 s com IQR de 56%
(interferência), e o gcc `-O3` em 0,201 s.

Falta medir as três stacks até o fim, com a validação do `mede.sh` ligada e navegador e Slack fechados, e
validar a `hibrido-local` com o icx no i7-11390H.
