# Desafio OpenMP: histograma de letras

Autora: Maria Eduarda S Oliveira (Duda) · CESAR School · Formação HPC 2026/2027
Primeira versão: 26/11/2026 (notebook, WSL2). Medições refeitas em 09/12/2026 no Ubuntu nativo.
Decisões e incidentes da remedição: `../REGISTRO.md`.

## Como usar

```bash
make                    # compila omp-letters (serial) e gerar_texto
make entradas           # gera entradas/{pequena,media,grande}.txt e confere SHA-256
make versoes            # compila as 8 versões paralelas
./confere.sh            # valida todas as versões contra a serial (média, 5 repetições por p)
../comum/mede.sh VERSAO 1 THREADS ./omp-letters-VERSAO   # mede (ver ../comum/mede.sh)
python3 ../comum/analise.py resultados.csv               # tabela.csv + speedup.png
```

Atenção: `make clean` apaga `resultados.csv`, `tabela.csv` e `speedup.png`.

## Versões implementadas

Cada arquivo altera apenas `make_hist()` em relação a `omp-letters.c`. O cabeçalho GPLv3 e `COPYING` foram preservados.

| Arquivo | Estratégia | Observações |
| --- | --- | --- |
| `omp-letters-ingenua.c` | `#pragma omp parallel for` sem proteção | Condição de corrida; **errada** com 2+ threads |
| `omp-letters-critical.c` | `#pragma omp critical` nas atualizações | Uma entrada na zona protegida por letra |
| `omp-letters-atomic.c` | `#pragma omp atomic` em cada atualização | Uma instrução atômica por letra |
| `omp-letters-local.c` | Histograma local por thread + `critical` no fim | Uma entrada na zona protegida por thread |
| `omp-letters-reduction.c` | `reduction(+:nlet)` + `reduction(+:hist[:ALPHA_LEN])` | O OpenMP faz a combinação (OpenMP 4.5+) |
| `omp-letters-matriz.c` | **Minha versão**: matriz `h[nmax][26]` sem padding | Linhas vizinhas dividem linha de cache: false sharing |
| `omp-letters-matriz-pad.c` | **Minha versão**: matriz `h[nmax][32]` com padding | Cada linha ocupa 128 bytes, alinhada a 64 |
| `omp-letters-sched.c` | `schedule(runtime)` com reduction | Laboratório de `OMP_SCHEDULE` |

**Por que a matriz com e sem padding.** Ela não está nos slides e mostra um fenômeno que os slides só citam (false sharing): a correção não muda, o tempo sim.

## Ambiente da medição

| Item | Valor |
| --- | --- |
| CPU | Intel Core i7-11390H (Tiger Lake, notebook): 4 núcleos físicos, 8 lógicos, todos do mesmo tipo |
| Cache | L1d 48 KiB e L2 1,25 MiB por núcleo; L3 12 MiB compartilhado |
| Sistema | Ubuntu 26.04.1 LTS nativo, kernel 7.0.0-42, 14 GiB |
| Compilador | GCC 15.2.0, `-std=c99 -Wall -Wextra -Wpedantic -O2 -fopenmp`, sem avisos |
| Contêiner | Docker Engine 29.1.3, imagem `hist` do `Dockerfile` (`ubuntu:26.04`, mesmo GCC 15) |
| Energia | governador `performance`, turbo desligado (`no_turbo = 1`), na tomada |
| Afinidade | `OMP_PLACES=cores`, `OMP_PROC_BIND=close` |
| Entrada | `entradas/grande.txt` (256 MiB, SHA-256 conferido) |

Os mesmos binários (compilados no contêiner) foram medidos dentro e fora dele, alternando nativo e Docker em cada configuração.

**Protocolo.** 1 execução de aquecimento descartada; 10 repetições (p = 1 e 2), 30 (p = 4 e 8, versões que escalam) e 5 (atomic e critical); mediana com IQR. Indicador de qualidade: IQR/mediana ≤ 5% nas versões que escalam. Atomic, critical e ingênua ficam fora do indicador: a variação delas vem da disputa por trava e por linha de cache. Dados brutos: `resultados.csv`; tabela completa: `tabela.csv`; gráfico: `speedup.png`; ambiente: `ambiente.txt`.

## Validação

`confere.sh` na entrada média, 5 repetições por p = 1, 2, 4 e 8: todas as versões dão **5/5**. A ingênua dá 5/5 com p = 1 e **0/5** com p ≥ 2.

## Resultados (nativo, entrada grande)

