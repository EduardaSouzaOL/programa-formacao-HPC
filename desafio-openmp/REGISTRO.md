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
| `chmod +x` nos `*.sh` dos desafios | Perderam a permissão de execução ao passar pelo Windows |
| Código das versões OpenMP e MPI mantido | O código estava correto (5/5 no `confere.sh`); só as medições foram refeitas |

## Problemas de ambiente e soluções

| Problema | Causa | Solução |
| --- | --- | --- |
| Repositório clonado dentro de si mesmo | `git clone` rodado dentro da pasta do repositório | Pasta renomeada para `programa-formacao-HPC-bagunca` e clone limpo em `~/programa-formacao-HPC` |
| `git push` recusado | GitHub não aceita senha desde 2021 | `gh auth login` (navegador) + `gh auth setup-git` |
| `Cannot connect to the Docker daemon ... docker.sock` | CLI apontando para o Docker Desktop | `docker context use default`; Docker Desktop evitado porque roda os contêineres numa VM |
| `docker-credential-desktop not found` | Sobra do Docker Desktop em `~/.docker/config.json` | Removidos `credsStore` e `currentContext` (cópia em `config.json.bak`) |
| `mpirun --version` com erro de arquivo de ajuda | Pacote do Open MPI 5 sem o help file | Versão lida com `ompi_info`; `mpirun -np 2 hostname` funciona |

## Protocolo de medição

| Decisão | Motivo |
| --- | --- |
| Governador `performance` (`powerprofilesctl set performance` + `scaling_governor`) | Com `powersave`, a serial caiu de 2,16 s para 1,15 s em 10 repetições (CV 28,7%): a CPU ainda subia a frequência |
| Turbo desligado (`no_turbo = 1`) | Com turbo, CV da serial 4,5%; sem turbo, 0,69%. Evita que o aquecimento do notebook em 50 min de carga mude a frequência ao longo da medição |
| 1 execução de aquecimento descartada (`mede.sh`) | Cache de páginas e frequência estáveis antes de medir |
| `OMP_PLACES=cores`, `OMP_PROC_BIND=close` | Threads presas aos núcleos; com 8 threads, 2 por núcleo (hyperthreading) |
| Mesmos binários dentro e fora (compilados no contêiner) | A única diferença entre nativo e Docker é o contêiner |
| Nativo e Docker alternados em cada configuração | Qualquer deriva da máquina no tempo afeta os dois igualmente |
| Repetições: 10 (p = 1, 2), 30 (p = 4, 8 nas versões que escalam), 5 (atomic, critical) | Execuções de 0,2 a 0,3 s sentem mais o ruído do sistema; atomic e critical levam dezenas de segundos |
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
