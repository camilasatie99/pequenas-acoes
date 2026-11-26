# Pequenas Ações

Missões fora das telas para crianças de Mogi das Cruzes. A criança faz uma atividade no mundo real, um adulto confirma com um PIN e os pontos viram prêmios doados pela comunidade.

Projeto de extensão universitária da UNINTER.

**Demo:** https://camilasatie99.github.io/pequenas-acoes/

![Tela inicial com o perfil da criança, nível e pontos](docs/tela-inicio.png)

## O que dá para fazer

- **Perfis de crianças.** Cada criança tem nome, bichinho, pontos, nível e dias seguidos de missões.
- **Missões por tipo.** Leitura, movimento, arte, ajuda em casa, natureza e aprendizado. Cada missão vale uma vez por dia.
- **Confirmação por um adulto.** A missão fica esperando até um responsável confirmar com o PIN. Só então os pontos entram.
- **Prêmios doados com estoque.** A loja mostra quantos prêmios ainda existem. O resgate gera um código para mostrar à equipe do projeto.
- **Impacto.** Total de crianças, missões confirmadas, tempo longe das telas e prêmios entregues.
- **Área de doação.** Contato para quem quer doar livros, materiais escolares, ingressos ou lanches.

![Missões de hoje, com filtros por tipo e o estado de cada missão](docs/tela-missoes.png)

## Como rodar

Não precisa instalar nada: abra o `index.html` no navegador.

Para rodar os testes, com Node.js 18 ou mais novo:

```bash
npm test
```

## Como o código está organizado

| Arquivo | O que faz |
| --- | --- |
| `js/dados.js` | Catálogo de missões, prêmios, níveis e bichinhos |
| `js/logica.js` | Regras em funções puras: perfis, missões do dia, PIN, resgate, nível, sequência e impacto |
| `js/app.js` | Interface: desenha as seções e chama as regras |
| `css/style.css` | Visual, com layout responsivo para celular |
| `tests/logica.test.js` | Testes das regras com o executor de testes nativo do Node |

As regras ficam separadas da tela, por isso dá para testá-las sem navegador. O GitHub Actions roda os testes a cada envio para a branch `main`.

## Limites desta versão

Os dados ficam salvos no navegador do aparelho (localStorage). Por isso, cada família ou escola usa o próprio aparelho, e o estoque de prêmios não é compartilhado entre aparelhos.

## Próximos passos

- Back-end com banco de dados para compartilhar estoque e prêmios entre famílias e escolas
- Login para a equipe do projeto validar os códigos de resgate
- Cadastro de doações e doadores pela própria plataforma

## Autora

Camila Satie · [GitHub](https://github.com/camilasatie99) · [LinkedIn](https://www.linkedin.com/in/camila-satie-44247493/) · camilasatie99@gmail.com
