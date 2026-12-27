"""Operações locais confinadas, com abertura defensiva e limites de leitura."""
from contextlib import contextmanager
from pathlib import Path
import json
import os
import secrets
import stat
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


# On POSIX, keep the directory descriptor rather than re-resolving a checked
# pathname. Other platforms retain checked-path fallback; see SECURITY.md.
_DIR_FD = os.name == "posix" and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")


@contextmanager
def _parent(root: Path, name: str, create: bool = False):
    target = safe_path(root, name)
    if not _DIR_FD:
        if create:
            target.parent.mkdir(parents=True, exist_ok=True)
        yield target, None
        return
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root.resolve(), flags)
    try:
        for part in Path(name).parts[:-1]:
            if create:
                try:
                    os.mkdir(part, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield target.name, fd
    finally:
        os.close(fd)


def _read_regular(target, directory, name: str, limit: int) -> tuple[str, int]:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    # Check before open as well as after; do not open obvious special files.
    info = os.stat(target, dir_fd=directory, follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise HarnessError(f"Arquivo especial ou link recusado: {name}")
    fd = os.open(target, flags, dir_fd=directory)
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise HarnessError(f"Arquivo especial ou link recusado: {name}")
        if info.st_size > limit:
            raise HarnessError(f"Arquivo excede o limite: {name}")
        data = handle.read(limit + 1)
        if len(data) > limit:
            raise HarnessError(f"Arquivo excede o limite: {name}")
        return data.decode("utf-8"), info.st_mode & 0o777


def read_text(root: Path, name: str, limit: int = 2_000_000) -> str:
    try:
        with _parent(root, name) as (target, directory):
            return _read_regular(target, directory, name, limit)[0]
    except (UnicodeError, OSError) as exc:
        raise HarnessError(f"Falha ao ler {name}: {exc}") from exc


def _unique_keys(items):
    data = {}
    for key, value in items:
        if key in data:
            raise HarnessError("JSON contém chave duplicada.")
        data[key] = value
    return data


def _reject_constant(_value):
    raise HarnessError("JSON contém valor numérico não finito.")


def _check_json_depth(text: str) -> None:
    depth = 0
    in_string = False
    escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > 64:
                raise HarnessError("JSON excede 64 níveis de profundidade.")
        elif char in "]}":
            depth -= 1


def read_json(root: Path, name: str, limit: int = 2_000_000):
    try:
        text = read_text(root, name, limit)
        _check_json_depth(text)
        return json.loads(text, object_pairs_hook=_unique_keys,
                          parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise HarnessError(f"JSON inválido ou complexo demais em {name}.") from exc


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_new(root: Path, name: str, content: str) -> None:
    with _parent(root, name, create=True) as (target, directory):
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(target, flags, 0o644, dir_fd=directory)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)


def atomic_replace(root: Path, name: str, content: str, *, expected: str) -> None:
    with _parent(root, name) as (target, directory):
        current, mode = _read_regular(target, directory, name, 2_000_000)
        if current != expected:
            raise HarnessError("Arquivo alterado desde a leitura; aplicação recusada.")
        if directory is None:
            fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".harness-tmp-")
        else:
            tmp = ".harness-tmp-" + secrets.token_hex(16)
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
                handle.flush()
                if directory is not None:
                    os.fchmod(handle.fileno(), mode)
            if directory is None:
                os.chmod(tmp, mode)
            # Recheck just before replacement; not a lock against a hostile writer.
            if _read_regular(target, directory, name, 2_000_000)[0] != expected:
                raise HarnessError("Arquivo alterado durante a aplicação; aplicação recusada.")
            os.replace(tmp, target, src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            try:
                os.unlink(tmp, dir_fd=directory)
            except FileNotFoundError:
                pass
