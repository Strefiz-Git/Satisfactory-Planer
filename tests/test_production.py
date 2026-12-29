from fractions import Fraction

from app.core.production import solve
from app.planner import plan
from app.settings import Node, Options, Project, Target

FRAME = "Desc_ModularFrame_C"


def test_modular_frames_need_240_ore(data):
    result = solve(data, {FRAME: Fraction(10)}, Options())
    assert result.raw == {"Desc_OreIron_C": 240}


def test_quartz_without_overclock(data):
    project = Project(
        targets=[Target("Desc_Silica_C", "1"), Target("Desc_QuartzCrystal_C", "1")],
        nodes=[Node("Desc_RawQuartz_C", "pure", 2, "87.5")],
        options=Options(integer_outputs=True, no_overclock=True), inverse=True)
    result = plan(data, project)
    assert result.production.raw == {"Desc_RawQuartz_C": 210}
    for group in result.groups:
        assert all(clock == 1 for clock in group.clocks)
    assert sorted(g.count for g in result.groups) == [2, 6]


def test_inverse_mode_scales_to_nodes(data):
    result = solve(data, {FRAME: Fraction(1)}, Options(),
                   [Node("Desc_OreIron_C", "normal", 2)], inverse=True)
    assert result.targets[FRAME] == 5


def test_overclock_and_shards(data):
    project = Project(targets=[Target("Desc_IronPlate_C", "50")],
                      options=Options(no_overclock=False, shards=3))
    groups = {g.recipe: g for g in plan(data, project).groups}
    plates = groups["Recipe_IronPlate_C"]
    assert plates.clocks == [Fraction(5, 2)] and plates.shards == 3
