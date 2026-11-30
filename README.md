# Pequenas Ações

Missões fora das telas para crianças de Mogi das Cruzes. A criança faz uma atividade no mundo real, um adulto confirma com um PIN e os pontos viram prêmios doados pela comunidade.

Projeto de extensão universitária da UNINTER, agora com back-end em **Python + Flask**, banco **SQLite**, autenticação **JWT**, um **assistente com IA (agente com tool calling)**, testes automatizados, **Docker** e CI no **GitHub Actions**.

**Demo do front-end (modo demonstração, sem servidor):** https://camilasatie99.github.io/pequenas-acoes/

![Tela inicial com o perfil da criança, nível e pontos](docs/tela-inicio.png)

## O que dá para fazer

- **Conta do responsável.** Cadastro com e-mail, senha e PIN de 4 números. Senha e PIN são guardados só como hash.
- **Perfis de crianças.** Cada criança tem nome, bichinho, pontos, nível e dias seguidos de missões.
- **Missões por tipo.** Leitura, movimento, arte, ajuda em casa, natureza e aprendizado. Cada missão vale uma vez por dia, regra garantida pelo próprio banco.
- **Confirmação por um adulto.** A missão fica pendente até o responsável confirmar com o PIN. Só então os pontos entram.
- **Prêmios doados com estoque compartilhado.** O resgate baixa o estoque e os pontos na mesma transação, e gera um código para mostrar à equipe do projeto.
- **Doações pela plataforma.** Quem quer doar preenche um formulário. A equipe aprova e o item entra no estoque.
- **Área da equipe.** Rotas de administração para aprovar doações e registrar a entrega dos prêmios pelo código.
- **Assistente com IA.** O responsável pergunta "Como a Ana foi nesta semana?" e recebe um resumo e sugestões de missões. O agente consulta os dados por ferramentas, só lê, não vê nomes reais e tem cada sugestão conferida no banco. Detalhes em [docs/ASSISTENTE.md](docs/ASSISTENTE.md).
- **Impacto.** Total de crianças, missões confirmadas, tempo longe das telas, prêmios e itens doados.

![Missões de hoje, com filtros por tipo e o estado de cada missão](docs/tela-missoes.png)

## Arquitetura

```
Navegador (HTML, CSS, JavaScript)
   │  js/fontes.js escolhe a fonte de dados
   ├── modo API ──► Flask /api ──► SQLite
   └── modo demonstração ──► localStorage (GitHub Pages)
```

- O **front-end** fala com uma interface única (`js/fontes.js`). Se a API responde em `/api/saude`, usa o servidor. Se não, cai no modo demonstração, que salva no navegador. Assim o mesmo site funciona no GitHub Pages e com o back-end.
- O **Flask** serve a API e o site na mesma porta, sem precisar de CORS.
- As regras de negócio que mexem com pontos e estoque rodam em transações (`BEGIN IMMEDIATE`) com atualizações condicionais (`estoque > 0`, `pontos >= custo`), então dois resgates ao mesmo tempo não deixam o estoque negativo.
- O banco evolui por **migrações SQL versionadas** (`backend/app/migracoes`).
- A entrada de dados é validada com **Pydantic**, e os erros voltam sempre no mesmo formato JSON.

## Como rodar

### Com Docker (recomendado)

```bash
docker compose up --build
```

Abra http://localhost:8000. O banco fica num volume do Docker, então os dados continuam depois de reiniciar.

Para definir o segredo dos tokens, a conta da equipe e a chave do assistente, copie `.env.exemplo` para `.env` e troque os valores. Sem chave, o assistente fica desligado e o resto funciona igual.

### Sem Docker

Com Python 3.12:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
flask --app app:create_app run
```

Abra http://localhost:5000.

### Só o front-end

Abra o `index.html` direto no navegador. Ele entra no modo demonstração.

## Testes

```bash
# back-end (39 testes): autenticação, missões, PIN, resgates, doações, regras e assistente
cd backend && pytest

# avaliação do assistente com o modelo de verdade (precisa de chave)
cd backend && PA_IA_PROVEDOR=gemini PA_IA_CHAVE=sua-chave python -m avaliacoes.rodar

# regras do front-end (11 testes), com Node.js 18 ou mais novo
npm test
```

O GitHub Actions roda os dois conjuntos e monta a imagem Docker a cada envio para a branch `main`.

## API

A lista completa das rotas, com exemplos, está em [docs/API.md](docs/API.md). Resumo:

| Grupo | Rotas |
| --- | --- |
| Público | `GET /api/missoes`, `GET /api/premios`, `GET /api/impacto`, `POST /api/doacoes` |
| Conta | `POST /api/auth/cadastro`, `POST /api/auth/login`, `GET /api/eu` |
| Família | `/api/criancas`, `/api/criancas/{id}/conclusoes`, `/api/conclusoes/{id}/decisao`, `/api/criancas/{id}/resgates` |
| Equipe | `/api/admin/doacoes`, `/api/admin/resgates/{codigo}/entrega` |
| Assistente | `GET /api/assistente/status`, `POST /api/assistente` |

### Conta da equipe do projeto

Defina `PA_ADMIN_EMAIL` e `PA_ADMIN_SENHA` (no `.env` ou no ambiente) e a conta é criada ao iniciar. Ou rode:

```bash
cd backend && flask --app app:create_app criar-admin
```

## Como o código está organizado

| Pasta ou arquivo | O que faz |
| --- | --- |
| `backend/app/__init__.py` | Cria a aplicação, roda as migrações e serve o site |
| `backend/app/rotas/` | Rotas da API, separadas por assunto: público, conta, família e equipe |
| `backend/app/esquemas.py` | Validação da entrada com Pydantic |
| `backend/app/seguranca.py` | Hash de senha e PIN, emissão e checagem de tokens JWT |
| `backend/app/db.py` | Conexão, transações e migrações do SQLite |
| `backend/app/migracoes/` | Estrutura do banco e catálogo inicial em SQL |
| `backend/app/assistente/` | Agente: ferramentas, laço com limite de passos, validação e clientes do Gemini e do Claude |
| `backend/avaliacoes/` | Casos de avaliação do assistente com o modelo de verdade |
| `backend/tests/` | Testes da API com pytest e relógio controlado |
| `js/fontes.js` | Fonte de dados: API ou demonstração local |
| `js/logica.js` | Regras do modo demonstração em funções puras |
| `js/app.js` | Interface |
| `backend/Dockerfile`, `docker-compose.yml` | Imagem com Gunicorn e usuário sem privilégios |

## Próximos passos

- Trocar o SQLite pelo PostgreSQL quando o projeto tiver várias escolas usando ao mesmo tempo
- Tela própria para a equipe aprovar doações (hoje as rotas existem, mas a tela é só da família)
- Recuperação de senha por e-mail

## Autora

Camila Satie · [GitHub](https://github.com/camilasatie99) · [LinkedIn](https://www.linkedin.com/in/camila-satie-44247493/) · camilasatie99@gmail.com

Licença MIT.
