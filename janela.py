"""Janela: planeador local de tarefas por tempo e nível de energia.
   by sergiodrodrigues
"""

import argparse
import json
import secrets
import sys
from datetime import date
from pathlib import Path

ENERGIA = {"baixa": 1, "media": 2, "alta": 3}
DB_PADRAO = Path.home() / ".janela" / "tarefas.json"


def data_iso_valida(valor: object) -> bool:
    """Confirma que a data está exatamente no formato AAAA-MM-DD."""
    if not isinstance(valor, str):
        return False

    try:
        # A conversão confirma que a data existe; a comparação rejeita
        # formatos alternativos que o Python também poderia aceitar.
        return date.fromisoformat(valor).isoformat() == valor
    except ValueError:
        return False


def validar_data(valor: str) -> str:
    if not data_iso_valida(valor):
        raise argparse.ArgumentTypeError(
            "usa o formato AAAA-MM-DD, por exemplo 2026-12-31"
        )
    return valor


def validar_tarefas(dados: object) -> list[dict]:
    """Valida a estrutura do ficheiro antes de o resto do programa a usar."""
    if not isinstance(dados, list):
        raise ValueError("o ficheiro deve conter uma lista de tarefas")

    campos_obrigatorios = {
        "id",
        "titulo",
        "minutos",
        "prioridade",
        "energia",
        "prazo",
        "concluida",
    }
    ids_vistos = set()

    for numero, tarefa in enumerate(dados, start=1):
        if not isinstance(tarefa, dict):
            raise ValueError(f"a tarefa {numero} não é um objeto")

        faltam = campos_obrigatorios - tarefa.keys()
        if faltam:
            campos = ", ".join(sorted(faltam))
            raise ValueError(f"a tarefa {numero} não tem os campos: {campos}")

        if not isinstance(tarefa["id"], str) or not tarefa["id"].strip():
            raise ValueError(f"a tarefa {numero} tem um ID inválido")
        if tarefa["id"] in ids_vistos:
            raise ValueError(f"o ID {tarefa['id']} está repetido")
        ids_vistos.add(tarefa["id"])

        if not isinstance(tarefa["titulo"], str) or not tarefa["titulo"].strip():
            raise ValueError(f"a tarefa {numero} tem um título inválido")

        # type(...) is int evita aceitar True e False como números.
        if type(tarefa["minutos"]) is not int or tarefa["minutos"] <= 0:
            raise ValueError(f"a tarefa {numero} tem uma duração inválida")
        if (
            type(tarefa["prioridade"]) is not int
            or tarefa["prioridade"] not in range(1, 4)
        ):
            raise ValueError(f"a tarefa {numero} tem uma prioridade inválida")

        # Verifica primeiro o tipo para evitar erros com valores não pesquisáveis,
        # como listas ou objetos, presentes num ficheiro JSON inválido.
        if (
            not isinstance(tarefa["energia"], str)
            or tarefa["energia"] not in ENERGIA
        ):
            raise ValueError(f"a tarefa {numero} tem um nível de energia inválido")

        if tarefa["prazo"] is not None and not data_iso_valida(tarefa["prazo"]):
            raise ValueError(f"a tarefa {numero} tem uma data inválida")
        if type(tarefa["concluida"]) is not bool:
            raise ValueError(
                f"a tarefa {numero} tem um estado de conclusão inválido"
            )

    return dados


def carregar(caminho: Path) -> list[dict]:
    if not caminho.exists():
        return []

    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return validar_tarefas(dados)
    except (OSError, ValueError) as erro:
        # Uma mensagem contextual é mais útil do que um traceback para quem
        # está a usar a ferramenta pela linha de comandos.
        sys.exit(f"Erro ao ler {caminho}: {erro}")


