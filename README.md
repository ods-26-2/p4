# P4 — Fonte de Vídeo

**ODS 2026/2 | Squad SIS-2 — Sinal e Dispositivo**

Componente responsável por capturar e disponibilizar frames de vídeo para os demais componentes do sistema ODS.

O P4 suporta câmeras físicas conectadas à Jetson e arquivos MP4 utilizados como fontes simuladas. Os frames são disponibilizados por memória compartilhada (SHM), enquanto seus eventos e metadados podem ser publicados no Apache Kafka.

## Visão geral

```text
IMX519 ────┐
IMX477 ────┼──> P4 ──> SHM ────> Consumidores de vídeo
MP4 ───────┘       └──> Kafka ──> Consumidores de eventos
```

O P4 não executa reconhecimento de imagens ou outras tarefas de inteligência artificial. Sua função é fornecer os dados necessários para os componentes consumidores.

## Funcionalidades

| Funcionalidade | Estado |
|---|---|
| Captura pela IMX519 | Validada |
| Captura pela IMX477 | Validada |
| Simulação de câmera com MP4 | Validada |
| Publicação de frames pelo SHM | Validada |
| Múltiplos consumidores no mesmo SHM | Validada em teste |
| Publicação de eventos no Kafka | Validada |
| Consumo independente dos eventos Kafka | Validado |
| Inicialização automática sob demanda | Não implementada |

As câmeras foram validadas individualmente. Os testes realizados não substituem uma validação prolongada da operação integrada.

## Pré-requisitos

O ambiente de referência é uma **NVIDIA Jetson Orin**, com:

- Python e ambiente virtual em `venv/`;
- dependências de `requirements.txt`;
- GStreamer e bindings Python (`gi`);
- dispositivos V4L2 e drivers das câmeras;
- Kafka acessível, quando utilizado.

Os scripts abaixo pressupõem o ambiente da Jetson já configurado.

## Início rápido

Execute os comandos a partir da raiz do repositório.

### Iniciar uma câmera física

IMX519:

```bash
./scripts/p4_demo.sh imx519
```

IMX477:

```bash
./scripts/p4_demo.sh imx477
```

### Iniciar uma câmera simulada

```bash
./scripts/p4_demo.sh video
```

Por padrão, o script utiliza:

```text
../videos/VER5.mp4
```

Para selecionar outro arquivo:

```bash
./scripts/p4_demo.sh video ~/SIS-2/videos/NOME_SQUAD.mp4
```

As fontes são iniciadas manualmente. Utilize `Ctrl+C` para encerrar a captura.

Os comandos acima habilitam o SHM, mas mantêm o Kafka desativado.

## Consumir um frame pelo SHM

Com o P4 em execução, abra outro terminal.

IMX519:

```bash
./scripts/p4_ler.sh imx519
```

IMX477:

```bash
./scripts/p4_ler.sh imx477
```

Vídeo MP4:

```bash
./scripts/p4_ler.sh video
```

O consumidor independente recupera o frame, exibe os metadados e salva uma imagem PNG.

As câmeras físicas enviam dados RAW Bayer (`RG10`). O leitor utiliza `src/image_processing.py` para gerar uma imagem BGR8 visualizável, com decodificação RAW10, demosaicing, balanço de branco aproximado e correção gamma.

**O RAW original permanece inalterado no SHM.** O processamento visual foi testado nas câmeras IMX477 e IMX519, incluindo inspeção de imagens recebidas pelo SHM. O tratamento não substitui uma calibração colorimétrica.

## Integração com outros squads

O P4 fornece frames e metadados para os demais
componentes do ODS por meio de duas interfaces:

- **SHM (GStreamer):** transporte dos frames e metadados.
- **Kafka:** publicação de eventos e metadados, sem pixels.

### Como iniciar o P4

Na Jetson, a partir da raiz do repositório:

    ./scripts/p4_demo.sh imx519
    ./scripts/p4_demo.sh imx477
    ./scripts/p4_demo.sh video ../videos/VER6.mp4

Execute somente a fonte desejada. O produtor
permanece ativo até ser interrompido com Ctrl+C.

### Exemplo de leitura de um frame

Em outro terminal da Jetson:

    ./scripts/p4_ler.sh imx519
    ./scripts/p4_ler.sh imx477
    ./scripts/p4_ler.sh video

O leitor recebe um frame, interpreta o protocolo
P4R1, exibe metadados e salva uma imagem PNG.

### Exemplo de leitura contínua

