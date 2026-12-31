"""Gera o .exe e põe data/, images/, scripts/, config.json e projects/ ao lado.

Uso, na raiz do projeto:  python app/build.py
"""
import json
import os
import shutil
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "SatisfactoryPlaner"


def main():
    PyInstaller.__main__.run([
        str(ROOT / "app" / "main.py"), "--name", "SatisfactoryPlaner", "--noconfirm",
        "--windowed", "--paths", str(ROOT), "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build"),
        "--icon", str(ROOT / "app" / "resources" / "icon.ico"),
        "--add-data", f"{ROOT / 'app' / 'resources' / 'icon.png'}{os.pathsep}app/resources",
        "--add-data", f"{ROOT / 'app' / 'resources' / 'arrow-*.png'}{os.pathsep}app/resources",
        "--add-data", f"{ROOT / 'app' / 'resources' / 'check-*.png'}{os.pathsep}app/resources",
        "--add-data", f"{ROOT / 'app' / 'resources' / 'energy_data.json'}{os.pathsep}app/resources"])
    ignore = shutil.ignore_patterns(".cache", "__pycache__", "*.pyc")
    for folder in ("data", "images", "scripts"):
        if (ROOT / folder).is_dir():
            shutil.copytree(ROOT / folder, DIST / folder, dirs_exist_ok=True, ignore=ignore)
        else:
            (DIST / folder).mkdir(exist_ok=True)
    (DIST / "projects").mkdir(exist_ok=True)
    (DIST / "themes").mkdir(exist_ok=True)
    shutil.copy2(ROOT / "app" / "resources" / "README_dist.md", DIST / "README.md")
    for code in ("en", "es"):
        shutil.copy2(ROOT / "app" / "resources" / f"README_dist.{code}.md",
                     DIST / f"README.{code}.md")
    for name in ("BUGS.md", "BUGS.en.md", "BUGS.es.md"):
        shutil.copy2(ROOT / "docs" / name, DIST / name)
    shutil.copy2(ROOT / "LICENSE", DIST / "LICENSE")
    config = {"data_dir": "data", "images_dir": "images", "projects_dir": "projects",
              "themes_dir": "themes"}
    (DIST / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
