#!/usr/bin/env bash
set -euo pipefail

# Controle manual de foco da Arducam IMX519.
# Jetson ODS: I2C 10, controlador 0x0C.
# Protocolo baseado no exemplo oficial da Arducam:
# https://github.com/ArduCAM/Jetson_IMX519_Focus_Example

if [[ $# -ne 1 || ! "$1" =~ ^[0-9]+$ ]]; then
    echo "Uso: sudo ./scripts/p4_foco_imx519.sh <0-1000>"
    exit 1
fi

FOCO=$1

if (( FOCO > 1000 )); then
    echo "Erro: foco deve estar entre 0 e 1000."
    exit 1
fi

if (( EUID != 0 )); then
    echo "Erro: execute com sudo."
    exit 1
fi

if [[ ! -r /sys/bus/i2c/devices/10-001a/name ]] ||
   [[ $(cat /sys/bus/i2c/devices/10-001a/name) != imx519 ]]; then
    echo "Erro: IMX519 nao encontrada no I2C 10."
    exit 1
fi

if [[ -e /sys/bus/i2c/devices/10-000c/driver ]]; then
    echo "Erro: controlador de foco gerenciado por driver."
    exit 1
fi

if ! command -v i2cset >/dev/null; then
    echo "Erro: i2cset nao instalado."
    exit 1
fi

VALOR=$((FOCO * 4095 / 1000))
VALOR=$((VALOR << 4))

printf -v ALTO '0x%02x' "$((VALOR >> 8))"
printf -v BAIXO '0x%02x' "$((VALOR & 255))"

i2cset -y 10 0x0c 0x02 0x00
i2cset -y 10 0x0c 0x00 "$ALTO"
i2cset -y 10 0x0c 0x01 "$BAIXO"

echo "IMX519: foco $FOCO/1000 solicitado."
