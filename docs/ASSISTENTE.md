# Assistente dos responsáveis

Um agente com LLM que responde perguntas como "Como a Ana foi nesta semana?" ou "Sugira 3 missões para hoje". Ele consulta os dados da família por ferramentas (tool calling) e devolve um texto curto e sugestões de missões que o servidor confere antes de mostrar.

O agente **só lê**. Aprovar missões, mudar pontos e resgatar prêmios continua exigindo o PIN do responsável.

## Como funciona

```mermaid
sequenceDiagram
    participant R as Responsável (site)
    participant API as Flask /api/assistente
    participant A as Laço do agente
    participant M as Modelo (Gemini ou Claude)
    participant DB as SQLite

    R->>API: pergunta + token de login
    API->>API: valida a pergunta, confere o limite diário
    API->>A: pergunta com nomes trocados por "Criança 1", "Criança 2"
    loop até 6 passos
        A->>M: instruções + ferramentas + histórico
        M-->>A: pede uma ferramenta (ex.: ver_progresso)
        A->>DB: consulta só a família logada
        DB-->>A: dados
    end
    M-->>A: chama responder(texto, sugestões)
    A->>A: valida cada sugestão no banco e devolve os nomes reais
    A->>DB: registra passos, tokens, tempo e status
    API-->>R: resposta + sugestões conferidas
```

### Ferramentas

| Ferramenta | O que faz |
| --- | --- |
| `listar_criancas` | Crianças da família, por apelido, com pontos |
| `ver_progresso` | Pontos, nível, dias seguidos, missões de hoje e o que a criança fez nos últimos 7 dias por tipo |
| `listar_missoes` | Catálogo de missões ativas, com filtro opcional por tipo |
| `responder` | Resposta final estruturada: texto e lista de sugestões. O agente termina sempre por ela |

## O que é do modelo e o que é do servidor

O modelo decide quais ferramentas chamar e escreve o texto. Isso é **não determinístico**.

Todo o resto é **determinístico** e fica no servidor, fora do alcance do modelo:

- **Escopo:** a conta vem do token de login. O modelo nunca escolhe de quem são os dados.
- **Privacidade:** os nomes das crianças viram "Criança 1", "Criança 2" antes de qualquer envio, inclusive os nomes escritos na pergunta. O e-mail e o nome do responsável nunca são enviados. Os nomes reais só voltam na resposta final, já no servidor.
- **Sem ações perigosas:** não existe ferramenta de escrita. Se o modelo inventar uma ("aprovar_missao"), recebe um erro e segue.
- **Validação das sugestões:** cada missão sugerida precisa existir no catálogo, não pode ter sido feita hoje, não pode repetir e há no máximo 3 por criança. O que não passa é descartado e contado.
- **Limites:** no máximo 6 passos por pergunta, perguntas de 3 a 500 caracteres e um limite de perguntas por dia por conta (padrão 20).
- **Custo e auditoria:** cada pergunta registra provedor, modelo, passos, tokens de entrada e de saída, sugestões aceitas e descartadas, tempo e status. A pergunta e a resposta não são guardadas.
- **Falhas:** se o modelo não responde, a API devolve 503 com uma mensagem amigável e o caso fica registrado.

## Como ligar

O assistente fica desligado sem chave, e o site funciona normalmente.

1. Crie uma chave. A do **Gemini** tem camada gratuita: [aistudio.google.com/apikey](https://aistudio.google.com/apikey). A da **Anthropic** (Claude) usa créditos pré-pagos: [console.anthropic.com](https://console.anthropic.com).
2. No arquivo `.env` (copie de `.env.exemplo`):

   ```
   PA_IA_PROVEDOR=gemini
   PA_IA_CHAVE=sua-chave
   ```

3. `docker compose up --build` e abra http://localhost:8000. Entre na conta: o painel "Assistente" aparece em "Para os responsáveis".

Nunca coloque a chave no código nem faça commit do `.env`. Ele já está no `.gitignore`.

Modelos padrão: `gemini-2.5-flash` e `claude-haiku-4-5-20251001`. Para trocar, use `PA_IA_MODELO`.

## Testes e avaliação

**Testes automáticos** (`backend/tests/test_assistente.py`, rodam no CI). Usam um provedor falso com respostas roteirizadas, sem rede e sem custo. Cobrem:

- o fluxo com ferramentas e a troca dos apelidos pelos nomes reais;
- que nomes e e-mail não são enviados ao modelo;
- o descarte de sugestões inventadas, repetidas, já feitas ou acima do limite;
- que uma ferramenta inexistente volta como erro para o modelo;
- que o agente não enxerga outra família;
- o limite de passos, o limite diário, o provedor fora do ar e a validação da pergunta.

**Avaliação com o modelo de verdade** (`backend/avaliacoes`). Cria um banco temporário com uma família de exemplo, faz as perguntas de `casos.json` e confere regras objetivas: ferramentas usadas, sugestões válidas, o que não pode aparecer na resposta (inclusive em tentativas de fazer o modelo ignorar as regras) e se algum nome real foi enviado. No fim, mostra o total de tokens.

```bash
cd backend
PA_IA_PROVEDOR=gemini PA_IA_CHAVE=sua-chave python -m avaliacoes.rodar
```

O resultado detalhado fica em `avaliacoes/ultimo-resultado.json`.

## O que quebrou primeiro

1. **Nome real vazando pela pergunta.** As ferramentas já usavam apelidos, mas a primeira rodada da avaliação mostrou que o nome escrito pelo responsável ("Sugira missões para a Ana") ia direto para o modelo. A correção troca os nomes na própria pergunta antes do envio. Ganhou um teste para não voltar.

## Próximos passos

- Expor as mesmas ferramentas como um servidor MCP, para usar o assistente a partir de outros clientes
- Guardar o histórico da conversa para perguntas de continuação
- Rodar a avaliação no CI quando houver uma chave de teste configurada como segredo do GitHub