T_serial (`omp-letters`, mediana) = **1,085 s** (≈ 236 MiB/s).

Tempo de `make_hist()` em segundos (mediana):

| versão | p=1 | p=2 | p=4 | p=8 |
| --- | --- | --- | --- | --- |
| reduction | 1,098 | 0,552 | **0,282** | **0,198** |
| matriz-pad (minha) | 1,083 | 0,549 | 0,279 | 0,210 |
| local | 1,089 | 0,554 | 0,284 | 0,216 |
| matriz (minha) | 1,080 | 1,048 | 0,679 | 0,368 |
| ingênua (errada) | 1,073 | 2,549 | 4,722 | 2,198 |
| atomic | 3,081 | 14,151 | 34,447 | 10,662 |
| critical | 3,894 | 15,647 | 29,099 | 35,644 |

Speedup S = T_serial / T(p) e eficiência E = S / p:

| versão | S(2) | S(4) | S(8) | E(4) | E(8) |
| --- | --- | --- | --- | --- | --- |
| reduction | 1,97 | 3,85 | **5,48** | 0,96 | 0,69 |
| matriz-pad | 1,98 | 3,88 | 5,17 | 0,97 | 0,65 |
| local | 1,96 | 3,82 | 5,02 | 0,95 | 0,63 |
| matriz | 1,04 | 1,60 | 2,95 | 0,40 | 0,37 |
| atomic | 0,08 | 0,03 | 0,10 | 0,008 | 0,013 |
| critical | 0,07 | 0,04 | 0,03 | 0,009 | 0,004 |

Melhor caso: `reduction` com 8 threads, 0,198 s (≈ 1,26 GiB/s), 5,48× a serial.

**Qualidade.** Todas as configurações com p ≤ 4 das versões que escalam ficaram com IQR/mediana ≤ 5%. Acima de 5% ficaram só configurações com p = 8: local (23,9%), matriz-pad (6,3%), e no Docker também reduction (6,3%). Com 8 threads as 8 CPUs lógicas ficam ocupadas, as duas threads de cada núcleo disputam as mesmas unidades e qualquer atividade do sistema atrapalha. As medianas foram reprodutíveis entre sessões (`reduction` nativa com 8 threads: 0,1994, 0,1992 e 0,2040 s em `resultados-v1`, `-v2` e `-v3`).

## Análise

**1. A ingênua é mais rápida ou mais lenta que a serial?** Mais lenta, além de errada: 2,5 s com 2 threads e 4,7 s com 4, contra 1,085 s da serial. Todas as threads escrevem `nlet` e `hist[]`, que estão na mesma linha de cache; cada escrita invalida a linha nos outros núcleos, e ela fica pulando de núcleo em núcleo (*cache ping-pong*). Com 8 threads (2,2 s) piora menos que com 4. Hipótese: com `OMP_PLACES=cores`, as duas threads de um núcleo dividem o mesmo L1, então parte da disputa fica dentro do núcleo e não atravessa o L3.

**2. critical e atomic: e o tempo?** As duas corrigem o resultado, mas já com 1 thread são 2,8× (atomic, 3,08 s) e 3,6× (critical, 3,89 s) mais lentas que a serial: cada letra paga uma instrução atômica ou uma entrada na zona crítica. Com mais threads, a disputa domina: 29 a 36 s com 4 e 8 threads, cerca de 30× mais lentas que a serial. A atomic com 8 threads (10,7 s) foi mais rápida que com 4 (34,4 s), pela mesma hipótese do L1 compartilhado da pergunta 1. Teste possível: 4 threads em 2 núcleos (`OMP_PLACES="{0,4},{1,5}"`) contra 4 threads em 4 núcleos.

**3. schedule.** `./mede_schedule.sh`, versão `sched`, 8 threads, entrada média, mediana de 3 execuções (medição exploratória, fora do protocolo de 30 repetições):

| `OMP_SCHEDULE` | tempo (s) | razão sobre `static` |
| --- | --- | --- |
| `static` | 0,0897 | 1,00 |
| `static,1` | 0,2532 | 2,82 |
| `static,4096` | 0,0836 | 0,93 |
| `dynamic,1` | 1,5550 | 17,3 |
| `dynamic,64` | 0,0694 | 0,77 |
| `dynamic,4096` | 0,0611 | 0,68 |
| `dynamic,65536` | 0,0603 | 0,67 |
| `guided` | **0,0556** | **0,62** |
| `guided,64` | 0,0564 | 0,63 |

