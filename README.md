# Janela

Planeador de tarefas para quem precisa decidir *o que fazer agora*, em vez de ter apenas mais uma lista. O **Janela** monta um bloco de trabalho com base no tempo disponível, na energia do momento, na prioridade e nos prazos.

## O que faz

- Sugere tarefas que cabem no tempo disponível.
- Filtra tarefas pelo nível de energia que tens agora.
- Dá mais peso a prioridades altas e prazos próximos.
- Guarda os dados localmente em JSON, sem conta ou dependências externas.
- Funciona com Python 3.10 ou superior.

## Instalação

Não precisa de instalação nem de bibliotecas adicionais. Guarda o ficheiro [`janela.py`](./janela.py) no teu computador e executa-o com Python:

`python janela.py --help`

##### Em alguns sistemas, o comando é python3:
 
`python3 janela.py --help`

## Uso

Adicionar tarefas (exemplos):
 
`python janela.py add "Preparar apresentação" --minutos 35 --prioridade 3 --energia alta --prazo 2026-12-30`

`python janela.py add "Responder a emails" --minutos 15 --prioridade 2 --energia baixa`

#### Ver tarefas em aberto:

`python janela.py list`

Planear um bloco de 60 minutos num momento de energia média:

`python janela.py plan --minutos 60 --energia media`

Marcar uma tarefa como concluída usando o ID apresentado:

``python janela.py done a1b2c3``

Os níveis de energia aceites nos comandos são `baixa`, `media` e `alta` — escreve `media` sem acento. Um plano de energia baixa inclui apenas tarefas marcadas como baixas; energia média também permite as tarefas de energia baixa, e energia alta permite todas.

A prioridade vai de `1` a `3`. Se não for indicada, é `2`. Os prazos usam o formato `AAAA-MM-DD`.

#### Onde ficam os dados?

Por padrão, as tarefas ficam em `~/.janela/tarefas.json`. Para usar outro ficheiro, passa `--db` antes do comando:

`python janela.py --db ./tarefas-pessoais.json list`

#### Como escolhe as tarefas?

O **Janela** ordena as tarefas elegíveis pela prioridade e pela proximidade do prazo; em caso de empate, dá preferência às mais curtas. Depois, inclui pela ordem as que cabem no tempo disponível. É uma heurística simples: a sugestão serve para ajudar a começar, não para substituir o teu julgamento.
