# Controle de foco — IMX519

## Ambiente validado

- Hardware: NVIDIA Jetson Orin
- Kernel: 5.15.148-tegra
- Sensor: IMX519
- Dispositivo: /dev/video1
- Barramento I2C: 10
- Sensor I2C: 0x1A
- Controlador de foco: 0x0C

## Testes realizados

O controlador respondeu no endereço 0x0C.

O controle manual da lente foi testado usando
o exemplo oficial da Arducam.

| Posicao | Resultado visual |
|---|---|
| 200 | Melhor nitidez entre as posicoes testadas |
| 500 | Imagem desfocada |
| 800 | Imagem fortemente desfocada |

A melhor posicao observada foi 200 para a cena
do laboratorio. Nao representa uma calibracao
universal da camera.

## Utilizacao

A partir da raiz do P4:

sudo ./scripts/p4_foco_imx519.sh 200

O script ajusta o foco independentemente da
captura de video.

O transporte RAW10 por SHM permanece inalterado.

## Limitacoes

- Foco manual por software.
- Autofocus ainda nao implementado.
- Requer permissao de acesso ao I2C.
- Configuracao validada apenas na Jetson ODS.
- O comando solicita a posicao, mas nao confirma
  a posicao fisica por leitura do atuador.

## Referencia

Arducam — Jetson IMX519 Focus Example
https://github.com/ArduCAM/Jetson_IMX519_Focus_Example
