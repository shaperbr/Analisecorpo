# Roadmap

Estado atual: **esqueleto funcional e testado**, rodando ponta a ponta em
silhuetas sintéticas. O que falta é o que exige dado real, infraestrutura e
validação.

## Fase 1 — Núcleo (feito)

- [x] Pipeline foto → silhueta → landmarks → métricas
- [x] Normalização por estatura (comparável entre distâncias de câmera)
- [x] Medida de tronco isolando os braços
- [x] Controle de qualidade da captura
- [x] Comparação pareada com veredito, confiança e ressalvas
- [x] Tendência por mínimos quadrados
- [x] Relatório em Markdown e sobreposição de silhuetas
- [x] Persistência de sessões sem guardar imagem
- [x] Gerador sintético + suíte de testes com verdade-fundamental
- [x] CLI completa

## Fase 2 — Fotos reais

- [ ] Validar `MediaPipeSegmenter` e `from_mediapipe` em fotos reais, com
      consentimento e em ambiente controlado
- [ ] Medir o piso de ruído empiricamente (teste-reteste no mesmo dia) e
      substituir o `NOISE_FLOOR` assumido de 2,5%
- [ ] Concordância com fita métrica (Bland-Altman) para cintura e quadril
- [ ] Avaliação de desempenho por tipo de corpo, tom de pele, roupa e luz
- [ ] Vista lateral como segunda tomada — cintura de perfil detecta gordura
      abdominal muito melhor que a frontal

## Fase 3 — Produto

- [ ] API (FastAPI) com upload autenticado e processamento assíncrono
- [ ] Checagem de qualidade no cliente, com silhueta-guia na câmera
- [ ] Repositório com banco cifrado substituindo o `SessionStore` em JSON
- [ ] Retenção automática, exclusão em cascata e trilha de auditoria
- [ ] Gráficos de evolução no app (tendência, não medida isolada)

## Fase 4 — Precisão

- [ ] Alinhamento de pose entre sessões (registro rígido) antes de medir
- [ ] Correção de perspectiva usando a estatura informada pelo usuário
- [ ] Segmentação com modelo dedicado a corpo inteiro em vez de selfie
- [ ] Estimativa de incerteza por métrica, em vez de um score global de
      qualidade
- [ ] Fusão com dados que o usuário já registra (peso, medidas de fita) para
      calibrar a leitura visual

## Explicitamente fora de escopo

- Estimar percentual de gordura corporal a partir de foto
- Qualquer saída que se pareça com diagnóstico clínico
- Comparação entre usuários, rankings ou metas de "corpo ideal"
