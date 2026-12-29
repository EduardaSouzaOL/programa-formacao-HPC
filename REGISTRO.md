# Registro de alterações e decisões

Diário do trabalho no Ubuntu. Cada entrada diz o que mudou, por quê e onde ficou a evidência.

## Ambiente de medição (09/12/2026)

| Item | Valor |
| --- | --- |
| CPU | Intel Core i7-11390H (Tiger Lake, notebook), 4 núcleos físicos, 8 lógicos, AVX-512 |
| Cache | L1d 48 KiB e L2 1,25 MiB por núcleo; L3 12 MiB |
| Memória | 14 GiB |
| Sistema | Ubuntu 26.04.1 LTS, kernel 7.0.0-42 |
| Compilador | GCC 15.2.0 (nativo e no contêiner) |
| MPI | Open MPI 5.0.10 |
| Contêiner | Docker Engine 29.1.3 (`docker.io` do Ubuntu, sem Docker Desktop), imagens em `ubuntu:26.04` |
| Energia | governador `performance`, turbo desligado (`no_turbo = 1`), na tomada |

Saída completa em `desafio-openmp/ambiente.txt` e `desafio-mpi/ambiente.txt`.

## Fase 0: preparação

| Alteração | Motivo |
| --- | --- |
| Resultados do notebook movidos para `desafio-*/resultados-notebook/` | São de outra máquina (Ryzen 5 PRO 4650U, WSL2 + Docker Desktop); não podem se misturar com os novos |
| `FROM ubuntu:24.04` → `FROM ubuntu:26.04` nos dois `Dockerfile` | Contêiner com o mesmo GCC 15 e Open MPI 5 do host: nativo × Docker mede só o contêiner, não duas stacks |
| Scripts comuns em `comum/`: `ambiente.sh`, `mede.sh`, `analise.py` | Mesmo formato de CSV (`stack,flags,versao,procs,threads,rep,tempo_s`) nas três fases e nas stacks |
| `analise.py`: aviso `REPETIR` passou a usar IQR/mediana > 5% e a ignorar atomic, critical e ingênua | Ver "Protocolo de medição" |
| `chmod +x` nos `*.sh` dos desafios | Perderam a permissão de execução ao passar pelo Windows |
| Código das versões OpenMP e MPI mantido | O código estava correto (5/5 no `confere.sh`); só as medições foram refeitas |

## Problemas de ambiente e soluções

| Problema | Causa | Solução |
| --- | --- | --- |
| Repositório clonado dentro de si mesmo | `git clone` rodado dentro da pasta do repositório | Pasta renomeada para `programa-formacao-HPC-bagunca` e clone limpo em `~/programa-formacao-HPC` |
| `git push` recusado | GitHub não aceita senha desde 2021 | `gh auth login` (navegador) + `gh auth setup-git` |
| `Cannot connect to the Docker daemon ... docker.sock` | CLI apontando para o Docker Desktop | `docker context use default`; Docker Desktop evitado porque roda os contêineres numa VM |
| `permission denied` no `docker.sock` | Usuário fora do grupo `docker` e serviço parado | `sudo systemctl enable --now docker`; usuário no grupo `docker` e `newgrp docker` (sozinho no terminal) |
| `docker-credential-desktop not found` | Sobra do Docker Desktop em `~/.docker/config.json` | Removidos `credsStore` e `currentContext` (cópia em `config.json.bak`) |
| Governador voltava para `powersave` | O perfil de energia do Ubuntu (`power-profiles-daemon`) controla o governador | `powerprofilesctl set performance` antes de gravar `scaling_governor` |
| `./confere.sh: Permissão negada` | Scripts sem bit de execução depois do Windows | `chmod +x *.sh` e commit |
| `analise.py` quebrava (`TypeError`) num CSV sem linha `serial` | `speedup` não era criado quando nenhuma stack tinha serial | Coluna `speedup` criada vazia antes do laço |
| `mpirun --version` com erro de arquivo de ajuda | Pacote do Open MPI 5 sem o help file | Versão lida com `ompi_info`; `mpirun -np 2 hostname` funciona |

## Protocolo de medição

