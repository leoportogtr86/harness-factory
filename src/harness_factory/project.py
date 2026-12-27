"""Descoberta conservadora e operações de arquivos confinadas ao projeto."""
from pathlib import Path
import json
import os
import tempfile


class HarnessError(Exception):
    """Erro apresentado sem traceback na CLI."""


def safe_path(root: Path, relative: str) -> Path:
    rel = Path(relative)
    if rel.is_absolute() or not rel.parts or any(p == ".." for p in rel.parts):
        raise HarnessError(f"Caminho não permitido: {relative}")
    root = root.resolve()
    target = root
    for part in rel.parts:
        target = target / part
        if target.is_symlink():
            raise HarnessError(f"Link simbólico recusado: {relative}")
    if not target.resolve().is_relative_to(root):
        raise HarnessError(f"Caminho fora do projeto: {relative}")
    return target


def read_text(root: Path, name: str, limit: int = 2_000_000) -> str:
    path = safe_path(root, name)
    if not path.is_file():
        raise HarnessError(f"Arquivo ausente ou inválido: {name}")
    if path.stat().st_size > limit:
        raise HarnessError(f"Arquivo excede o limite: {name}")
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            return handle.read()
    except (UnicodeError, OSError) as exc:
        raise HarnessError(f"Falha ao ler {name}: {exc}") from exc


def read_json(root: Path, name: str):
    try:
        return json.loads(read_text(root, name))
    except json.JSONDecodeError as exc:
        raise HarnessError(f"JSON inválido em {name}: {exc}") from exc


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_new(root: Path, name: str, content: str) -> None:
    path = safe_path(root, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="") as handle:
        handle.write(content)


def atomic_replace(root: Path, name: str, content: str) -> None:
    path = safe_path(root, name)
    mode = path.stat().st_mode & 0o777
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".harness-tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
