"""Botão de importação: apenas chama o script que já existe em scripts/."""
import shutil
import subprocess
import sys

from . import paths
from .i18n import tr


def import_docs(docs_path: str) -> str:
    script = paths.base_dir() / "scripts" / "satisfactory_data.py"
    if not script.exists():
        raise FileNotFoundError(tr("Não encontrei scripts/satisfactory_data.py ao lado da aplicação."))
    python = sys.executable
    if getattr(sys, "frozen", False):
        python = shutil.which("python") or shutil.which("py")
        if not python:
            raise FileNotFoundError(tr("É preciso ter o Python instalado para importar os dados."))
    done = subprocess.run([python, str(script), "build", "--docs", docs_path],
                          capture_output=True, text=True, timeout=600)
    if done.returncode:
        raise RuntimeError(done.stderr[-1500:] or tr("A importação falhou."))
    return done.stdout
