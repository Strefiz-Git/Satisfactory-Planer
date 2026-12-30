"""Ids da checklist: únicos, estáveis quando a quantidade muda e compatíveis com os antigos."""
import hashlib

from app import checklist, planner
from app.settings import Project, Target


def _build(data, rate):
    project = Project(targets=[Target("Desc_ModularFrame_C", rate)])
    plan = planner.plan(data, project)
    return checklist.build(data, plan, project.options)


def _keys(found, section):
    return {key for key, title, _ in found.steps if title == section}


def test_ids_unicos_e_deterministicos(real_data):
    first, again = _build(real_data, "10"), _build(real_data, "10")
    keys = [key for key, _, _ in first.steps]
    assert len(keys) == len(set(keys))
    assert keys == [key for key, _, _ in again.steps]


def test_progresso_sobrevive_de_10_para_11(real_data):
    old, new = _build(real_data, "10"), _build(real_data, "11")
    for section in ("Máquinas", "Splitters e mergers"):
        assert _keys(old, section) <= _keys(new, section)
    belts = _keys(old, "Belts e pipes")
    assert len(belts & _keys(new, "Belts e pipes")) >= 0.9 * len(belts)
    # um andar com outro tamanho é trabalho novo
    sizes = [text for _, title, text in old.steps if title == "Foundations"]
    if sizes != [text for _, title, text in new.steps if title == "Foundations"]:
        assert not _keys(old, "Foundations") >= _keys(new, "Foundations")


def test_ids_antigos_sao_convertidos(real_data):
    found = _build(real_data, "10")
    key, title, text = next(s for s in found.steps if s[1] == "Máquinas")
    old = hashlib.sha1(f"{title}|{text}|0".encode()).hexdigest()[:12]
    checked = [old, "desconhecido", key]
    same = checked
    found.migrate(checked)
    assert same is checked and checked == [key, "desconhecido"]
