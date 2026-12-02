# P4 — Guia de integração para consumidores

## 1. Objetivo

Este documento explica como outros componentes do ODS
podem consumir os frames e metadados produzidos pelo P4.

O P4 disponibiliza:

- Frames pelo GStreamer + memória compartilhada (SHM).
- Metadados e eventos pelo Apache Kafka, quando ativado.

Os pixels NÃO são transmitidos pelo Kafka.

## 2. Requisitos de integração

O consumidor SHM precisa executar na mesma máquina
que o produtor P4.

No ambiente validado, essa máquina é a NVIDIA Jetson Orin.

Requisitos para os exemplos Python:

- GStreamer com shmsrc e appsink.
- Python e bindings gi/PyGObject.
- Dependências do P4 instaladas.
- Acesso aos sockets locais.

O P4 deve estar em execução antes do consumidor.

## 3. Iniciar o produtor

Na raiz do repositório:

IMX519:

    ./scripts/p4_demo.sh imx519

IMX477:

    ./scripts/p4_demo.sh imx477

Vídeo MP4:

    ./scripts/p4_demo.sh video ../videos/VER6.mp4

Os MP4 são reproduzidos continuamente em loop.

Para encerrar o produtor, pressione Ctrl+C.

## 4. Endereços SHM

| Fonte | Socket | Formato |
|---|---|---|
| IMX519 | /tmp/p4_imx519_shm | RG10 |
| IMX477 | /tmp/p4_imx477_shm | RG10 |
| MP4 | /tmp/p4_file_shm | BGR8 |

Os sockets pertencem à Jetson.

Atualmente, todas as fontes MP4 compartilham um
único endereço de socket. Não inicie dois produtores
MP4 simultaneamente nesse socket.

## 5. Exemplos fornecidos

### Leitura de um frame

    ./scripts/p4_ler.sh imx519
    ./scripts/p4_ler.sh imx477
    ./scripts/p4_ler.sh video

O script recebe um frame, interpreta o protocolo,
calcula SHA-256 e salva uma imagem PNG.

### Leitura contínua

    python examples/consumidor_continuo.py --fonte imx519

    python examples/consumidor_continuo.py --fonte imx477

    python examples/consumidor_continuo.py --fonte video

Para limitar a quantidade de frames recebidos:

    python examples/consumidor_continuo.py --fonte video --limite 100

Para encerrar a leitura contínua, utilize Ctrl+C.

O consumidor contínuo chama a função
processar_frame(metadata, pixels).

Outros squads podem substituir essa função pelo
processamento de seus próprios componentes.

O exemplo não garante recebimento sem perdas.

## 6. Contrato SHM — P4R1

O P4 envia um pacote por frame através do GStreamer.

Estrutura binária:

1. Identificador ASCII "P4R1" (4 bytes).
2. Tamanho do JSON (uint32, big-endian, 4 bytes).
3. Cabeçalho JSON UTF-8 (tamanho variável).
4. Bytes da imagem (tamanho definido por data_size).

Os caps do GStreamer utilizam:

    application/x-ods-frame,version=1

Outros campos de caps incluem width, height,
storage-bits e framerate=0/1.

A implementação de referência está em:

    src/shm_protocol.py

O consumidor deve utilizar ler_cabecalho(pacote)
para separar metadados e pixels.

### Campos principais

| Campo | Descrição |
|---|---|
| source_id | Identificação da fonte |
| session_id | Identificação da sessão |
| frame_id | Número sequencial do frame |
| timestamp | Timestamp do driver, quando disponível |
| width | Largura |
| height | Altura |
| format | RG10 ou BGR8 |
| raw | Indica se os pixels são dados brutos |
| data_size | Quantidade de bytes dos pixels |

O cabeçalho pode conter campos temporais adicionais.
Os consumidores devem tolerar campos opcionais.

## 7. Formatos de imagem

### Câmeras CSI — RG10

Na Jetson validada, os frames RAW10 Bayer são
transportados em contêineres de 16 bits
little-endian (T_R16), com os 10 bits úteis
alinhados nos bits superiores.

Tamanho esperado:

    width * height * 2 bytes

Para 1920x1080:

    4147200 bytes

O consumidor deve interpretar o mosaico Bayer.

O projeto disponibiliza um exemplo de conversão:

    src/image_processing.py

Função:

    raw10_to_bgr8(data, width, height)

A conversão serve para visualização e inclui
ajustes aproximados de imagem.

O P4 não modifica o RAW10 antes da publicação.

### Vídeos MP4 — BGR8

Os frames são decodificados para BGR8.

Tamanho esperado:

    width * height * 3 bytes

Para reconstrução em NumPy:

    imagem = np.frombuffer(
        pixels, dtype=np.uint8
    ).reshape(height, width, 3)

O FPS e a resolução são obtidos do arquivo.

## 8. Timestamps

### Câmeras CSI

O campo timestamp representa o timestamp original
fornecido pelo driver.

A normalização opcional para CLOCK_MONOTONIC_RAW
pode adicionar:

- timestamp_monotonic_raw_ns
- timestamp_monotonic_raw_clock
- received_at_monotonic_raw_ns
- received_at_monotonic_raw_clock

A normalização depende da configuração da captura.

Não interpretar automaticamente timestamps
monotônicos como datas UTC.

### Arquivos MP4

Para MP4, timestamp é null porque o P4 não dispõe
de um instante de captura física original.

O campo received_at_monotonic_raw_ns representa
o instante de reprodução simulada na Jetson.

O timestamp de apresentação original do MP4 (PTS)
não é atualmente publicado separadamente.

Em loop, frame_id continua crescente e a sessão
é mantida, mesmo quando o arquivo reinicia.

## 9. Kafka

Tópicos publicados pelo P4:

- ods.session.started
- ods.p4.frame

O primeiro anuncia uma sessão.
O segundo publica eventos com metadados de frames.

Os eventos incluem source_id, session_id e payload.
O evento de frame contém frame_id, dimensões,
formato, FPS e informações temporais disponíveis.

O campo occurred_at representa o instante UTC
de geração do evento.

O Kafka não transporta os bytes da imagem.

Para iniciar uma demonstração com Kafka:

    ./scripts/p4_demo.sh kafka ../videos/VER6.mp4

O broker deve estar disponível e autorizado.

O script scripts/p4_kafka_ler.sh é um leitor
histórico de demonstração, que consulta eventos
recentes. Ele não é um consumidor contínuo de
produção e conserva verificações do teste antigo
de 60 frames e uma partição.

## 10. Limitações e responsabilidades

- SHM é local ao host produtor.
- Kafka não disponibiliza os pixels.
- Não há garantia de entrega de todos os frames.
- O P4 não realiza reconhecimento de imagens.
- Consumidores devem interpretar RG10/BGR8.
- O exemplo contínuo é uma base de integração,
  não um consumidor de produção completo.
- Fontes são iniciadas manualmente.
- Integração com consumidores reais dos outros
  squads ainda requer validação conjunta.

Para consumidores em outras máquinas, será
necessário definir um transporte remoto de vídeo
ou executar o processamento na Jetson.
