# Guia de captura

Este é o documento com maior impacto na qualidade do resultado. Entre duas
fotos separadas por semanas, a variação de captura costuma ser maior que a
variação corporal — padronizar a foto vale mais do que trocar de modelo de
visão computacional.

## Protocolo

1. **Mesmo lugar, mesma câmera, mesma altura.** Marque o ponto do chão onde
   você fica e onde o celular fica. Câmera na altura do umbigo, apoiada.
2. **Distância fixa.** O corpo inteiro precisa caber com folga: cabeça e pés
   dentro do quadro, sem encostar nas bordas.
3. **Fundo liso e claro.** Parede sem quadros, sem porta atrás, sem outra
   pessoa no enquadramento.
4. **Luz frontal e uniforme.** Nada de janela ou lâmpada atrás de você — a
   contraluz apaga o contorno do corpo, que é exatamente o que o sistema mede.
5. **Roupa justa e sempre a mesma.** Roupa larga vira gordura aparente. Se
   possível, o mesmo conjunto em todas as fotos.
6. **Postura em "A".** Em pé, ereto, pés na largura do quadril, **braços
   afastados do tronco em uns 15–20°**. A fresta entre braço e tronco é o que
   permite medir cintura e braço separadamente.
7. **Olhando para a frente, ombros nivelados.** Sem torcer o tronco: rotação é
   a maior fonte de falso progresso.
8. **Mesmo horário, em jejum.** De manhã, antes de comer. Distensão abdominal
   ao longo do dia muda a cintura mais do que uma semana de dieta.
9. **Frequência semanal.** Mais que isso só captura ruído.

## Checagem automática

`quality.evaluate` reprova a foto quando detecta:

| Problema | Como é detectado |
| --- | --- |
| cabeça ou pés cortados | silhueta encostando no topo/base do quadro |
| corpo na lateral | silhueta encostando nas bordas laterais |
| longe/perto demais | fração da imagem ocupada fora de 5%–55% |
| foto escura ou estourada | luminância média fora de 0,20–0,90 |
| contraste baixo com o fundo | desvio-padrão de luminância < 0,05 |
| tronco girado | inclinação de ombro ou quadril > 6° (requer MediaPipe) |
| falha de segmentação | silhueta larga demais para a altura |

O score começa em 1,0 e cada problema desconta. Abaixo de 0,6 a foto não deve
entrar em comparação.

## Como o app deve conduzir isso

- Sobreponha uma **silhueta-guia** na câmera, com marcas de cabeça e pés.
- Rode a checagem **antes de aceitar o upload**, enquanto a pessoa ainda está
  posicionada.
- Ao recusar, diga o motivo em uma frase e o que fazer ("afaste os braços do
  corpo", "afaste-se um passo"), nunca "foto inválida".
- Guarde a distância aprovada da primeira sessão e use como referência nas
  próximas.