| Decisão | Motivo |
| --- | --- |
| Governador `performance` (`powerprofilesctl set performance` + `scaling_governor`) | Com `powersave`, a serial caiu de 2,16 s para 1,15 s em 10 repetições (CV 28,7%): a CPU ainda subia a frequência |
| Turbo desligado (`no_turbo = 1`) | Com turbo, CV da serial 4,5%; sem turbo, 0,69%. Evita que o aquecimento do notebook em 50 min de carga mude a frequência ao longo da medição. Consequência: os tempos são da frequência base, não o máximo que a máquina alcança; servem para comparar versões, não para dizer "quanto esta CPU aguenta" |
| 1 execução de aquecimento descartada (`mede.sh`) | Cache de páginas e frequência estáveis antes de medir |
| `OMP_PLACES=cores`, `OMP_PROC_BIND=close` | Threads presas aos núcleos; com 8 threads, 2 por núcleo (hyperthreading) |
| Mesmos binários dentro e fora (compilados no contêiner) | A única diferença entre nativo e Docker é o contêiner |
| Nativo e Docker alternados em cada configuração | Qualquer deriva da máquina no tempo afeta os dois igualmente |
| Repetições: 10 (p = 1, 2), 30 (p = 4, 8 nas versões que escalam), 5 (atomic, critical) | Execuções de 0,2 a 0,3 s sentem mais o ruído do sistema; atomic e critical levam dezenas de segundos. As 30 repetições foram decididas depois da v3, para todas as configurações de p = 4 e 8 de uma vez, não só para as que falharam |
| Estatística reportada: mediana com IQR | Mediana resiste a execuções isoladas lentas |
| Critério de qualidade: IQR/mediana ≤ 5% (antes: CV ≤ 5%) | O CV usa o desvio padrão, inflado por uma única execução lenta; a dispersão coerente com a mediana é o IQR. Mudança feita depois de ver os dados, aplicada a todas as linhas |
| atomic, critical e ingênua fora do critério | A variação é da natureza dessas versões (disputa por trava e por linha de cache), não ruído de medição |
| Não repetir até passar no critério | Repetir só o que falhou seleciona execuções de sorte; a passada final com 30 repetições é o resultado oficial |

## Incidentes nas medições do OpenMP

| Arquivo | O que aconteceu |
| --- | --- |
| (descartado) | Primeira tentativa com governador `powersave`; interrompida e apagada |
| `resultados-v1.csv` | Medição completa (12:51–13:30). Etapa de 4 threads (13:04–13:19) contaminada pelo uso do PC: `local` 0,515 s e `matriz` 1,571 s com 4 threads, contra 0,298 s e 0,681 s sem interferência. Com 4 threads todos os núcleos físicos estão ocupados, e qualquer outro programa atrasa o laço inteiro |
| `resultados-v2.csv` | Remedição de p = 4 e 8 sem usar o PC: valores corrigidos; ainda 5 configurações acima de 5% |
| `resultados-v3.csv` | Segunda remedição: outras 5 configurações acima de 5%, o que mostra ruído aleatório de execuções curtas; medianas reprodutíveis (`reduction` nativa com 8 threads: 0,1994, 0,1992 e 0,2040 s) |
| `resultados.csv` | Resultado oficial: v3 + passada única com 30 repetições para p = 4 e 8 |

## Resultado oficial do OpenMP (09/12/2026, 13:43)

`resultados.csv`, nativo, mediana: serial 1,085 s; `reduction` 1,098 / 0,552 / 0,282 / 0,198 s com 1 / 2 / 4 / 8 threads (speedup 5,48 com 8); `matriz-pad` 0,279 s e `matriz` 0,679 s com 4 threads; atomic e critical de 29 a 36 s com 4 e 8 threads. Todas as configurações com p ≤ 4 das versões que escalam passaram no critério; as que não passaram são de p = 8 (hyperthreading), relatadas como achado na ENTREGA. Docker igual ao nativo até p = 4 (≤ 2%) e de 5% a 12% mais lento com p = 8.

## Pendências do OpenMP (09/12/2026, ~18h)

Medições exploratórias, fora do protocolo de 30 repetições.

| Medição | Resultado | Decisão |
| --- | --- | --- |
| `mede_schedule.sh` (8 threads, entrada média, 3 execuções) | `guided` 0,056 s e `dynamic,4096` 0,061 s, contra `static` 0,090 s; `dynamic,1` 17× mais lento | Não confirmado: ver a linha seguinte |
| Confirmação do schedule: `static`, `guided`, `dynamic,4096`, 8 threads, entrada grande, 1 aquecimento + 30 (`resultados-sched.csv`) | Medianas 0,227 / 0,223 / 0,223 s; mínimos iguais (0,220 s); IQR/mediana 7,4% / 1,2% / 1,7% | Sem diferença real de tempo; `static` com uma série de execuções lentas (repetições 14 a 19) |
| `time`, `reduction`, 1 e 8 threads (1 execução cada, sem aquecimento) | Leitura serial de ≈ 0,14 s (sys); user sobe 60% com hyperthreading | Entrou na Análise (Amdahl, CPU contra parede) |
| Docker lendo o arquivo dentro do contêiner (1 aquecimento + 10) | Mediana 0,229 s; execuções limpas 0,207–0,211 s, ainda ≈ 5% acima do nativo; 4 execuções lentas seguidas (interferência) | Hipótese do stdin descartada: a leitura fica fora do relógio de `make_hist` |