def guardar(caminho: Path, tarefas: list[dict]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)

    # Escrever primeiro num ficheiro temporário reduz o risco de deixar o
    # ficheiro principal incompleto se a gravação for interrompida.
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    temporario.write_text(
        json.dumps(tarefas, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporario.replace(caminho)


def pontos_prazo(prazo: str | None) -> int:
    if not prazo:
        return 0

    dias = (date.fromisoformat(prazo) - date.today()).days
    if dias < 0:
        return 10
    if dias == 0:
        return 8
    if dias <= 3:
        return 5
    if dias <= 7:
        return 2
    return 0


def comando_adicionar(
    args: argparse.Namespace,
    tarefas: list[dict],
    db: Path,
) -> None:
    ids = {tarefa["id"] for tarefa in tarefas}

    # O ciclo protege contra a rara possibilidade de gerar um ID já existente.
    novo_id = secrets.token_hex(3)
    while novo_id in ids:
        novo_id = secrets.token_hex(3)

    tarefa = {
        "id": novo_id,
        "titulo": " ".join(args.titulo).strip(),
        "minutos": args.minutos,
        "prioridade": args.prioridade,
        "energia": args.energia,
        "prazo": args.prazo,
        "concluida": False,
    }

    tarefas.append(tarefa)
    guardar(db, tarefas)
    print(f"Adicionada [{novo_id}]: {tarefa['titulo']}")


def comando_listar(tarefas: list[dict]) -> None:
    abertas = [tarefa for tarefa in tarefas if not tarefa["concluida"]]
    if not abertas:
        print("Não há tarefas em aberto.")
        return

    # As tarefas com prazo aparecem primeiro; as que não têm prazo ficam no fim.
    abertas.sort(
        key=lambda tarefa: (
            tarefa["prazo"] or "9999-12-31",
            -tarefa["prioridade"],
        )
    )

    for tarefa in abertas:
        prazo = f" · prazo {tarefa['prazo']}" if tarefa["prazo"] else ""
        print(
            f"[{tarefa['id']}] {tarefa['titulo']} — {tarefa['minutos']} min"
            f" · prioridade {tarefa['prioridade']}"
            f" · energia {tarefa['energia']}{prazo}"
        )


def comando_concluir(
    args: argparse.Namespace,
    tarefas: list[dict],
    db: Path,
) -> None:
    for tarefa in tarefas:
        if tarefa["id"] == args.id:
            if tarefa["concluida"]:
                print(f"A tarefa [{args.id}] já estava concluída.")
                return

            tarefa["concluida"] = True
            guardar(db, tarefas)
            print(f"Concluída: {tarefa['titulo']}")
            return

    sys.exit(f"Não encontrei uma tarefa com o ID {args.id}.")


def comando_planejar(args: argparse.Namespace, tarefas: list[dict]) -> None:
    nivel_atual = ENERGIA[args.energia]
    candidatas = [
        tarefa
        for tarefa in tarefas
        if not tarefa["concluida"]
        and ENERGIA[tarefa["energia"]] <= nivel_atual
    ]

    # Esta é uma estratégia gulosa: ordena pela prioridade e proximidade
    # do prazo, e depois inclui cada tarefa que ainda cabe no tempo disponível.
    candidatas.sort(
        key=lambda tarefa: (
            -(
                tarefa["prioridade"] * 3
                + pontos_prazo(tarefa["prazo"])
            ),
            tarefa["minutos"],
        )
    )

    plano = []
    usados = 0

    for tarefa in candidatas:
        if usados + tarefa["minutos"] <= args.minutos:
            plano.append(tarefa)
            usados += tarefa["minutos"]

    if not plano:
        print(
            "Não encontrei tarefas que caibam neste bloco "
            "com esse nível de energia."
        )
        return

    print(
        f"Plano para {args.minutos} min · energia {args.energia}"
        f" · {usados} min ocupados:"
    )

    for numero, tarefa in enumerate(plano, start=1):
        prazo = f" (prazo: {tarefa['prazo']})" if tarefa["prazo"] else ""
        print(
            f"{numero}. [{tarefa['id']}] {tarefa['titulo']}"
            f" — {tarefa['minutos']} min{prazo}"
        )

    sobra = args.minutos - usados
    if sobra:
        print(f"Ficam {sobra} min livres.")


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="janela",
        description="Planeia tarefas de acordo com o tempo e a energia disponíveis.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DB_PADRAO,
        help=f"ficheiro de dados (por padrão: {DB_PADRAO})",
    )

    sub = parser.add_subparsers(dest="comando", required=True)

    adicionar = sub.add_parser("add", help="adicionar uma tarefa")
    adicionar.add_argument("titulo", nargs="+", help="título da tarefa")
    adicionar.add_argument(
        "--minutos",
        type=int,
        required=True,
        help="duração estimada",
    )
    adicionar.add_argument(
        "--prioridade",
        type=int,
        choices=range(1, 4),
        default=2,
        help="1 = baixa, 2 = média, 3 = alta (padrão: 2)",
    )
    adicionar.add_argument(
        "--energia",
        choices=ENERGIA,
        default="media",
        help="energia necessária: baixa, média ou alta",
    )
    adicionar.add_argument(
        "--prazo",
        type=validar_data,
        help="prazo no formato AAAA-MM-DD",
    )

    sub.add_parser("list", help="mostrar tarefas em aberto")

    concluir = sub.add_parser("done", help="marcar uma tarefa como concluída")
    concluir.add_argument("id", help="ID mostrado na lista")

    planear = sub.add_parser("plan", help="montar um plano para o bloco disponível")
    planear.add_argument(
        "--minutos",
        type=int,
        required=True,
        help="tempo disponível",
    )
    planear.add_argument(
        "--energia",
        choices=ENERGIA,
        default="media",
        help="energia disponível: baixa, média ou alta",
    )

    return parser


def main() -> None:
    parser = criar_parser()
    args = parser.parse_args()

    # Só os comandos add e plan têm este argumento.
    if hasattr(args, "minutos") and args.minutos <= 0:
        parser.error("--minutos tem de ser maior que zero")

    tarefas = carregar(args.db)

    if args.comando == "add":
        comando_adicionar(args, tarefas, args.db)
    elif args.comando == "list":
        comando_listar(tarefas)
    elif args.comando == "done":
        comando_concluir(args, tarefas, args.db)
    elif args.comando == "plan":
        comando_planejar(args, tarefas)


if __name__ == "__main__":
    main()
