# Projeto híbrido MPI+OpenMP (Formação HPC, CESAR), fase 3.
#
#   make                  compila letters (serial), gerar_texto e hibrido-letters
#   make entradas         gera os 3 textos de entrada e confere o SHA-256
#   make clean            apaga os executáveis (código e entradas ficam)

CC      = gcc
MPICC   = mpicc
CFLAGS  ?= -std=c99 -Wall -Wextra -Wpedantic -O2
SHA256  := $(shell command -v sha256sum 2>/dev/null || echo "shasum -a 256")

.RECIPEPREFIX = >
.PHONY: all entradas clean

all: letters gerar_texto hibrido-letters

hibrido-letters: hibrido-letters.c
> $(MPICC) $(CFLAGS) -fopenmp $< -o $@

letters: letters.c
> $(CC) $(CFLAGS) $< -o $@

gerar_texto: gerar_texto.c
> $(CC) $(CFLAGS) $< -o $@

# pequena: depurar (instantâneo) · media: conferir · grande: medir
entradas: gerar_texto
> mkdir -p entradas
> ./gerar_texto 1M   > entradas/pequena.txt
> ./gerar_texto 64M  > entradas/media.txt
> ./gerar_texto 256M > entradas/grande.txt
> $(SHA256) -c entradas.sha256

clean:
> rm -f letters gerar_texto hibrido-letters serial.out par.out vazio.txt tres.txt