## Hipóteses descartadas

| Afirmação | O que aconteceu |
| --- | --- |
| Docker mais lento com 8 threads por causa do stdin do `docker run -i` | Errada: o tempo medido é só o de `make_hist`, que começa depois da leitura. O teste confirmou |
| `guided`/`dynamic` 32% a 38% mais rápidos que `static` com 8 threads | Efeito de execuções curtas na entrada média com 3 repetições; na entrada grande com 30 repetições a diferença foi de 2% |
| `local` mais rápida que a serial por *aliasing* (notebook) | Não se repetiu no Ubuntu com GCC 15 (1,089 contra 1,085 s) |

## Questões em aberto

- Por que o Docker fica ≈ 5% mais lento só com 8 threads.
- `sched` 12% mais lenta que `reduction` com 8 threads, fazendo a mesma conta.
- Atomic e ingênua mais rápidas com 8 threads que com 4: testar 4 threads em 2 núcleos (`OMP_PLACES="{0,4},{1,5}"`).

## Fase 2: MPI (09/12/2026, noite)

Decisões tomadas **antes** de medir:

| Decisão | Motivo |
| --- | --- |
| 30 repetições em todas as configurações | Mesmo número para todas, sem decidir depois de ver os dados |
| 1, 2 e 4 processos com `mpirun --bind-to core` | Um processo por núcleo físico; com 8 o hyperthreading domina, e isso fica para o híbrido |
| Binários compilados no contêiner e usados nos dois lados; nativo e Docker alternados | Mesmo protocolo do OpenMP |
| `mede.sh` grava também as fases (`FASES=fases.csv`) | No MPI, o custo de distribuir e combinar é parte da análise |
| Script `desafio-mpi/mede_fase2.sh` | A ordem da medição fica registrada e é repetível |

| Problema | Causa | Solução |
| --- | --- | --- |
| `docker build` sem DNS (`Temporary failure resolving archive.ubuntu.com`) | O host resolve o nome só por IPv6, e a rede padrão do Docker não tem IPv6 | `docker build --network=host -t mpi .` (vale só para a construção; a medição não usa rede) |
| `mpirun --bind-to core` aborta dentro do contêiner (`prun:proc-aborted-strsignal`) | O seccomp padrão do Docker bloqueia `mbind`/`set_mempolicy` sem a permissão `SYS_NICE`; o binding do Open MPI usa essas chamadas | `docker run --cap-add=SYS_NICE`. Conferido com `--report-bindings` (ranks 0–3 nos núcleos 0–3) e com `seccomp=unconfined` (mesmo comportamento). Sem binding funcionava, mas nativo e Docker deixariam de rodar nas mesmas condições |
| `ambiente.txt` do MPI gerado às 12:16 com `powersave` e turbo ligado | Gerado antes de configurar a máquina | Refeito às 18:35 com `performance` e `no_turbo = 1` |

### Medições da fase 2

| Arquivo | O que aconteceu |
| --- | --- |
| `resultados-v1.csv`, `fases-v1.csv`, `medicao-v1.log` (18:57–19:19) | **Descartada.** Com 2 e 4 processos, tempos saltando entre dois patamares em blocos de repetições seguidas; com 4 processos, `contar` dobrava. Causa: uma aba do Firefox (`Isolated Web Content`) usando meio núcleo, com 25 min de CPU acumulados. Temperatura descartada: o contador de throttling não mudou (21062) e o controle do OpenMP deu 0,299 s |
| `resultados.csv`, `fases.csv`, `medicao.log` (19:20–19:43) | **Oficial (v2).** Firefox fechado; o script registra os 3 processos que mais usam CPU no início de cada configuração. 16 de 20 configurações com IQR/mediana ≤ 5%; as 4 acima são nativas (`coletivas` p = 2 com 5,3%; as três com p = 4, de 8,4% a 11,0%). 1 de 600 execuções falhou sem mensagem (`arquivo`, nativo, p = 4, rep. 24) |

