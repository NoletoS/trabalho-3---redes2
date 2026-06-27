#!/bin/bash
# Script para configurar cenários de rede com tc qdisc
# Uso: ./tc.sh <cenario> [interface]
#   cenario: A (0% perda, 10ms delay)
#            B (5% perda, 50ms delay)
#            C (10% perda, 100ms delay)
#   interface: padrão eth0

INTERFACE=${2:-eth0}

cleanup() {
    echo "Limpando regras tc na interface $INTERFACE..."
    tc qdisc del dev "$INTERFACE" root 2>/dev/null || true
}

case "$1" in
    A)
        cleanup
        echo "Cenário A: 0% perda, 10ms delay"
        tc qdisc add dev "$INTERFACE" root netem delay 10ms
        ;;
    B)
        cleanup
        echo "Cenário B: 5% perda, 50ms delay"
        tc qdisc add dev "$INTERFACE" root netem loss 5% delay 50ms
        ;;
    C)
        cleanup
        echo "Cenário C: 10% perda, 100ms delay"
        tc qdisc add dev "$INTERFACE" root netem loss 10% delay 100ms
        ;;
    
      D)
        cleanup
        echo "Cenário D: 0% perda, 10ms delay (demonstração)"
        tc qdisc add dev "$INTERFACE" root netem delay 10ms
        ;;
        
    clean)
        cleanup
        echo "Regras tc removidas."
        ;;
    *)
        echo "Uso: $0 {A|B|C|clean} [interface]"
        echo ""
        echo "Cenários:"
        echo "  A  - 0% perda, 10ms delay"
        echo "  B  - 5% perda, 50ms delay"
        echo "  C  - 10% perda, 100ms delay"
        echo "  clean - remove todas as regras"
        exit 1
        ;;
esac

echo ""
echo "Configuração atual:"
tc qdisc show dev "$INTERFACE"
