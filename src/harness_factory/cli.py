"""Interface de linha de comando; nenhuma execução externa implícita."""
import argparse
from pathlib import Path
import sys

from . import __version__
from .generate import STACKS, scan, generate
from .evaluate import validate, evaluate, metrics
from .refine import RULES, propose, apply
from .project import HarnessError, json_text


def parser():
    p = argparse.ArgumentParser(prog="harness", description="Harness Factory — engenharia de agentes")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="Raiz de projeto existente (antes do subcomando)")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("scan", help="Detectar stacks por marcadores na raiz")
    for cmd in ("init", "generate"):
        g = sub.add_parser(cmd, help="Criar harness sem sobrescrever")
        g.add_argument("--stack", choices=STACKS)
        g.add_argument("--dry-run", action="store_true")
    sub.add_parser("validate", help="Verificar o contrato estrutural")
    e = sub.add_parser("evaluate", help="Executar avaliações declarativas")
    e.add_argument("--no-record", action="store_true")
    sub.add_parser("metrics", help="Agregar histórico local")
    r = sub.add_parser("refine", help="Propor ou aplicar refinamento")
    rs = r.add_subparsers(dest="action", required=True)
    rp = rs.add_parser("propose")
    rp.add_argument("--category", choices=sorted(RULES), required=True)
    rp.add_argument("--dry-run", action="store_true")
    ra = rs.add_parser("apply")
    ra.add_argument("proposal_id")
    ra.add_argument("--approve", required=True)
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        root = a.root.resolve()
        if not root.is_dir():
            raise HarnessError("A raiz deve ser um diretório existente.")
        if a.command == "scan":
            result = scan(root)
        elif a.command in ("init", "generate"):
            stack = a.stack or scan(root)["stack_sugerida"]
            if not stack:
                raise HarnessError("Stack ambígua ou não detectada; informe --stack.")
            result = generate(root, stack, a.dry_run)
        elif a.command == "validate":
            result = validate(root)
        elif a.command == "evaluate":
            result = evaluate(root, not a.no_record)
        elif a.command == "metrics":
            result = metrics(root)
        elif a.action == "propose":
            result = propose(root, a.category, not a.dry_run)
        else:
            result = apply(root, a.proposal_id, a.approve)
        print(json_text(result), end="")
        return 0 if result.get("ok", True) else 1
    except (HarnessError, OSError, UnicodeError, RuntimeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