O projeto também fornece um consumidor que recebe
frames continuamente pelo SHM:

    python examples/consumidor_continuo.py --fonte imx519

    python examples/consumidor_continuo.py --fonte imx477

    python examples/consumidor_continuo.py --fonte video

Para limitar a quantidade de frames:

    python examples/consumidor_continuo.py --fonte video --limite 100

O consumidor disponibiliza a função
`processar_frame(metadata, pixels)` como ponto
de integração para os demais squads.

Cada squad pode adaptar essa função para
processar os frames conforme sua necessidade.

O exemplo recebe os pixels originais do SHM,
sem realizar processamento visual obrigatório.

### Formatos recebidos

| Fonte | Formato | Socket SHM |
|---|---|---|
| IMX519 | RG10 (RAW10) | `/tmp/p4_imx519_shm` |
| IMX477 | RG10 (RAW10) | `/tmp/p4_imx477_shm` |
| MP4 | BGR8 | `/tmp/p4_file_shm` |

As câmeras CSI entregam frames RAW10 sem conversão
para BGR no produtor.

O arquivo `src/image_processing.py` fornece uma
conversão de referência para visualização.

### Documentação e código de referência

- [Guia completo de integração](docs/integracao-consumidores.md)
- [Consumidor contínuo](examples/consumidor_continuo.py)
- [Leitor de um frame](scripts/p4_ler.sh)
- [Protocolo P4R1](src/shm_protocol.py)
- [Conversão RAW10](src/image_processing.py)

**Importante:** os consumidores SHM precisam
executar na mesma máquina que o produtor P4.

Para aplicações remotas, será necessário definir
outro mecanismo de transporte dos frames.

A integração efetiva com os demais squads
ainda depende de validação conjunta.

---

## Controle de foco da IMX519

Para ajustar manualmente a lente na Jetson validada:

```bash
sudo ./scripts/p4_foco_imx519.sh 200
```

O foco é independente do transporte RAW10. Consulte [os testes de foco](docs/foco-imx519.md).

Os arquivos MP4 são reproduzidos continuamente em loop. Ao chegar ao fim, a fonte retorna ao primeiro quadro, mantendo a sessão, a numeração crescente dos frames e o ritmo de reprodução. Para encerrar, utilize `Ctrl+C`.

## Publicação e consumo Kafka

Para transmitir um MP4 continuamente com Kafka ativado:

```bash
./scripts/p4_demo.sh kafka
```

Consultar os eventos publicados:

```bash
./scripts/p4_kafka_ler.sh
```

No modo Kafka contínuo, o P4 publica um evento de início de sessão e um evento por frame. O leitor de demonstração ainda utiliza verificações históricas de 60 frames.

Tópicos utilizados:

| Tópico | Conteúdo |
|---|---|
| `ods.session.started` | Identificação do início de uma sessão |
| `ods.p4.frame` | Metadados dos frames |

**Os pixels não são enviados pelo Kafka.** As imagens são disponibilizadas pelo SHM.

## Interfaces de saída

| Fonte | Socket SHM | Formato validado |
|---|---|---|
| IMX519 | `/tmp/p4_imx519_shm` | 1920×1080, RG10 |
| IMX477 | `/tmp/p4_imx477_shm` | 1920×1080, RG10 |
| MP4 | `/tmp/p4_file_shm` | BGR8, conforme vídeo |

Os pacotes SHM utilizam o protocolo `P4R1`, contendo cabeçalho JSON e bytes dos pixels.

**O SHM é local à Jetson.** Consumidores em outras máquinas não acessam diretamente esses sockets. Para transferência remota de imagens, será necessário um mecanismo adicional.

## Testes automatizados

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

A suíte automatizada mais recente teve 25 testes aprovados, incluindo o teste de reprodução contínua de MP4.

## Documentação

- [Demonstração da Sprint 3](docs/demonstracao-sprint3.md) — roteiro de execução, resultados e pontos para apresentação.
- [Referência técnica](docs/referencia-tecnica.md) — documentação detalhada anterior, preservada para consulta.

## Limitações e próximos passos

Atualmente, as fontes são iniciadas e encerradas manualmente. Ainda é necessário definir com a arquitetura geral do ODS se elas deverão permanecer continuamente ativas ou ser controladas sob demanda.

A versão atual também possui um socket compartilhado para fontes MP4, não oferecendo isolamento entre diferentes arquivos executados simultaneamente.

A sincronização efetiva com o componente P5 e a integração com consumidores reais dos demais squads ainda dependem de validação conjunta.

## Equipe

**Squad SIS-2 — Sinal e Dispositivo**

- Arthur Carvalho
- João Lucas
- Felipe de Araujo
