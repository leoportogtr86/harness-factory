"""Validação de contrato, avaliações declarativas e métricas locais."""
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
import re

from .generate import CONFIG, REQUIRED, HEADINGS, STACKS
from .project import HarnessError, read_json, read_text, safe_path, write_new, json_text


def check_config(config):
    return (isinstance(config, dict) and type(config.get("schema_version")) is int and config["schema_version"] == 1
            and config.get("stack") in STACKS
            and config.get("refinement") == {"target": "AGENTS.md", "human_approval_required": True}
            and config["refinement"]["human_approval_required"] is True)


def validate(root: Path) -> dict:
    issues = []
    for name in REQUIRED:
        try:
            if not read_text(root, name).strip():
                issues.append(f"Arquivo vazio: {name}")
        except HarnessError as exc:
            issues.append(str(exc))
    try:
        if not check_config(read_json(root, CONFIG)):
            issues.append("Configuração incompatível com o contrato v1.")
        agent = read_text(root, "AGENTS.md")
        for heading in HEADINGS:
            if heading not in agent.splitlines():
                issues.append(f"Seção obrigatória ausente: {heading}")
        load_checks(root)
    except HarnessError as exc:
        issues.append(str(exc))
    return {"ok": not issues, "problemas": issues}


def load_checks(root: Path) -> list:
    data = read_json(root, ".harness/evals.json")
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise HarnessError("Esquema de avaliações incompatível.")
    checks = data.get("checks")
    if not isinstance(checks, list) or not 1 <= len(checks) <= 100:
        raise HarnessError("Declare entre 1 e 100 avaliações.")
    seen = set()
    for c in checks:
        if (not isinstance(c, dict) or not isinstance(c.get("id"), str)
            or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", c["id"])
            or c["id"] in seen or c.get("kind") not in ("exists", "contains", "not_contains")
            or not isinstance(c.get("path"), str)):
            raise HarnessError("Avaliação inválida ou ID duplicado.")
        safe_path(root, c["path"])
        # Limitar avaliações aos artefatos do harness, não a arquivos ou segredos arbitrários.
        p = Path(c["path"])
        if c["path"] not in REQUIRED or (c["kind"] != "exists" and
                (not isinstance(c.get("value"), str) or not 1 <= len(c["value"]) <= 1000)):
            raise HarnessError(f"Avaliação fora do contrato: {c['id']}")
        seen.add(c["id"])
    return checks


def evaluate(root: Path, record=True) -> dict:
    validation = validate(root)
    if not validation["ok"]:
        return {"ok": False, "validacao": validation, "registrado": False}
    results = []
    for c in load_checks(root):
        try:
            if c["kind"] == "exists":
                passed = safe_path(root, c["path"]).is_file()
            else:
                present = c["value"] in read_text(root, c["path"])
                passed = present if c["kind"] == "contains" else not present
        except HarnessError:
            passed = False
        results.append({"id": c["id"], "ok": passed})
    count = sum(r["ok"] for r in results)
    report = {"schema_version": 1, "id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
              "ok": count == len(results), "total": len(results), "aprovados": count,
              "taxa_aprovacao": round(count / len(results), 4), "checks": results, "registrado": record}
    if record:
        write_new(root, f".harness/runs/{report['id']}.json", json_text(report))
    return report


def metrics(root: Path) -> dict:
    folder = safe_path(root, ".harness/runs")
    reports = []
    if folder.exists():
        if not folder.is_dir():
            raise HarnessError("Diretório de histórico inválido.")
        for entries, p in enumerate(folder.iterdir(), 1):
            if entries > 2000:
                raise HarnessError("Histórico excede 2000 entradas; arquive registros antigos.")
            if p.suffix != ".json":
                continue
            r = read_json(root, f".harness/runs/{p.name}", limit=64_000)
            if (not isinstance(r, dict) or type(r.get("schema_version")) is not int or r["schema_version"] != 1
                    or type(r.get("total")) is not int or type(r.get("aprovados")) is not int
                    or not 0 <= r["aprovados"] <= r["total"] or not 1 <= r["total"] <= 100
                    or not isinstance(r.get("timestamp"), str) or len(r["timestamp"]) > 64
                    or type(r.get("ok")) is not bool or r["ok"] != (r["aprovados"] == r["total"])):
                raise HarnessError(f"Registro inválido: {p.name}")
            reports.append({k: r[k] for k in ("timestamp", "total", "aprovados", "ok")})
    total = sum(r["total"] for r in reports)
    passed = sum(r["aprovados"] for r in reports)
    return {"execucoes": len(reports), "execucoes_aprovadas": sum(r["ok"] for r in reports),
            "checks": total, "checks_aprovados": passed,
            "taxa_aprovacao_agregada": round(passed / total, 4) if total else None,
            "historico": [{"timestamp": r["timestamp"], "total": r["total"], "aprovados": r["aprovados"]}
                          for r in sorted(reports, key=lambda r: r["timestamp"])]}
