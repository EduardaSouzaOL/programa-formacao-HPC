/* mini-icx-bug.c - reproduz o erro do icx com 1 thread (sem corrida possível).
 * 4000 letras 'a' seguidas; o certo é h[a] = 4000.
 *   icx -O2 -march=tigerlake -qopenmp mini-icx-bug.c && OMP_NUM_THREADS=1 ./a.out
 *     -> h[a] = 1000   (icx 2026.2.0; certo com -march=core-avx2 ou -fno-vectorize)
 * O laço vira gather + 1 + scatter de 4 posições do hist privado, sem vpconflictd:
 * quando as 4 posições são a mesma letra, só um incremento fica. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
int main(void){ size_t n=4000; char *s=malloc(n); memset(s,'a',n); int h[26]={0};
#pragma omp parallel for reduction(+:h[:26])
 for(size_t i=0;i<n;i++){ const unsigned char c=s[i]; if(isalpha(c)) h[tolower(c)-'a']++; }
 printf("h[a] = %d (certo: 4000)\n",h[0]); free(s); return 0;}
