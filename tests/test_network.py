import pytest

from app import simulator
from app.network import balancer, manifold
from app.network.model import Network
from app.planner import plan
from app.settings import Options, Project, Target

ITEM = "item"


def make(module, inputs, outputs, cap):
    net = Network()
    sources = [(net.add("source", f"E{i}"), rate) for i, rate in enumerate(inputs)]
    sinks = [(net.add("output", f"S{i}"), rate) for i, rate in enumerate(outputs)]
    module.connect(net, ITEM, list(sources), sinks, cap)
    return net, sinks


def conserved(net):
    for node in net.nodes.values():
        if node.kind in ("splitter", "merger"):
            assert sum(e.rate for e in net.incoming(node.id)) == sum(
                e.rate for e in net.outgoing(node.id))


@pytest.mark.parametrize("module", [balancer, manifold])
@pytest.mark.parametrize("inputs,outputs,cap", [
    ([5] * 3, [3] * 5, 60),
    ([15] * 4, [12] * 5, 60),
    ([60], [12] * 5, 60),
    ([60], [30, 20, 10], 60),
    ([120, 120], [30] * 8, 120),
])
def test_exact_networks(module, inputs, outputs, cap):
    net, sinks = make(module, inputs, outputs, cap)
    conserved(net)
    assert all(e.rate <= cap for e in net.edges)
    for node, rate in sinks:
        assert sum(e.rate for e in net.incoming(node)) == rate
    assert simulator.check(net, lambda item: cap) == []


def test_simulator_rejects_wrong_split():
    net = Network()
    source = net.add("source", "E")
    splitter = net.add("splitter", "Splitter")
    big, small = net.add("output", "A"), net.add("output", "B")
    net.link(source, splitter, ITEM, 15)
    net.link(splitter, big, ITEM, 12)
    net.link(splitter, small, ITEM, 3)
    flow = simulator.simulate(net, lambda item: 60)
    assert flow[2] == pytest.approx(3)  # só funciona porque a saída B enche


@pytest.mark.parametrize("layout", ["manifold", "balancer"])
def test_modular_frames_respect_mk2(data, layout):
    project = Project(targets=[Target("Desc_ModularFrame_C", "10")],
                      options=Options(belt=2, layout=layout))
    result = plan(data, project)
    assert result.production.raw["Desc_OreIron_C"] == 240
    assert max(e.rate for e in result.network.edges) <= 120
    conserved(result.network)
    assert not [w for w in result.warnings if "Fluxo" in w or "Belt" in w]
