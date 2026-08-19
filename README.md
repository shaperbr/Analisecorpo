# Analisecorpo

Análise de **perda de peso** e **ganho muscular** a partir de fotos de
acompanhamento enviadas pelo app, usando visão computacional em Python.

Este repositório nasceu de um rascunho de uma página:

> *"Usar visão computacional para analisar perda de peso e ganho muscular
> através de fotos enviadas ao app."* — Python, foto inicial → foto posterior.

O que existe aqui é a tradução desse rascunho em um pipeline executável, com a
decisão de projeto mais importante já tomada: **o sistema compara o usuário com
ele mesmo, ao longo do tempo — não estima percentual de gordura de uma foto
isolada.** Comparação pareada é um problema resolvível com boa engenharia;
estimativa absoluta a partir de uma foto não é, e produziria números bonitos e
errados.

## Como funciona

```
foto → silhueta → landmarks → medidas proporcionais → controle de qualidade
                                                              ↓
     relatório + sobreposição  ←  comparação pareada / tendência temporal
```

Todas as medidas são **proporções da estatura detectada** (largura da cintura
dividida pela altura do corpo na imagem), nunca centímetros. É isso que faz
duas fotos tiradas a distâncias diferentes continuarem comparáveis.

![Exemplo de sobreposição antes/depois](docs/assets/exemplo-sobreposicao.png)

*Antes, depois e sobreposição alinhada pela estatura. Verde = área perdida,
roxo = área ganha. As silhuetas acima são sintéticas, geradas pelo próprio
repositório — nenhuma foto de pessoa real é usada no desenvolvimento.*

## Instalação

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .            # núcleo: numpy + pillow
pip install -e ".[cv]"      # opcional: mediapipe + opencv, para fotos reais
```

## Uso

```bash
# Pipeline completo em silhuetas sintéticas (não precisa de foto nenhuma)
analisecorpo demo --saida examples/saida

# Processar uma foto real e salvar a sessão
analisecorpo analisar foto.jpg --usuario ana --data 2026-08-01 --salvar

# Comparar a primeira com a última sessão do usuário
analisecorpo comparar --usuario ana

# Tendência de uma métrica ao longo do tempo (≥ 3 sessões)
analisecorpo evolucao --usuario ana --metrica waist_ratio

# Relatório em Markdown + imagem de sobreposição
analisecorpo relatorio --usuario ana --saida relatorios/

# Apagar todos os dados de um usuário (LGPD, art. 18)
analisecorpo apagar --usuario ana
```

Em Python:

```python
from datetime import date
from analisecorpo.pipeline import analyze_photo
from analisecorpo.compare import compare

antes = analyze_photo("jan.jpg", user_id="ana", captured_at=date(2026, 1, 6))
depois = analyze_photo("abr.jpg", user_id="ana", captured_at=date(2026, 4, 6))

resultado = compare(antes.metrics, depois.metrics, antes.quality, depois.quality,
                    antes.captured_at, depois.captured_at)
print(resultado.summary, resultado.confidence)
```

## Estrutura

| Módulo | Papel |
| --- | --- |
| `segmentation.py` | foto → máscara binária do corpo (MediaPipe ou limiar) |
| `landmarks.py` | alturas anatômicas (ombro, cintura, quadril, joelho) |
| `geometry.py` | largura do tronco isolando os braços |
| `metrics.py` | medidas normalizadas pela estatura |
| `quality.py` | recusa fotos que não seguem o protocolo de captura |
| `compare.py` | comparação pareada, veredito e tendência |
| `report.py` | Markdown + sobreposição das silhuetas |
| `storage.py` | persistência das sessões (sem guardar a foto) |
| `synthetic.py` | silhuetas paramétricas para testes e demo |
| `pipeline.py` / `cli.py` | orquestração e linha de comando |

## Documentação

- [`docs/arquitetura.md`](docs/arquitetura.md) — pipeline, decisões de projeto e integração com o app
- [`docs/metricas.md`](docs/metricas.md) — o que cada medida significa e como ler o veredito
- [`docs/guia-captura.md`](docs/guia-captura.md) — protocolo de foto (a parte que mais afeta o resultado)
- [`docs/privacidade-lgpd.md`](docs/privacidade-lgpd.md) — tratamento de dado pessoal sensível
- [`docs/roadmap.md`](docs/roadmap.md) — o que falta para virar produto

## Testes

```bash
pip install -e ".[dev]"
pytest
```

A suíte usa silhuetas sintéticas com **verdade-fundamental**: a largura
desenhada é conhecida, então dá para afirmar que a medida extraída bate com ela
e que a normalização realmente cancela a distância da câmera.

## Limites honestos

- Não estima percentual de gordura, massa magra em quilos nem peso. Não
  substitui balança, adipômetro ou bioimpedância.
- Não é dispositivo médico e não produz diagnóstico.
- Variações abaixo de ~2,5% ficam dentro do ruído de recaptura e são
  reportadas como "estável" de propósito.
- Roupa larga, braços colados ao corpo, rotação de tronco e mudança de
  distância degradam a leitura — por isso o módulo de qualidade recusa fotos
  fora do protocolo em vez de reportar progresso inventado.

## Licença

MIT — veja [LICENSE](LICENSE).
