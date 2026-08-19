# Métricas e interpretação

## As medidas

Todas as larguras são medidas na silhueta e divididas pela estatura detectada
na mesma foto. São, portanto, adimensionais.

| Métrica | O que é | Lê-se como |
| --- | --- | --- |
| `shoulder_ratio` | largura na altura do acrômio (inclui deltoide) | massa de tronco superior |
| `chest_ratio` | largura na altura do tórax | massa de tronco superior |
| `waist_ratio` | largura no ponto mais estreito entre tórax e quadril | gordura abdominal |
| `hip_ratio` | largura na altura do quadril | estrutura + gordura de quadril |
| `thigh_ratio` | largura de uma coxa logo abaixo do quadril | massa de perna |
| `arm_ratio` | largura do braço no meio do úmero (quando há fresta) | massa de braço |
| `waist_to_hip` | cintura ÷ quadril | proxy 2D da relação cintura-quadril |
| `shoulder_to_waist` | ombro ÷ cintura | "V-taper"; sobe na recomposição |
| `area_ratio` | área da silhueta ÷ estatura² | volume aparente total |

`shoulder_ratio` inclui o deltoide de propósito: em uma foto frontal não existe
maneira honesta de separar largura óssea (biacromial) de massa muscular do
ombro, e é justamente a massa que muda com treino.

## O veredito

`compare.classify` cruza dois eixos — cintura e tronco superior — depois de
filtrar o que está abaixo do piso de ruído:

| Cintura | Tronco | Veredito |
| :---: | :---: | --- |
| ↓ | ↑ | `recomposicao` — o cenário mais desejado |
| ↓ | = | `perda_de_gordura` |
| ↓ | ↓ | `perda_de_peso_geral` |
| = | ↑ | `ganho_muscular` |
| ↑ | ↑ | `ganho_de_massa_misto` |
| ↑ | =/↓ | `ganho_de_gordura` |
| = | = | `estavel` |

O veredito vem acompanhado de:

- **confiança** — produto dos scores de qualidade das duas fotos, com
  penalidades extras para mudança grande de enquadramento e intervalo curto;
- **ressalvas** — lista textual do que atrapalhou a leitura.

Um veredito com confiança baixa deve ser mostrado ao usuário como "não deu para
concluir, tire outra foto seguindo o guia", nunca como resultado.

## Piso de ruído

`NOISE_FLOOR = 0.025` (2,5%). A recaptura da mesma pessoa no mesmo dia varia
tipicamente 1–2% nas larguras normalizadas por causa de respiração, postura,
roupa e distância. Reportar variação abaixo disso é reportar ruído.

Consequência prática: **intervalos curtos não geram veredito útil.** Com uma
foto por semana, espere 3–4 semanas até a mudança real superar o ruído. O
código emite ressalva explícita para intervalos menores que 7 dias.

## Tendência

Com 3 ou mais sessões, `compare.trend` ajusta uma reta por mínimos quadrados
sobre o tempo em dias e devolve a inclinação (variação da métrica por dia). A
tendência é mais robusta que a comparação pareada: uma foto ruim no meio da
série desloca pouco a reta, mas pode dominar completamente uma comparação de
dois pontos.

Regra prática para o app: mostre **comparação pareada** para o "antes e depois"
e **tendência** para o número de progresso.

## Validação

O que a suíte de testes garante hoje, usando silhuetas sintéticas de largura
conhecida:

- a medida extraída bate com a largura desenhada (5–12% de tolerância conforme
  a região);
- a mesma forma a distâncias diferentes produz as mesmas proporções;
- aumentar a cintura desenhada aumenta a cintura medida;
- braço colado ao corpo devolve `None` em vez de número errado;
- cada veredito da tabela acima sai da combinação correta de variações.

O que **ainda não** está validado, e precisa estar antes de qualquer uso real:

- concordância com medida de fita métrica em pessoas reais (cintura e quadril),
  reportada como erro médio e limites de concordância de Bland-Altman;
- repetibilidade teste-reteste: 3 fotos da mesma pessoa no mesmo dia, para
  medir o piso de ruído empiricamente em vez de assumir 2,5%;
- desempenho por tipo de corpo, tom de pele, roupa e iluminação — segmentação
  costuma degradar de forma desigual entre grupos, e isso precisa ser medido, e
  não presumido.