Nova regra do protocolo: **navegador fechado durante as medições**. Os agentes institucionais (`ds_agent`, `ds_am`, `vls_am`, `glpi-agent`) rodam como root e ficam: são ruído de fundo da máquina, presentes também nas medições do OpenMP.

### Nativo mais lento que o Docker com 4 processos

Na v2, com p = 4, o nativo ficou até 10% mais lento que o Docker (`p2p` 0,394 contra 0,353 s; `coletivas` 0,430 contra 0,390 s), e a diferença está na fase `contar`, que é conta pura. Testes com `coletivas`, p = 4, 30 repetições:

| Hipótese | Resultado | Conclusão |
| --- | --- | --- |
| Ordem (nativo sempre primeiro) | Docker, nativo, Docker, nativo: 0,390 / 0,430 / 0,390 / 0,424 s | Não é a ordem |
| Binding | `--report-bindings` igual nos dois | Não é o binding |
| Variáveis do contêiner (`HWLOC_COMPONENTS=-gl`, `LC_ALL=C`) no nativo | 0,421 s | Não é o ambiente |
| Transporte (PML) | Mesmos componentes; os dois escolhem `ob1`; nativo forçado em `ob1`: 0,418 s | Não é o transporte |

Em aberto. Suspeito principal: o agente de segurança (`ds_agent`/`ds_am`), que monitora processos do host. Não testado: desligar o antivírus do PC institucional não é opção. O OpenMP com 4 threads não teve essa penalidade (0,282 contra 0,289 s).

### Questões em aberto da fase 2

- A penalidade do MPI nativo com 4 processos.
- `--report-bindings` sem `--bind-to core` e mais processos que núcleos: não refeitos com o Open MPI 5 (resultado do notebook mantido na ENTREGA, marcado).
- `mpi.def` ainda em `ubuntu:24.04`/Open MPI 4.1.6 (não usado nesta medição).

## Fase 3: híbrido MPI+OpenMP (09/12/2026, noite)

| Decisão | Motivo |
| --- | --- |
| Código a partir da `mpi-letters-arquivo.c` + `reduction` do OpenMP em `make_hist()` | As duas melhores versões das fases anteriores |
| `MPI_Init_thread` com `MPI_THREAD_FUNNELED`, conferido | Só a thread principal chama MPI |
| Linha de tempos com `(ranks R, threads T)`; `confere.sh` checa a configuração | Garante que `OMP_NUM_THREADS` chegou aos ranks (com `mpirun -x`) |
| Configurações 1×4, 2×2, 4×1 (um por núcleo) e 1×8, 2×4, 4×2, 8×1 (hyperthreading) | Fecha também a pergunta 5 do MPI (mais processos que núcleos) |
| Afinidade com `--map-by slot:PE=n --bind-to core` + `OMP_PLACES`; conferida com `CHECA=1` | Ranks em núcleos separados, threads em CPUs diferentes, no nativo e no Docker |
| `Makefile` com `.RECIPEPREFIX = >` | Colar pelo chat troca TAB por espaços |
| Mesmo protocolo (30 repetições, nativo e Docker alternados, navegador fechado) | Comparável com as fases 1 e 2 |

| Incidente | Causa | Solução |
| --- | --- | --- |
| `resultados.csv` não apareceu depois da medição | `SAIDA=/tmp/pml.csv` ainda exportado no terminal (teste do PML) | Linhas recuperadas de `/tmp/pml.csv` filtrando `gcc15-ompi5-*` e `serial`/`hibrido` (480 linhas = cabeçalho + 479). O `mede.sh` agora avisa onde está gravando |
| 1 execução nativa sem tempo (1×4, rep. 23) | Desconhecida (segunda da noite, as duas nativas) | O `mede.sh` agora guarda a saída de erro em `SAIDA-falhas.log` |

Resultado: com 4 núcleos, 4×1 (0,327 s no Docker) > 2×2 (0,340) > 1×4 (0,391); a diferença é a leitura serial dentro de cada rank. Melhor da noite: 2×4 no Docker, 0,261 s (S = 4,03, IQR 4%). No 1×4 (um processo só) o nativo empata com o Docker em `contar`; com 2 ou mais processos o nativo fica mais lento, o mesmo padrão do MPI.

### Complemento da fase 2: 8 processos