- `dynamic,1` é 17× mais lento: cada letra vira uma ida ao distribuidor de trabalho, e o custo do OpenMP passa o custo do laço. Mesmo padrão do notebook (15×).
- `static,1` é 2,8× mais lento: cada thread lê um caractere a cada 8, então as 8 threads percorrem as mesmas linhas de cache e o compilador perde o acesso contíguo.
- Com blocos grandes, `dynamic` e `guided` pareceram de 32% a 38% mais rápidos que `static` nessa medição exploratória. **A medição pelo protocolo não confirmou.** Entrada grande, 8 threads, 1 aquecimento + 30 repetições (`resultados-sched.csv`):

| `OMP_SCHEDULE` | mediana (s) | mínimo (s) | IQR/mediana |
| --- | --- | --- | --- |
| `static` | 0,227 | 0,220 | 7,4% |
| `guided` | 0,223 | 0,220 | 1,2% |
| `dynamic,4096` | 0,223 | 0,220 | 1,7% |

  As medianas diferem 2% e os mínimos são iguais: para este laço, de custo uniforme por caractere, o tipo de schedule não importa desde que os blocos sejam grandes. A vantagem aparente vinha de execuções curtas (60 a 90 ms), só 3 repetições e nenhum aquecimento. O que sobra de diferença é a estabilidade: o `static` teve uma série de execuções lentas (repetições 14 a 19, de 0,27 a 0,29 s), e por isso o IQR alto. Isso é coerente com o `static` esperar uma thread atrasada e com o `guided`/`dynamic` redistribuírem o trabalho, mas uma série só não basta para afirmar.
- A versão `sched` (0,223 s) ficou cerca de 12% mais lenta que a `reduction` (0,198 s), embora faça a mesma redução. Hipótese não testada: com `schedule(runtime)` a divisão do laço só é conhecida em tempo de execução e passa pelo libgomp, enquanto na `reduction` o compilador calcula a divisão estática direto no código. Também pode ser diferença de sessão de medição.

**4. Até quantas threads o speedup cresce?** Cresce até 8. Com 4 threads, uma por núcleo físico, a eficiência é 0,96 na `reduction`: quase ideal. De 4 para 8 threads (hyperthreading), o ganho é de 42% (0,282 → 0,198 s). Hipóteses:

- *Frequência*: com o turbo desligado, a frequência não cai quando mais núcleos trabalham. É a explicação mais provável para a eficiência quase 1 com 4 threads. No notebook Ryzen, com turbo, a eficiência caiu antes de 6 núcleos; a medição daqui reforça a hipótese de frequência levantada lá, com a ressalva de que são máquinas diferentes.
- *SMT*: o laço tem desvios (`isalpha`/`tolower`) que deixam unidades de execução ociosas, e a segunda thread do núcleo aproveita esses buracos. No Ryzen o ganho foi de só 8%; a diferença depende da microarquitetura.
- *Memória*: descartada. 1,26 GiB/s está muito abaixo da banda de memória; o laço é limitado por CPU.

**5. Minha versão contra a reduction.** A `matriz-pad` empata com a `reduction` com 4 threads (0,279 contra 0,282 s) e fica 6% atrás com 8 (0,210 contra 0,198 s). Faz sentido: as duas fazem um histograma por thread e uma combinação no fim. O resultado mais forte é o **padding**: sem ele, a `matriz` fica 1,9× mais lenta com 2 threads (1,048 contra 0,549 s), 2,4× com 4 (0,679 contra 0,279 s) e 1,8× com 8. Com 1 thread, as duas empatam (1,080 e 1,083 s): sem outra thread, não há com quem dividir a linha de cache. Sem padding, cada linha tem 104 bytes e as linhas de threads vizinhas dividem uma linha de cache de 64 bytes.

**T_serial contra T(1).** `reduction` com 1 thread: 1,098 contra 1,085 s, 1,1% de custo do OpenMP. No notebook, a `local` com 1 thread era bem mais rápida que a serial (0,94 contra 1,35 s), e eu atribuí isso a *aliasing*. Com o GCC 15 isso não se repetiu (1,089 contra 1,085 s), então a hipótese não se confirmou nesta máquina e neste compilador.

**6. Tipos de núcleo.** O i7-11390H tem 4 núcleos iguais (sem P/E-cores); o efeito não aparece aqui.

**CPU contra parede.** `time` sobre `omp-letters-reduction`, entrada grande, uma execução de cada:

