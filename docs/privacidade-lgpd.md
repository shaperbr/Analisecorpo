# Privacidade e LGPD

Fotos de corpo, associadas a um usuário identificado e usadas para inferir
composição corporal, são **dado pessoal referente à saúde** — dado sensível
pelo art. 5º, II da Lei 13.709/2018 (LGPD). Isso muda o regime jurídico
inteiro: consentimento específico e destacado, finalidade estrita, e
responsabilidade agravada em caso de vazamento.

Este documento não é parecer jurídico; é o conjunto de requisitos técnicos que
o projeto assume, e que deve ser revisado com o jurídico antes de qualquer
lançamento.

## Requisitos assumidos pelo projeto

### Consentimento (art. 11, I)

- Consentimento **específico e destacado** para "analisar fotos do meu corpo
  para acompanhar evolução física" — separado do aceite dos termos de uso e do
  consentimento de qualquer outra finalidade.
- Revogável no app, em um toque, com efeito de exclusão dos dados.
- Sem consentimento válido, sem processamento. Não existe "legítimo interesse"
  para dado sensível de saúde nesse contexto.

### Minimização (art. 6º, III)

- O `SessionStore` guarda **métricas, não imagens**. As proporções extraídas
  são suficientes para todo o produto.
- A imagem original deve ser descartada logo após o processamento, ou mantida
  cifrada por um prazo curto e explícito, apenas se o usuário pediu para ver o
  "antes e depois" original.
- Nunca versione fotos no repositório. O `.gitignore` bloqueia `data/`,
  `fotos/`, `uploads/` e imagens soltas por padrão.

### Retenção e exclusão (art. 15, 16 e 18)

- Prazo de retenção definido e visível ao usuário.
- Exclusão total sob pedido: `SessionStore.delete_user` e
  `analisecorpo apagar --usuario X` são a implementação de referência.
- Exclusão em cascata: sessões, imagens, backups, caches e derivados.

### Segurança (art. 46)

- Cifragem em trânsito (TLS) e em repouso.
- Controle de acesso por usuário: ninguém deve conseguir listar sessões de
  outra pessoa. A validação estrita de `user_id` em `storage.py` existe
  exatamente para impedir travessia de caminho e colisão entre identificadores.
- Log de acesso a dado sensível, com retenção própria.
- Sem envio das fotos a serviços de terceiros sem base legal e contrato de
  operador. O pipeline roda **local/on-premise** de propósito: MediaPipe é
  executado na sua infraestrutura, sem chamada externa.

### Transparência (art. 9º)

Informe, em linguagem simples, dentro do app:

- o que é medido (proporções da silhueta) e o que **não** é (percentual de
  gordura, peso, diagnóstico);
- por quanto tempo a foto é guardada;
- que o resultado não é avaliação médica.

## Riscos específicos deste produto

| Risco | Mitigação adotada |
| --- | --- |
| Vazamento de fotos íntimas | não persistir imagem; cifragem; descarte pós-processamento |
| Falso progresso por foto ruim | `quality.py` recusa, `NOISE_FLOOR` filtra ruído |
| Uso como diagnóstico | veredito textual sem número clínico; aviso no relatório |
| Reforço de transtorno alimentar | ver abaixo |
| Desempenho desigual entre grupos | validação por tipo de corpo e tom de pele exigida antes do lançamento (`docs/metricas.md`) |

## Dimensão de saúde mental

Um app que mede o corpo por foto toda semana pode alimentar comportamento
obsessivo e transtorno de imagem corporal. Recomendações de produto que o
sistema já favorece:

- **frequência máxima semanal** — mais que isso só mede ruído, e o código diz
  isso explicitamente ao usuário;
- **veredito qualitativo em vez de número na cara** ("cintura reduzindo, ombros
  mantidos") em vez de "-3,2% de gordura";
- **sem ranking, sem comparação com outras pessoas, sem "corpo ideal"**;
- **sem notificação de cobrança** do tipo "faz 8 dias que você não envia foto";
- deixar o usuário **desativar a análise** mantendo o resto do app.
