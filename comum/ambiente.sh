#!/bin/bash
# ambiente.sh - registra a máquina e as ferramentas usadas nas medições.
# uso: comum/ambiente.sh | tee ambiente.txt
echo "data: $(date '+%Y-%m-%d %H:%M')"
LC_ALL=C lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core|Socket|NUMA|L[123]'
echo "nucleos fisicos: $(lscpu -p=socket,core | grep -v '^#' | sort -u | wc -l)"
free -h | head -2
. /etc/os-release; echo "$PRETTY_NAME"; uname -r
gcc --version | head -1
ompi_info 2>/dev/null | grep "Open MPI:" || echo "Open MPI: nao encontrado"
docker --version 2>/dev/null || echo "Docker: nao encontrado"
echo "governador: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null)"
[ -f /sys/devices/system/cpu/intel_pstate/no_turbo ] && \
    echo "turbo desligado (Intel no_turbo): $(cat /sys/devices/system/cpu/intel_pstate/no_turbo)"
true