| threads | `make_hist` (s) | real (s) | user (s) | sys (s) |
| --- | --- | --- | --- | --- |
| 1 | 1,104 | 1,238 | 1,101 | 0,135 |
| 8 | 0,282 | 0,425 | 1,758 | 0,141 |

- **Parte serial.** Nos dois casos, real − `make_hist` ≈ 0,14 s ≈ sys: é a leitura dos 256 MiB, feita por uma thread só e fora da medição de `make_hist`. Ela não acelera, então o programa inteiro acelera menos que o laço: com a mediana de 8 threads (0,198 s), o laço vai 5,5× mais rápido, mas o programa todo só 1,238 / (0,198 + 0,14) ≈ 3,7×. É a lei de Amdahl com fração serial de cerca de 11%.
- **CPU maior que a parede.** Com 1 thread, user ≈ `make_hist`. Com 8, user (1,76 s) é 6,2× a parede do laço: as 8 threads estão rodando ao mesmo tempo. Mas user cresceu 60% (1,10 → 1,76 s) para o mesmo trabalho, porque com hyperthreading cada thread ocupa uma CPU lógica pelo tempo todo, mesmo andando mais devagar por dividir o núcleo; o libgomp também gasta CPU esperando na barreira final. Por isso tempo de CPU não serve para medir desempenho paralelo; o que vale é a parede.
- Esta execução de 8 threads (0,282 s, sem aquecimento) ficou acima da mediana oficial (0,198 s), coerente com a dispersão de p = 8. As conclusões acima dependem das razões, não do valor exato.

## Contêiner contra nativo

Mesmos binários, mediana, entrada grande (razão = Docker / nativo):

| versão | p | nativo (s) | Docker (s) | razão |
| --- | --- | --- | --- | --- |
| serial | 1 | 1,085 | 1,085 | 1,00 |
| reduction | 4 | 0,282 | 0,289 | 1,02 |
| reduction | 8 | 0,198 | 0,222 | 1,12 |
| local | 8 | 0,216 | 0,226 | 1,05 |
| matriz-pad | 8 | 0,210 | 0,224 | 1,07 |
| matriz | 8 | 0,368 | 0,364 | 0,99 |

Com 1, 2 e 4 threads, o contêiner não muda o tempo (diferença ≤ 2%): ele é um processo Linux isolado por *namespaces* e *cgroups*, no mesmo kernel e nas mesmas CPUs. Com 8 threads, o Docker ficou de 5% a 12% mais lento nas versões rápidas.

Minha primeira hipótese era a entrada chegando pelo stdin do `docker run -i`. Testei lendo o arquivo dentro do contêiner (`-v "$PWD":/w`, `reduction`, 8 threads, 1 aquecimento + 10 execuções): 0,2086, 0,2469, 0,3703, 0,3572, 0,3481, 0,2963, 0,2083, 0,2092, 0,2108 e 0,2065 s, mediana 0,229 s. Duas conclusões:

- A hipótese estava mal pensada desde o início: a leitura acontece antes de o relógio de `make_hist` começar (o `time` acima mostra isso), então o stdin só poderia atrapalhar indiretamente.
- As execuções limpas (0,207 a 0,211 s) continuam cerca de 5% acima do nativo (0,198 s). Quatro execuções seguidas de 0,30 a 0,37 s indicam interferência externa no meio da série.

A diferença de 5% com 8 threads continua sem causa identificada. Ela aparece só no regime em que todas as CPUs lógicas estão ocupadas, o mesmo regime em que a dispersão passa de 5%, então não dá para separá-la do ruído com estas medições. Com até 4 threads, uma por núcleo físico, que é a configuração recomendada para este programa, o contêiner não custa nada mensurável.

## Notebook contra Ubuntu

| | Notebook (Ryzen 5 PRO 4650U, WSL2 + Docker Desktop) | Ubuntu (i7-11390H, nativo) |
| --- | --- | --- |
| Serial | 1,355 s | 1,085 s |
| Melhor | reduction, 8 threads: 0,291 s (4,65×) | reduction, 8 threads: 0,198 s (5,48×) |
| Dispersão da reduction com 1 thread | 0,93 a 1,51 s (60%) | 1,086 a 1,197 s (10%) |
| Ganho do SMT | 8% | 42% |

O controle de frequência (governador `performance`, turbo desligado) e a ausência das camadas de VM reduziram a faixa entre a execução mais rápida e a mais lenta de 60% para 10%, e a dispersão típica (IQR) ficou abaixo de 1%.
