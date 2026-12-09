
## Resultado oficial do OpenMP (09/12/2026, 13:43)

Passada única com 30 repetições para p = 4 e 8. Todas as configurações com p = 4 ficaram com IQR/mediana ≤ 5%. As que passaram de 5% são todas com p = 8 (local, matriz-pad e reduction): com hyperthreading, as 8 CPUs lógicas ficam ocupadas e a variabilidade aumenta. Registrado como achado, sem remedição.

## Pendências do OpenMP (09/12/2026, ~18h)

| Medição | Resultado | Decisão |
| --- | --- | --- |
| `mede_schedule.sh` (8 threads, entrada média, 3 execuções) | `guided` 0,056 s e `dynamic,4096` 0,061 s, contra `static` 0,090 s; `dynamic,1` 17× mais lento | Achado novo em relação ao notebook; exploratório, fora do protocolo |
| `time`, `reduction`, 1 e 8 threads | Leitura serial de ≈ 0,14 s (sys); user sobe 60% com hyperthreading | Entrou na Análise (Amdahl, CPU contra parede) |
| Docker lendo o arquivo dentro do contêiner | Mediana 0,229 s; execuções limpas 0,207–0,211 s, ainda ≈ 5% acima do nativo; 4 execuções lentas seguidas (interferência) | Hipótese do stdin descartada: a leitura fica fora do relógio de `make_hist`. Diferença com 8 threads segue sem causa identificada |

## Pendências do OpenMP (09/12/2026, ~18h)

| Medição | Resultado | Decisão |
| --- | --- | --- |
| `mede_schedule.sh` (8 threads, entrada média, 3 execuções) | `guided` 0,056 s e `dynamic,4096` 0,061 s, contra `static` 0,090 s; `dynamic,1` 17× mais lento | Achado novo em relação ao notebook; exploratório, fora do protocolo |
| `time`, `reduction`, 1 e 8 threads | Leitura serial de ≈ 0,14 s (sys); user sobe 60% com hyperthreading | Entrou na Análise (Amdahl, CPU contra parede) |
| Docker lendo o arquivo dentro do contêiner | Mediana 0,229 s; execuções limpas 0,207–0,211 s, ainda ≈ 5% acima do nativo; 4 execuções lentas seguidas (interferência) | Hipótese do stdin descartada: a leitura fica fora do relógio de `make_hist`. Diferença com 8 threads segue sem causa identificada |
