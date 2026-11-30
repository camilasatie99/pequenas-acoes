# API do Pequenas Ações

Base: `/api`. Respostas em JSON. Rotas com 🔒 exigem o cabeçalho `Authorization: Bearer <token>`, recebido no cadastro ou no login. Rotas com 🛠️ são só da equipe do projeto (perfil `admin`).

Erros seguem sempre o mesmo formato, com uma mensagem pronta para mostrar na tela:

```json
{ "erro": "Essa missão já foi feita hoje.", "codigo": "missao_repetida" }
```

## Público

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/saude` | Confirma que a API e o banco estão no ar |
| GET | `/missoes` | Catálogo de missões ativas |
| GET | `/premios` | Prêmios com custo em pontos e estoque |
| GET | `/impacto` | Totais do projeto: crianças, missões confirmadas, minutos longe das telas, prêmios e itens doados |
| POST | `/doacoes` | Cadastra uma doação, que fica pendente até a equipe aprovar |

## Conta do responsável

| Método | Rota | O que faz |
| --- | --- | --- |
| POST | `/auth/cadastro` | Cria a conta com nome, e-mail, senha e PIN de 4 números. Devolve o token |
| POST | `/auth/login` | Entra com e-mail e senha. Devolve o token |
| GET 🔒 | `/eu` | Dados da conta logada |

## Crianças e missões

| Método | Rota | O que faz |
| --- | --- | --- |
| GET 🔒 | `/criancas` | Crianças da conta |
| POST 🔒 | `/criancas` | Cadastra uma criança (`nome`, `avatar`) |
| GET 🔒 | `/criancas/{id}` | Pontos, nível, dias seguidos, missões de hoje e prêmios resgatados |
| POST 🔒 | `/criancas/{id}/conclusoes` | Marca uma missão como feita (`missaoId`). Fica pendente. Uma vez por dia por missão |
| GET 🔒 | `/conclusoes/pendentes` | Missões esperando a confirmação do responsável |
| POST 🔒 | `/conclusoes/{id}/decisao` | Confirma ou recusa com o PIN (`aprovar`, `pin`). Só a confirmação soma pontos |
| POST 🔒 | `/criancas/{id}/resgates` | Troca pontos por um prêmio (`premioId`). Baixa o estoque e devolve um código |

## Assistente

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/assistente/status` | Diz se o assistente está ligado e o limite de perguntas por dia |
| POST 🔒 | `/assistente` | Faz uma pergunta (`pergunta`, de 3 a 500 caracteres). Devolve `resposta`, `sugestoes` conferidas e `uso` (passos, tokens e perguntas restantes). 429 ao passar do limite diário, 503 se o modelo não responder |

Veja como o agente funciona em [ASSISTENTE.md](ASSISTENTE.md).

## Equipe do projeto

| Método | Rota | O que faz |
| --- | --- | --- |
| GET 🛠️ | `/admin/doacoes?status=pendente` | Doações por situação |
| POST 🛠️ | `/admin/doacoes/{id}/decisao` | Aprova (somando ao estoque de um prêmio, `premioId`) ou recusa |
| GET 🛠️ | `/admin/resgates/{codigo}` | Consulta um código de resgate |
| POST 🛠️ | `/admin/resgates/{codigo}/entrega` | Registra a entrega do prêmio |

## Exemplo com curl

```bash
# cadastro
curl -X POST localhost:8000/api/auth/cadastro -H "Content-Type: application/json" \
  -d '{"nome":"Maria","email":"maria@exemplo.com","senha":"senha-forte-1","pin":"1234"}'

# criança (use o token devolvido acima)
curl -X POST localhost:8000/api/criancas -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"nome":"Ana","avatar":"🦊"}'
```
