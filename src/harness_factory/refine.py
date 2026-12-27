"""Propostas determinísticas e aplicação vinculada ao hash e à revisão base."""
from hashlib import sha256
import difflib
import re
from pathlib import Path

from .evaluate import validate
from .project import HarnessError, read_json, read_text, json_text, write_new, atomic_replace, safe_path

RULES = {
    "architecture": "Antes de implementar, identifique as fronteiras de camada afetadas e inclua uma verificação de regressão arquitetural quando aplicável.",
    "missing-tests": "Para mudanças de comportamento, inclua casos de sucesso, falha e regressão; justifique testes não executados.",
    "sensitive-logs": "Revise logs e mensagens de erro para impedir exposição de dados pessoais, credenciais e tokens; adicione teste de regressão quando aplicável.",
    "idempotency": "Para operações sujeitas a repetição, explicite a estratégia de idempotência e teste duplicação e reprocessamento.",
    "scope-creep": "Compare o diff final com os critérios de aceitação; separe mudanças fora de escopo para aprovação independente.",
}


def digest(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def proposal_for(old: str, category: str) -> dict:
    if category not in RULES:
        raise HarnessError("Categoria desconhecida.")
    marker = f"<!-- harness-factory:{category} -->"
    if marker in old:
        raise HarnessError("Regra já aplicada; não há mudança a propor.")
    suffix = f"\n\n### Refinamento: {category}\n{marker}\n- {RULES[category]}\n"
    return {"schema_version": 1, "target": "AGENTS.md", "category": category,
            "base_sha256": digest(old), "addition": suffix}


def propose(root: Path, category: str, save=True) -> dict:
    if not validate(root)["ok"]:
        raise HarnessError("Valide e corrija o harness antes de refinar.")
    old = read_text(root, "AGENTS.md")
    p = proposal_for(old, category)
    token = digest(json_text(p))
    path = f".harness/proposals/{token}.json"
    if save:
        existing = safe_path(root, path)
        if existing.exists():
            if read_json(root, path) != p:
                raise HarnessError("Proposta existente divergente.")
        else:
            write_new(root, path, json_text(p))
    diff = "".join(difflib.unified_diff(old.splitlines(keepends=True),
        (old + p["addition"]).splitlines(keepends=True), fromfile="AGENTS.md (atual)", tofile="AGENTS.md (proposto)"))
    return {"proposal_id": token, "salva": save, "categoria": category, "diff": diff,
            "comando_aprovacao": f"harness refine apply {token} --approve {token}"}


def apply(root: Path, proposal_id: str, approval: str) -> dict:
    if not re.fullmatch(r"[0-9a-f]{64}", proposal_id) or approval != proposal_id:
        raise HarnessError("Aprovação explícita deve corresponder ao ID SHA-256 da proposta.")
    if not validate(root)["ok"]:
        raise HarnessError("Harness inválido; aplicação recusada.")
    p = read_json(root, f".harness/proposals/{proposal_id}.json")
    if not isinstance(p, dict) or not isinstance(p.get("category"), str):
        raise HarnessError("Proposta inválida.")
    old = read_text(root, "AGENTS.md")
    if digest(json_text(p)) != proposal_id or p != proposal_for(old, p["category"]):
        raise HarnessError("Proposta alterada, base desatualizada ou mudança fora do catálogo.")
    atomic_replace(root, "AGENTS.md", old + p["addition"], expected=old)
    return {"ok": True, "proposal_id": proposal_id, "arquivo": "AGENTS.md",
            "antes_sha256": p["base_sha256"], "depois_sha256": digest(old + p["addition"]),
            "observacao": "Revise o diff no Git e submeta por PR; nenhum commit foi criado."}
