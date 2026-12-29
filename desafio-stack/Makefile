# Fase 4: as mesmas três versões (OpenMP, MPI e híbrido) e a serial, compiladas com
# duas stacks e quatro conjuntos de flags. Rode DENTRO do contêiner da stack.
#
#   make STACK=gcc    OPT=O3     compila em bin/gcc-O3/
#   make STACK=oneapi todas      compila os 4 conjuntos de flags da stack
#   make STACK=llvm   OPT=O3     compila em bin/llvm-O3/
#   make clean                   apaga bin/
#
# STACK: gcc (gcc + mpicc do Open MPI + libgomp)
#        oneapi (icx + mpiicx do Intel MPI + libiomp5)
#        llvm   (clang + MPICH + libomp)
# OPT:   O2      -O2                                (o que usamos até agora)
#        O3      -O3
#        nativo  -O3 -march=native                  (AVX-512 no i7-11390H)
#        fast    -O3 -march=native -ffast-math

STACK ?= gcc
OPT   ?= O2

ifeq ($(STACK),gcc)
  CC    = gcc
  MPICC = mpicc
  OMP   = -fopenmp
else ifeq ($(STACK),oneapi)
  CC    = icx
  MPICC = mpiicx
  OMP   = -qopenmp
else ifeq ($(STACK),llvm)
  # Sem o mpicc do MPICH: no Ubuntu ele acrescenta -flto=auto (flag de quem empacotou),
  # o que mudaria a otimização só nesta stack. O clang recebe direto o include e a lib.
  MPIDIR = /usr/lib/x86_64-linux-gnu/mpich
  CC     = clang
  MPICC  = clang -I$(MPIDIR)/include -L$(MPIDIR)/lib -lmpich
  OMP    = -fopenmp
else
  $(error STACK deve ser gcc, oneapi ou llvm)
endif

FLAGS_O2     = -O2
FLAGS_O3     = -O3
FLAGS_nativo = -O3 -march=native
FLAGS_fast   = -O3 -march=native -ffast-math
ifeq ($(FLAGS_$(OPT)),)
  $(error OPT deve ser O2, O3, nativo ou fast)
endif
CFLAGS = -std=c99 -Wall -Wextra -Wpedantic $(FLAGS_$(OPT))

D    = bin/$(STACK)-$(OPT)
PROG = $(D)/letters $(D)/omp-reduction $(D)/mpi-arquivo $(D)/hibrido \
       $(D)/omp-local $(D)/hibrido-local

.RECIPEPREFIX = >
.PHONY: all todas clean

all: $(PROG)

todas:
> for o in O2 O3 nativo fast; do $(MAKE) --no-print-directory STACK=$(STACK) OPT=$$o || exit 1; done

$(D):
> mkdir -p $@

$(D)/letters: ../desafio-hibrido/letters.c | $(D)
> $(CC) $(CFLAGS) $< -o $@

$(D)/omp-reduction: ../desafio-openmp/omp-letters-reduction.c | $(D)
> $(CC) $(CFLAGS) $(OMP) $< -o $@

$(D)/mpi-arquivo: ../desafio-mpi/mpi-letters-arquivo.c | $(D)
> $(MPICC) $(CFLAGS) $< -o $@

$(D)/hibrido: ../desafio-hibrido/hibrido-letters.c | $(D)
> $(MPICC) $(CFLAGS) $(OMP) $< -o $@

# variantes sem reduction de vetor (contornam o erro do icx com AVX-512)
$(D)/omp-local: ../desafio-openmp/omp-letters-local.c | $(D)
> $(CC) $(CFLAGS) $(OMP) $< -o $@

$(D)/hibrido-local: ../desafio-hibrido/hibrido-letters.c | $(D)
> $(MPICC) $(CFLAGS) $(OMP) -DHIST_LOCAL $< -o $@

clean:
> rm -rf bin
