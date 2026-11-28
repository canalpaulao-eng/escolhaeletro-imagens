# Fila de publicações

Um arquivo por dia: `fila/AAAA-MM-DD.json` (data de Brasília). A tarefa agendada
lê o arquivo do dia em cada horário (08, 12, 18, 21) e publica o item daquele
horário no Instagram @esco_lhaeletro: post no feed + story.

```json
[
  {
    "horario": "08",
    "produto": "Nome curto do produto",
    "link": "https://www.magazinevoce.com.br/magazineescolhaeletro/...",
    "feed_url": "https://raw.githubusercontent.com/canalpaulao-eng/escolhaeletro-imagens/main/AAAA-MM/arquivo-post.jpg",
    "story_url": "https://raw.githubusercontent.com/canalpaulao-eng/escolhaeletro-imagens/main/AAAA-MM/arquivo-story.jpg",
    "legenda": "Legenda completa do feed, já pronta"
  }
]
```

- No máximo um item por horário.
- As artes já ficam prontas e em JPEG antes de entrar na fila. A arte do story
  usa a chamada "💬 PEÇA O LINK NO DIRECT", porque a publicação automática não
  tem adesivo de link.
- A fila é sempre do próprio dia, para não publicar preço velho.
