# Arquitetura

## Do rascunho ao sistema

O rascunho original define três coisas: **fotos enviadas ao app**, **Python** e
uma **seta de progresso entre duas fotos**. A seta é a parte mais informativa:
ela diz que o produto é comparação temporal do usuário consigo mesmo, e não
medição absoluta. Toda a arquitetura decorre disso.

## Pipeline

```
      foto (JPEG/PNG)
            │
            ▼
  ┌───────────────────┐   segmentation.py
  │ silhueta (máscara)│   MediaPipe Selfie Segmentation  ou  limiar de fundo
  └───────────────────┘
            │
            ▼
  ┌───────────────────┐   landmarks.py
  │ alturas anatômicas│   MediaPipe Pose  ou  heurística antropométrica
  └───────────────────┘
            │
            ▼
  ┌───────────────────┐   metrics.py + geometry.py
  │ medidas / estatura│   larguras de tronco isolando os braços
  └───────────────────┘
            │
            ├────────────► quality.py ── recusa a foto se fugir do protocolo
            ▼
  ┌───────────────────┐   storage.py
  │ sessão persistida │   JSON por usuário, sem a imagem
  └───────────────────┘
            │
            ▼
  ┌───────────────────┐   compare.py
  │ comparação/tendência│ veredito + confiança + ressalvas
  └───────────────────┘
            │
            ▼
     report.py → Markdown + PNG de sobreposição
```

## Decisões de projeto

### 1. Proporção, nunca centímetro

Uma foto não carrega escala métrica: a mesma pessoa a 2 m e a 3 m da câmera
ocupa números de pixels completamente diferentes. Medir em pixels e comparar
entre sessões mede a distância da câmera, não o corpo.

A solução é normalizar tudo pela **estatura detectada na própria imagem**
(topo da cabeça → tornozelo). A altura de uma pessoa adulta não muda entre uma
foto e outra, então serve como régua interna. O resultado é adimensional e
comparável. O teste `test_medida_e_invariante_a_distancia_da_camera` fixa essa
propriedade.

### 2. Largura do tronco, não largura da linha

Medir a extensão total de uma linha da máscara somaria os braços à cintura. O
módulo `geometry.py` mede apenas o **run contíguo que contém o eixo do corpo**,
descartando os segmentos dos braços. Quando os braços estão colados ao tronco e
não há fresta, a medida de braço devolve `None` em vez de um valor errado — é
preferível perder a métrica a reportar progresso falso.

### 3. Qualidade antes de conclusão

Entre duas fotos com semanas de diferença, a variação de captura (ângulo,
distância, luz, postura) costuma ser **maior** que a variação corporal real.
`quality.py` avalia enquadramento, distância, iluminação e inclinação de
ombro/quadril, e o score entra multiplicando a confiança da comparação. Foto
abaixo de `MIN_SCORE` não deve gerar veredito.

### 4. Piso de ruído explícito

`compare.NOISE_FLOOR = 2,5%`. Abaixo disso a variação é reportada como não
significativa e o veredito vira "estável". Um sistema que anuncia "-0,8% de
cintura!" a cada foto perde a confiança do usuário na primeira vez que ele
percebe que o número oscila sozinho.

### 5. Backends plugáveis

Cada etapa tem duas implementações:

| Etapa | Produção (fotos reais) | Núcleo (sem dependência pesada) |
| --- | --- | --- |
| Silhueta | `MediaPipeSegmenter` | `ThresholdSegmenter` |
| Landmarks | `from_mediapipe` (dá inclinações) | `from_mask` (heurística) |

O backend leve mantém a suíte de testes e a demo rodando com apenas numpy e
pillow, e serve de referência para validar o backend pesado. A escolha `auto`
usa MediaPipe quando instalado e cai no leve quando não.

## Integração com o app

O pacote é uma biblioteca; o app conversa com ele por uma camada fina:

```
app (upload da foto)
      │  HTTPS, foto + user_id + data
      ▼
API (FastAPI)  ──► fila de processamento (worker)
      │                     │
      │                     ├─ pipeline.analyze_photo
      │                     ├─ storage.save (métricas)
      │                     └─ descarte/cifragem da imagem
      ▼
resposta: sessão + comparação com a sessão anterior
```

Pontos de atenção na integração:

- **Processamento assíncrono.** MediaPipe em imagem grande leva centenas de ms;
  não segure a requisição do upload.
- **Feedback imediato de qualidade.** O ideal é rodar `quality.evaluate` ainda
  no cliente (ou em uma chamada rápida) para pedir nova foto enquanto o usuário
  ainda está na frente da câmera. Recusar depois é frustrante.
- **Guia de enquadramento na câmera do app.** Silhueta-fantasma na tela e
  marcação de pés/cabeça reduzem mais o erro do que qualquer melhoria de
  modelo.
- **`SessionStore` é referência, não produção.** Troque por um repositório com
  banco cifrado mantendo a mesma interface (`save`, `list`, `get`,
  `delete_user`).

## O que este projeto deliberadamente não faz

- Não estima percentual de gordura corporal a partir de uma foto. A literatura
  mostra erro alto fora de condições laboratoriais e o número seria usado como
  se fosse medida clínica.
- Não compara usuários entre si nem contra "padrões" de referência.
- Não guarda a imagem no repositório de sessões.