- Por quê: a Q5 do MPI (mais processos que núcleos) ainda estava "não refeita no Ubuntu".
- Como: `mede_fase2.sh` com PROCS=8 e `--use-hwthread-cpus --map-by hwthread --bind-to hwthread`, 30 repetições, nativo e Docker alternados, navegador fechado. Saídas em `desafio-mpi/resultados-p8.csv` e `fases-p8.csv`. Nenhuma falha.
- Resultado (mediana total, Docker / nativo): arquivo 0,254 / 0,313 s; p2p 0,410 / 0,556 s; coletivas 0,464 / 0,490 s.
- Conclusão: a `arquivo` melhora (S 4,15, melhor do MPI) porque não tem distribuição central e o hyperthreading acelera o `contar`. A p2p e a coletivas pioram porque o `distribuir` dobra. O nativo com 8 processos ficou com IQR de 14 a 21%, então a comparação usa o Docker.

## Fase 4: stacks de software (10/12/2026)

O orientador mudou o alvo do desafio de stacks: em vez do IQ-TREE (projeto do Encontro Zero), as stacks são comparadas nos códigos dos desafios OpenMP, MPI e híbrido. Pasta `desafio-stack/`.

| Decisão | Motivo |
| --- | --- |
| Stack A: GCC 15.2 + Open MPI 5.0.10 + libgomp (Ubuntu 26.04) | A stack das fases 1 a 3 |
| Stack B: Intel oneAPI 2026.2.1 (icx) + Intel MPI 2021.19 + libiomp5, pelo apt da Intel | Exemplo do slide do desafio; o i7-11390H é Intel |
| As "bibliotecas" comparadas são a implementação MPI e o runtime OpenMP | Os contadores de letras não usam BLAS/LAPACK nem FFT |
| Flags: O2, O3, nativo (`-O3 -march=native`), fast (`-O3 -march=native -ffast-math`) | Itens do slide: -O2 × -O3 × arquitetura nativa × matemática rápida |
| Versões: serial, OpenMP 1×8, MPI `arquivo` 4×1, híbrido 2×4 | As melhores de cada fase |
| Só Docker (`Dockerfile.gcc` e `Dockerfile.oneapi` são os definition files) | Reprodutível, sem instalar oneAPI no PC institucional, e longe da penalidade inexplicada do nativo com ≥2 processos |
| Código lido direto de `../desafio-*` (sem cópias) | Uma fonte só |
| `confere_stacks.sh`: compara a saída inteira de cada stack × flags × versão com a serial gcc -O2, na entrada média | Item "diferença numérica" do slide |
| Speedup contra uma referência fixa (serial gcc -O2) em `matriz.py` | Stacks e flags comparáveis entre si |

| Incidente | Causa | Solução |
| --- | --- | --- |
| Nada rodava (referência falhou, CHECA vazio) | `comandos.sh` com o nome antigo da pasta (`desafio-stacks`) no `-w` do Docker | `sed` para `desafio-stack` |
| Intel MPI travava com 4 processos na entrada média | O `docker run -i` repassava o stdin redirecionado (`< media.txt`); o `mpirun` do Intel MPI o encaminha ao rank 0, que nunca o lê (as versões MPI abrem o arquivo pelo nome). Testes com 60 s de limite descartaram usuário, ptrace, IPC e CMA | Sem `-i` nas versões MPI e híbrida, nas duas stacks (`SEM_STDIN` em `comandos.sh`) |

### Achado: o icx erra o histograma com AVX-512

`confere_stacks.sh`: 28 de 32 combinações idênticas à referência. As 4 diferentes são oneAPI nativo e fast, nas versões OpenMP e híbrida: `make_hist()` devolve o total certo (57.170.256 letras na entrada média), mas o histograma soma 52.642.912 (7,9% a menos). O teste interno do próprio programa acusou o erro.

Diagnóstico (`omp-letters-reduction.c` recompilado com variações):

| Flags do icx | T=1 | T=8 |
| --- | --- | --- |
| `-O3 -march=native` | errado | errado |
| `-O2 -march=native` | errado | errado |
| `-O3 -march=native -mprefer-vector-width=256` | errado | errado |
| `-O3 -march=native -fno-vectorize` | certo | certo |
| `-O3 -march=core-avx2` | certo | certo |

