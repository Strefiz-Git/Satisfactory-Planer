"""Guardar e abrir projetos em projects/."""
import json
import re
from dataclasses import asdict
from pathlib import Path

from . import defaults, paths
from .settings import Project


def project_path(name: str) -> Path:
    safe = re.sub(r"[^\w\- ]", "_", name).strip() or "projeto"
    return paths.resolve("projects_dir") / f"{safe}.json"


def save(project: Project, path: Path | None = None) -> Path:
    path = Path(path or project_path(project.name))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(project.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load(path: Path) -> Project:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    # as opções do projeto sobrepõem os defaults; estes só preenchem o que faltar
    data["options"] = {**asdict(defaults.load()), **data.get("options", {})}
    return Project.from_dict(data)