- **Não é condição de corrida:** erra com 1 thread, e o total errado é igual em todas as repetições. A soma dos histogramas das threads é feita pelo runtime OpenMP (`reduction` de vetor), que a protege; o gcc e o clang acertam com as mesmas flags.
- **É a vetorização do icx com AVX-512, sem detecção de conflito:** no assembly, o incremento do histograma privado da `reduction` vira *gather* + 1 + *scatter* de 4 posições sem `vpconflictd`. Letras iguais no mesmo grupo de 4 se sobrescrevem. A serial usa `vpconflictd` e acerta.
- A perda cresce com a frequência da letra (e −15%, t −11%, a −10%; q, z e j abaixo de 0,2%).
- Erram as versões com `reduction` de vetor (reduction, sched, híbrido); acertam local, critical, matriz-pad, a serial e o MPI puro. Caso mínimo: `desafio-stack/revisao/mini-icx-bug.c`.
- **Correção:** a primeira versão deste diagnóstico dizia o contrário, "colisão no `vpconflictd`". O assembly mostrou que a instrução não é usada nesse laço (verificado com o icx 2026.2.0 em outra máquina com AVX-512, com o mesmo total errado).

Consequência: essas combinações ficam na matriz de tempos (também são mais lentas), marcadas como inválidas, e não podem ser a configuração recomendada.

### Medições da fase 4

| Arquivo | O que aconteceu |
| --- | --- |
| `resultados-v1.csv` (13:09–13:41) | Descartada inteira. O PC tinha sido reiniciado: governador `powersave` e `no_turbo=0`. Serial gcc -O2 1,47 s (IQR 24%) contra 1,054 s; navegador aberto. 23 das 32 células acima de 5% |
| `resultados-v2.csv` (13:44–14:07) | Oficial, com governador e turbo corrigidos. `mede_stacks.sh` agora recusa medir fora do protocolo. Serial: IQR ≤ 1,6% em todas as células; 15 de 24 células paralelas acima de 5% (navegador e Slack ainda abertos) |
| `escala.csv` (14:14–14:21) | Escalabilidade com -O3: OpenMP 1/2/4 threads, MPI 1/2 processos. `OMP_PLACES=cores` até 4 threads. IQR < 1% até 4 |

Resultado: menor tempo com oneAPI -O3, OpenMP 8 threads, 0,194 s (S 5,43), empatado com o gcc -O3 (0,210 s, 8%) pelo critério de 10%. Até 4 núcleos as stacks escalam praticamente igual. O icx com `-march=native` fica até 50% mais lento na serial, além de errar no OpenMP e no híbrido. A leitura do arquivo entra no tempo do MPI e do híbrido, mas não no da serial e do OpenMP: comparar stacks dentro da mesma versão, não versões entre si.

### Revisão da fase 4 (10 a 17/12/2026)

| O que mudou | Por quê |
| --- | --- |
| Stack C, LLVM (clang 21.1.8 + MPICH 4.3.2 + libomp), `Dockerfile.llvm` | Terceira stack, com compilador, MPI e runtime diferentes. O `Makefile` chama o clang direto porque o `mpicc` do MPICH no Ubuntu acrescenta `-flto=auto` |
| Arquivos da medição oficial renomeados para `-v2` | Dar lugar a uma medição das três stacks juntas (10/12, 15:04), interrompida às 15:23 no MPI -O3. Ficou como `resultados-v3-parcial.csv`, sem uso nas conclusões |
| `comum/mede.sh` recusa código de saída ≠ 0 e, com `REF=arquivo`, saída diferente da referência | O tempo do icx nativo entrou na matriz mesmo com o histograma errado |
| Variantes `omp-local` e `hibrido-local` (`-DHIST_LOCAL`) | Contornam o erro do icx nativo; a versão padrão não mudou |
| `hibrido-letters.c` recusa entrada maior que `INT_MAX` bytes | `hist` e `nlet` são `int`; as versões MPI já recusavam |
| `valida_repetido.sh` | Repete cada configuração, para achar erros raros. Rodado em 17/12 (14:28–15:16) |

`confere_stacks.sh` em 17/12, com as três stacks: 44 de 48 combinações idênticas. As 4 diferentes são as mesmas de 10/12.

`valida_repetido.sh`, 10 repetições de 156 configurações: 136 acertaram todas e 20 erraram todas (OpenMP e híbrido do icx nativo e fast). Nenhum erro intermitente, portanto nenhum sinal de corrida. O `valida.csv` também guarda 726 linhas de uma execução anterior, interrompida. A validação das variantes `local` com icx nativo parou no OpenMP com 12 threads: até ali, tudo certo; o `hibrido-local` não chegou a rodar.
