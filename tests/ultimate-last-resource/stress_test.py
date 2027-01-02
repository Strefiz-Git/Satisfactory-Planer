#!/usr/bin/env python3
"""Teste de stress do cálculo completo da app (sem abrir janelas).

Uso (na raiz do repo, com o script em tests/ultimate-last-resource/):
    python tests/ultimate-last-resource/stress_test.py --list        # só lista os casos, não calcula
    python tests/ultimate-last-resource/stress_test.py --quick       # amostra pequena de cada categoria
    python tests/ultimate-last-resource/stress_test.py               # completo (pode demorar horas)
    python tests/ultimate-last-resource/stress_test.py --category mistos,energia --seed 7 --timeout 600
    python tests/ultimate-last-resource/stress_test.py --retry <relatorio.json> --timeout 3600
                                                # só os casos que não ficaram ok

No terminal sai uma linha por caso acabado e uma linha viva com categoria, casos em
falta, tempo total, tempo da categoria, tempo do caso e fase do cálculo.

Só lê data/ e só escreve na pasta dos resultados. Por omissão é
results/<AAAA-MM-DD_HH-MM-SS>/ ao lado deste script; --out muda-a:
    casos.jsonl    uma linha por caso, gravada logo (sobrevive a interrupções)
    relatorio.json ambiente, heurísticas, casos, métricas e totais
    relatorio.md   resumo legível

Fases medidas por caso, as mesmas do botão Calcular (nos modos Produtos e Energia):
    plan             planner.plan ou energy_plan.plan: máquinas, rede e caudais
    checklist_build  checklist.build: planta, andares e checklist
    graph_prepare    graph_view.prepare: disposição do grafo, setas e saltos
O tempo do caso é a soma das três. O desenho dos itens Qt na janela não é medido.
Precisa de PySide6 (prepare está num módulo que o importa).

Heurísticas (receitas standard, sem alternativas; tier 9, belt Mk6, pipe Mk2):
  Profundidade: recurso = 0; item = 1 + máximo dos ingredientes, pela receita que dá a
      menor profundidade. "Receitas" = receitas distintas nessa cadeia. É uma medida
      estrutural; o solver pode escolher outra receita quando há várias.
  Simples: profundidade <= 2 (recurso -> no máximo 2 transformações).
  Complicado: todos os outros itens produzíveis.
  Mais complicado: maior (profundidade, receitas, recursos distintos).
  Itens sem cadeia automatizável com estas receitas (ex.: Biomass) ficam de fora e
  são listados no relatório.

Medições por caso: tempo real, tempo de CPU (distingue cálculo de espera/paginação),
RSS (antes, pico amostrado), pico de heap Python (tracemalloc) e tamanho do plano
(máquinas, nós, ligações, splitters/mergers/junções, avisos, MW), para separar
"lento" de "grande". Acima de planner.SIMULATION_LIMIT nós a app não simula os
caudais: a coluna "simulado" mostra-o (os tempos deixam de ser comparáveis).

O tracemalloc torna o Python várias vezes mais lento. Por isso, em --heap separate
(omissão) cada caso é calculado duas vezes: uma cronometrada e outra só para o heap.
Os totais de tempo contam apenas a passagem cronometrada.
"""
from __future__ import annotations

import argparse
import gc
import json
import multiprocessing as mp
import os
import platform
import shutil
import sys
import threading
import time
import tracemalloc
import traceback
from datetime import datetime
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
# a raiz do repo é a primeira pasta acima que tem app/: o script pode mudar de sítio
ROOT = next((p for p in HERE.parents if (p / "app" / "planner.py").is_file()), HERE.parent)
sys.path.insert(0, str(ROOT))

from app import energy, energy_plan, planner, progress  # noqa: E402
from app.core.recipes import usable  # noqa: E402
from app.data_loader import GameData  # noqa: E402
from app.network.model import JUNCTIONS  # noqa: E402
from app.settings import Options, Project, Target  # noqa: E402

PHASES = ("plan", "checklist_build", "graph_prepare")
CATEGORIES = ("simples", "energia", "mistos", "semelhantes", "complicados", "maximo")
SIMPLE_MAX_DEPTH = 2

# 10 famílias escolhidas à mão: os 5 itens de cada uma partilham matérias-primas.
FAMILIES = {
    "ferro": ["IronPlate", "IronRod", "IronScrew", "IronPlateReinforced", "Rotor"],
    "ferro-avancado": ["ModularFrame", "Rotor", "IronPlateReinforced", "IronScrew", "IronRod"],
    "cobre": ["Wire", "Cable", "CopperSheet", "CopperDust", "CircuitBoard"],
    "aco": ["SteelPlate", "SteelPipe", "SteelPlateReinforced", "Stator", "Motor"],
    "petroleo": ["Plastic", "Rubber", "PolymerResin", "PetroleumCoke", "LiquidFuel"],
    "caterium": ["HighSpeedWire", "CircuitBoardHighSpeed", "HighSpeedConnector",
                 "ComputerSuper", "ElectromagneticControlRod"],
    "quartzo": ["QuartzCrystal", "Silica", "CrystalOscillator", "CrystalShard",
                "AluminumIngot"],
    "aluminio": ["AluminumPlate", "AluminumCasing", "AluminumIngot", "AluminumPlateReinforced",
                 "AluminumScrap"],
    "enxofre": ["Gunpowder", "SulfuricAcid", "CompactedCoal", "Battery", "GunpowderMK2"],
    "eletronica": ["CircuitBoard", "Computer", "CircuitBoardHighSpeed", "HighSpeedConnector",
                   "ComputerSuper"],
}


# ---------------------------------------------------------------- dados e casos

def chains(data) -> dict:
    """item -> {depth, recipes, raws} com as receitas standard."""
    options = Options()
    recipes = sorted((r for r in data.recipes.values() if usable(data, r, options)),
                     key=lambda r: r.key)
    best, changed = {}, True
    while changed:
        changed = False
        for recipe in recipes:
            if not all(data.is_resource(i) or i in best for i in recipe.inputs):
                continue
            depth = 1 + max((0 if data.is_resource(i) else best[i][0] for i in recipe.inputs),
                            default=0)
            for item in recipe.outputs:
                if not data.is_resource(item) and (item not in best or depth < best[item][0]):
                    best[item], changed = (depth, recipe), True
    result = {}
    for item, (depth, _) in best.items():
        pending, seen, used, raws = [item], set(), set(), set()
        while pending:
            current = pending.pop()
            if data.is_resource(current):
                raws.add(current)
            elif current not in seen:
                seen.add(current)
                recipe = best[current][1]
                used.add(recipe.key)
                pending.extend(recipe.inputs)
        result[item] = {"depth": depth, "recipes": len(used), "raws": len(raws)}
    producible = set(data.producible_items())
    return {i: v for i, v in result.items() if i in producible}


def product_case(category, name, targets, **extra) -> dict:
    return {"category": category, "name": name, "kind": "products",
            "targets": [[item, rate] for item, rate in targets], **extra}


def energy_cases(data) -> list:
    cases = []
    alternates = sorted(r.key for r in data.alternates())

    def add(generator, fuel, count, clock, purity="normal", tag="base", options=None):
        short = generator.replace("Build_Generator", "").replace("_C", "")
        what = data.item_name(fuel) if fuel else purity
        cases.append({
            "category": "energia", "kind": "energy",
            "name": f"{tag}: {short} / {what} x{count} @ {clock}%",
            "request": {"generator": generator, "fuel": fuel, "count": count,
                        "clock": clock, "purity": purity},
            "options": options or {}})

    for generator, spec in energy.load()["generators"].items():
        if generator == energy.GEOTHERMAL:
            for purity in ("impure", "normal", "pure"):
                for count in (1, 8, 32, 200):
                    add(generator, None, count, 100, purity)
            continue
        for row in spec["fuels"]:
            fuel = row["item"]
            for count in (1, 8, 32):
                for clock in (50, 100, 250):
                    add(generator, fuel, count, clock)
            add(generator, fuel, 1, 1, tag="extremo")
            add(generator, fuel, 7, 133.3333, tag="extremo")
            add(generator, fuel, 200, 250, tag="extremo")
            add(generator, fuel, 1000, 250, tag="extremo")
            add(generator, fuel, 8, 100, tag="todas as alternativas",
                options={"alternates": alternates})
            add(generator, fuel, 8, 100, tag="menos splitters", options={"optimise": "splitters"})
            add(generator, fuel, 8, 100, tag="menos máquinas", options={"optimise": "machines"})
            add(generator, fuel, 8, 250, tag="com shards",
                options={"no_overclock": False, "shards": 3})
    return cases


def build_cases(data, seed) -> tuple:
    info = chains(data)
    items = sorted(info)
    simple = [i for i in items if info[i]["depth"] <= SIMPLE_MAX_DEPTH]
    hard = [i for i in items if i not in simple]
    cases = []

    for item in simple:
        for rate in range(10, 501, 10):
            cases.append(product_case("simples", f"{data.item_name(item)} {rate}/min",
                                      [(item, rate)]))
    cases += energy_cases(data)

    random = Random(f"{seed}-mistos")
    for number in range(1, 21):
        chosen = random.sample(items, 5)
        cases.append(product_case("mistos", f"misto {number:02}",
                                  [(i, random.randint(10, 100)) for i in chosen]))

    random = Random(f"{seed}-semelhantes")
    skipped_families = {}
    for family, names in FAMILIES.items():
        chosen = [f"Desc_{n}_C" for n in names]
        missing = [i for i in chosen if i not in info]
        # se os dados mudarem, completa a família com itens simples e regista-o
        if missing:
            skipped_families[family] = missing
            chosen = [i for i in chosen if i in info]
            chosen += random.sample([i for i in simple if i not in chosen], 5 - len(chosen))
        rates = [150 if random.random() < 0.15 else random.randint(10, 100) for _ in chosen]
        cases.append(product_case("semelhantes", family, zip(chosen, rates)))

    for item in hard:
        for rate in range(10, 101, 10):
            cases.append(product_case("complicados", f"{data.item_name(item)} {rate}/min",
                                      [(item, rate)]))

    top = max(items, key=lambda i: (info[i]["depth"], info[i]["recipes"], info[i]["raws"], i))
    cases.append(product_case("maximo", f"{data.item_name(top)} 100/min", [(top, 100)]))

    excluded = sorted(data.item_name(i) for i in set(data.producible_items()) - set(info))
    meta = {
        "simples": [{"item": data.item_name(i), **info[i]} for i in simple],
        "complicados": [{"item": data.item_name(i), **info[i]} for i in hard],
        "mais_complicado": {"item": data.item_name(top), **info[top]},
        "sem_cadeia_excluidos": excluded,
        "familias_substituidas": skipped_families,
    }
    return cases, meta


def quick_subset(cases) -> list:
    """Poucos casos por categoria, espalhados pela lista (inclui o primeiro e o último)."""
    chosen = []
    for category in CATEGORIES:
        found = [c for c in cases if c["category"] == category]
        size = min(5, len(found))
        chosen += [found[round(k * (len(found) - 1) / max(1, size - 1))] for k in range(size)]
    return chosen


# ---------------------------------------------------------------- memória

def rss_reader():
    """Devolve (função que lê o RSS em bytes, ou None; descrição da fonte)."""
    try:
        import psutil
        process = psutil.Process()
        return (lambda: process.memory_info().rss), "psutil"
    except ImportError:
        pass
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (n, ctypes.c_size_t) for n in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        query = ctypes.WinDLL("psapi").GetProcessMemoryInfo
        query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]

        def read():
            counters = Counters()
            counters.cb = ctypes.sizeof(counters)
            ok = query(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
            return counters.WorkingSetSize if ok else 0
        return read, "Windows WorkingSetSize"
    statm = Path("/proc/self/statm")
    if statm.exists():
        page = os.sysconf("SC_PAGE_SIZE")
        return (lambda: int(statm.read_text().split()[1]) * page), "/proc/self/statm"
    return None, "indisponível (instala psutil)"


class PeakRss:
    """Amostra o RSS de 10 em 10 ms; picos mais curtos do que isso podem escapar."""

    def __init__(self, read):
        self.read, self.before, self.peak = read, None, None

    def __enter__(self):
        if self.read:
            self.before = self.peak = self.read()
            self.stop = threading.Event()
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()
        return self

    def _run(self):
        while not self.stop.wait(0.01):
            self.peak = max(self.peak, self.read())

    def __exit__(self, *_):
        if self.read:
            self.stop.set()
            self.thread.join()
            self.peak = max(self.peak, self.read())


def megabytes(value):
    return None if value is None else round(value / 1024 / 1024, 2)


# ---------------------------------------------------------------- processo de cálculo

def plan_size(result) -> dict:
    net = result.network
    return {
        "machines": sum(g.count for g in result.groups),
        "nodes": len(net.nodes), "edges": len(net.edges),
        "junctions": sum(net.count(k) for k in JUNCTIONS),
        "warnings": len(result.warnings),
        "power_mw": round(float(result.power), 2),
        "simulated": len(net.nodes) <= planner.SIMULATION_LIMIT,
    }


def compute(data, case, record, send):
    """Corre as três fases como a app. Envia cada uma ao acabar, para um timeout não as perder."""
    from app import checklist                      # já carregados pelo worker
    from app.ui import graph_view

    def timed(name, work):
        record["failed_phase"] = name
        send({"phase": name})
        wall, cpu = time.perf_counter(), time.process_time()
        try:
            return work()
        finally:
            record["phases"][name] = time.perf_counter() - wall
            record["cpu_seconds"] += time.process_time() - cpu

    def done(metrics):
        record.update(metrics)
        send({"partial": {"phases": dict(record["phases"]), **metrics}})

    if case["kind"] == "energy":
        options = Options(**case["options"])
        plan = timed("plan", lambda: energy_plan.plan(
            data, energy_plan.Request(**case["request"]), options))
    else:
        project = Project(targets=[Target(item, str(rate)) for item, rate in case["targets"]])
        options = project.options
        plan = timed("plan", lambda: planner.plan(data, project))
    done(plan_size(plan))

    found = timed("checklist_build", lambda: checklist.build(data, plan, options))
    done({"floors": len(found.plant.floors),
          "foundations": sum(w * d for w, d in found.plant.floors),
          "belt_runs": len(found.plant.belts), "steps": len(found.steps)})

    graph = timed("graph_prepare", lambda: graph_view.prepare(data, plan))[0]
    done({"graph_cards": len(graph.cards), "graph_links": len(graph.links),
          "graph_forced_simple": graph_view.too_big(plan)})
    del record["failed_phase"]


def describe(error) -> dict:
    return {"status": "error", "error": f"{type(error).__name__}: {error}"[:2000],
            "traceback": traceback.format_exc()[-4000:]}


def worker(pipe):
    """Processo separado: permite matar um caso que não acaba sem perder os outros."""
    try:
        try:                          # importar aqui: não conta para o tempo dos casos
            from app import checklist  # noqa: F401
            from app.ui import graph_view  # noqa: F401
            data = GameData()
        except Exception as error:
            pipe.send({"ready": False, "error": f"{type(error).__name__}: {error}"})
            return
        read, source = rss_reader()
        pipe.send({"ready": True, "rss_source": source})
        while True:
            message = pipe.recv()
            if message is None:
                return
            case, trace = message
            gc.collect()
            record = {"status": "ok", "phases": {}, "cpu_seconds": 0.0}
            last = [None]

            def announce(phase, _):   # a app repete a fase em ciclos: só envia quando muda
                if phase != last[0]:
                    last[0] = phase
                    pipe.send({"phase": phase})
            if trace:
                tracemalloc.start()
            with PeakRss(read) as memory:
                try:
                    # a app anuncia o que está a fazer: segue para o terminal
                    with progress.listener(announce):
                        compute(data, case, record, pipe.send)
                except Exception as error:  # MemoryError incluído
                    record.update(describe(error))
            record["seconds"] = sum(record["phases"].values())
            if trace:
                record["heap_peak_mb"] = megabytes(tracemalloc.get_traced_memory()[1])
                tracemalloc.stop()
            record["rss_before_mb"] = megabytes(memory.before)
            record["rss_peak_mb"] = megabytes(memory.peak)
            pipe.send(record)
    except (EOFError, KeyboardInterrupt):
        pass


class Runner:
    def __init__(self, timeout):
        self.timeout, self.process, self.rss_source = timeout, None, ""

    def start(self):
        self.pipe, child = mp.Pipe()
        self.process = mp.Process(target=worker, args=(child,), daemon=True)
        self.process.start()
        child.close()                       # para recv() falhar se o filho morrer
        try:
            if not self.pipe.poll(120):
                raise RuntimeError("O processo de cálculo não arrancou.")
            ready = self.pipe.recv()
        except EOFError:
            raise RuntimeError("O processo de cálculo morreu ao arrancar.") from None
        if not ready["ready"]:
            raise SystemExit(f"Não foi possível arrancar: {ready['error']}\n"
                             "Instala as dependências: pip install -r app/requirements.txt")
        self.rss_source = ready["rss_source"]

    def run(self, case, trace, tick=lambda phase: None) -> dict:
        if self.process is None or not self.process.is_alive():
            self.start()
        start = time.perf_counter()
        partial, current = {}, "plan"
        try:
            self.pipe.send((case, trace))
            deadline = start + self.timeout if self.timeout else float("inf")
            phase = "a começar"
            while True:
                wait = min(0.25, max(0.0, deadline - time.perf_counter()))
                if self.pipe.poll(wait):
                    message = self.pipe.recv()
                    if "status" in message:
                        return message
                    if "partial" in message:
                        partial.update(message["partial"])
                        continue
                    phase = message["phase"]
                    if phase in PHASES:
                        current = phase
                if time.perf_counter() >= deadline:
                    break
                tick(phase)
            failure = {"status": "timeout", "error": f"mais de {self.timeout} s"}
        except (EOFError, OSError):
            failure = {"status": "crash", "error": "o processo terminou (falta de memória?)"}
        failure = {**partial, **failure, "failed_phase": current,
                   "seconds": time.perf_counter() - start}
        self.stop(kill=True)
        return failure

    def stop(self, kill=False):
        if self.process is None:
            return
        if not kill and self.process.is_alive():
            self.pipe.send(None)
            self.process.join(5)
        if self.process.is_alive():
            self.process.kill()
            self.process.join()
        self.pipe.close()
        self.process = None


def run_case(runner, case, heap, tick=lambda step, phase: None) -> dict:
    record = runner.run(case, heap == "inline", lambda phase: tick("tempo", phase))
    if heap == "separate" and record["status"] == "ok":
        traced = runner.run(case, True, lambda phase: tick("memória", phase))
        record["heap_peak_mb"] = traced.get("heap_peak_mb")
        if traced["status"] != "ok":
            record["heap_error"] = f"{traced['status']}: {traced.get('error', '')}"[:500]
    return record


# ---------------------------------------------------------------- terminal

def clock(seconds) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


class Screen:
    """Uma linha fixa por caso acabado e, em baixo, uma linha viva que se atualiza.

    Sem terminal interativo (saída para ficheiro) a linha viva sai de 30 em 30 s.
    Não usa códigos ANSI, para funcionar em qualquer consola do Windows.
    """

    def __init__(self):
        self.live = sys.stdout.isatty()
        self.width, self.last = 0, 0.0

    def status(self, text):
        now = time.perf_counter()
        if now - self.last < (0.25 if self.live else 30):
            return
        self.last = now
        if not self.live:
            print(text, flush=True)
            return
        text = text[:shutil.get_terminal_size().columns - 1]   # nunca passa à linha seguinte
        print("\r" + text.ljust(self.width), end="", flush=True)
        self.width = len(text)

    def line(self, text=""):
        if self.width:
            print("\r" + " " * self.width + "\r", end="")
            self.width = 0
        print(text, flush=True)


# ---------------------------------------------------------------- relatório

def summarize(records) -> dict:
    def top(key):
        values = [r[key] for r in records if r.get(key) is not None]
        return max(values) if values else None

    slowest = max(records, key=lambda r: r.get("seconds", 0), default=None)
    return {
        "cases": len(records),
        **{s: sum(r["status"] == s for r in records)
           for s in ("ok", "error", "timeout", "crash")},
        "seconds": round(sum(r.get("seconds", 0) for r in records), 3),
        "cpu_seconds": round(sum(r.get("cpu_seconds", 0) for r in records), 3),
        "phase_seconds": {p: round(sum(r.get("phases", {}).get(p, 0) for r in records), 3)
                          for p in PHASES},
        "max_floors": top("floors"), "max_steps": top("steps"),
        "rss_peak_mb": top("rss_peak_mb"), "heap_peak_mb": top("heap_peak_mb"),
        "max_nodes": top("nodes"), "max_edges": top("edges"), "max_machines": top("machines"),
        "slowest": slowest and {"name": slowest["name"],
                                "seconds": round(slowest.get("seconds", 0), 3)},
    }


def cell(value, digits=None) -> str:
    if value is None:
        return "-"
    if digits is not None:
        return f"{value:.{digits}f}"
    return str(value).replace("|", "/").replace("\n", " ")


def markdown(report) -> str:
    env = report["environment"]
    lines = ["# Teste de stress do planeador", "",
             f"- Início: {report['started']}",
             f"- Estado: {'INTERROMPIDO (parcial)' if report['interrupted'] else 'concluído'}",
             f"- Sistema: {env['os']}; CPU: {env['cpu']} ({env['cpus']} lógicos); "
             f"Python {env['python']}; RSS: {env['rss_source']}",
             f"- Seed: {report['config']['seed']}; timeout: {report['config']['timeout']} s; "
             f"heap: {report['config']['heap']}; quick: {report['config']['quick']}",
             f"- Duração total do script: {report['elapsed_seconds']:.1f} s", "",
             f"- Simples: profundidade <= {SIMPLE_MAX_DEPTH} "
             f"({len(report['heuristics']['simples'])} itens); complicados: "
             f"{len(report['heuristics']['complicados'])} itens.",
             f"- Mais complicado: {report['heuristics']['mais_complicado']['item']} "
             f"(maior profundidade, depois receitas e recursos).",
             "- Excluídos (sem cadeia): "
             f"{', '.join(report['heuristics']['sem_cadeia_excluidos']) or 'nenhum'}.", "",
             "## Totais", "",
             "Timeouts e crashes contam o tempo gasto até o processo ser morto.", "",
             "| categoria | casos | ok | erro | timeout | crash | plan s | checklist s | grafo s "
             "| total s | CPU s | RSS pico MB | heap pico MB | mais lento |",
             "|" + "---|" * 14]
    rows = list(report["categories"].items()) + [("TOTAL", report["total"])]
    for name, s in rows:
        slowest = s["slowest"]
        lines.append("| " + " | ".join([
            name, *(str(s[k]) for k in ("cases", "ok", "error", "timeout", "crash")),
            *(cell(s["phase_seconds"][p], 2) for p in PHASES),
            cell(s["seconds"], 2), cell(s["cpu_seconds"], 2), cell(s["rss_peak_mb"]),
            cell(s["heap_peak_mb"]),
            cell(slowest and f"{slowest['name']} ({slowest['seconds']} s)")]) + " |")
    for category in report["categories"]:
        lines += ["", f"## {category}", "",
                  "| caso | estado | plan s | checklist s | grafo s | total s | CPU s "
                  "| RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções "
                  "| avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |",
                  "|" + "---|" * 21]
        for r in report["cases"]:
            if r["category"] != category:
                continue
            lines.append("| " + " | ".join([
                cell(r["name"]), r["status"],
                *(cell(r.get("phases", {}).get(p), 3) for p in PHASES),
                *(cell(r.get(k), 3) for k in ("seconds", "cpu_seconds")),
                *(cell(r.get(k)) for k in (
                    "rss_before_mb", "rss_peak_mb", "heap_peak_mb", "machines", "nodes", "edges",
                    "junctions", "warnings", "power_mw", "simulated", "floors", "foundations",
                    "steps", "graph_cards"))]) + " |")
    failed = [r for r in report["cases"] if r["status"] != "ok"]
    if failed:
        lines += ["", "## Falhas", ""]
        lines += [f"- [{r['category']}] {r['name']} (fase {r.get('failed_phase', '-')}): "
                  f"{cell(r.get('error'))[:300]}" for r in failed]
    return "\n".join(lines) + "\n"


def save(folder, report, records, started):
    report["elapsed_seconds"] = time.perf_counter() - started
    report["categories"] = {c: summarize([r for r in records if r["category"] == c])
                            for c in CATEGORIES if any(r["category"] == c for r in records)}
    report["total"] = summarize(records)
    report["cases"] = records
    (folder / "relatorio.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    (folder / "relatorio.md").write_text(markdown(report), encoding="utf-8")


# ---------------------------------------------------------------- principal

def new_results_folder(base) -> Path:
    """Pasta nova com data e hora; nunca reutiliza a de outra execução."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    folder, number = base / stamp, 1
    while True:
        try:
            folder.mkdir(parents=True)
            return folder
        except FileExistsError:
            number += 1
            folder = base / f"{stamp}_{number}"

def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Teste de stress do planeador.")
    parser.add_argument("--out", type=Path, help="pasta do relatório (omissão: results/<data_hora>/ ao lado do script)")
    parser.add_argument("--seed", type=int, default=12345)
    parser.add_argument("--timeout", type=float, default=300,
                        help="segundos por cálculo; 0 = sem limite (omissão: 300)")
    parser.add_argument("--heap", choices=("separate", "inline", "off"), default="separate",
                        help="tracemalloc: 2.ª passagem, na mesma (tempos inflacionados) ou não")
    parser.add_argument("--category", default=",".join(CATEGORIES),
                        help="lista separada por vírgulas: " + ",".join(CATEGORIES))
    parser.add_argument("--quick", action="store_true", help="até 5 casos por categoria")
    parser.add_argument("--list", action="store_true", help="só lista os casos")
    parser.add_argument("--retry", type=Path, metavar="RELATORIO_JSON",
                        help="repete só os casos que não ficaram ok nesse relatório")
    args = parser.parse_args(argv)

    wanted = {c.strip() for c in args.category.split(",") if c.strip()}
    if not wanted or wanted - set(CATEGORIES):
        parser.error("categorias válidas: " + ", ".join(CATEGORIES))
    cases, heuristics = build_cases(GameData(), args.seed)
    if args.retry:                      # usa as definições gravadas: exatamente os mesmos casos
        old = json.loads(args.retry.read_text(encoding="utf-8"))
        failed = {(r["category"], r["name"]) for r in old["cases"] if r["status"] != "ok"}
        cases = [c for c in old["case_definitions"] if (c["category"], c["name"]) in failed]
        args.seed = old["config"]["seed"]
        if not cases:
            print("Nada para repetir: nesse relatório ficou tudo ok.")
            return 0
    cases = [c for c in cases if c["category"] in wanted]
    if args.quick:
        cases = quick_subset(cases)
    counts = {c: sum(x["category"] == c for x in cases) for c in CATEGORIES if c in wanted}
    counts = {c: n for c, n in counts.items() if n}
    if args.list:
        for case in cases:
            targets = ", ".join(f"{i}={r}" for i, r in case.get("targets", []))
            print(f"[{case['category']}] {case['name']}  {targets}")
        print(f"\n{len(cases)} casos: {counts}")
        return 0

    if args.out:
        folder = args.out
        folder.mkdir(parents=True, exist_ok=True)
    else:
        folder = new_results_folder(HERE / "results")
    runner = Runner(args.timeout)
    runner.start()                          # o carregamento dos dados não conta para os casos
    report = {
        "started": datetime.now().astimezone().isoformat(timespec="seconds"),
        "interrupted": False,
        "config": {"seed": args.seed, "timeout": args.timeout, "heap": args.heap,
                   "quick": args.quick, "categories": sorted(wanted),
                   "retry": str(args.retry) if args.retry else None},
        "environment": {"os": platform.platform(), "python": platform.python_version(),
                        "cpu": platform.processor() or platform.machine(),
                        "cpus": os.cpu_count(), "rss_source": runner.rss_source},
        "heuristics": heuristics,
        "case_definitions": cases,
    }
    records, started = [], time.perf_counter()
    screen = Screen()
    screen.line(f"TESTE DE STRESS: {len(cases)} casos em {len(counts)} categorias")
    for number, (category, total) in enumerate(counts.items(), 1):
        screen.line(f"  {number}. {category.upper():<12} {total:>5} casos")
    screen.line(f"Relatório em {folder}\nCtrl+C para parar (grava o que já houver).")
    try:
        with (folder / "casos.jsonl").open("w", encoding="utf-8") as log:
            for number, (category, total) in enumerate(counts.items(), 1):
                title = f"{number}/{len(counts)} {category.upper()}"
                screen.line(f"\n=== Categoria {title}: {total} casos "
                            f"| script há {clock(time.perf_counter() - started)}")
                found = [c for c in cases if c["category"] == category]
                category_start = time.perf_counter()
                for index, case in enumerate(found, 1):
                    case_start = time.perf_counter()

                    def tick(step, phase):
                        now = time.perf_counter()
                        screen.status(
                            f"> {title} {index}/{total} faltam {total - index} | total "
                            f"{clock(now - started)} cat {clock(now - category_start)} | "
                            f"{now - case_start:.0f}s {step}: {phase} | {case['name']}")

                    tick("tempo", "a começar")
                    record = {"category": category, "name": case["name"],
                              **run_case(runner, case, args.heap, tick)}
                    records.append(record)
                    log.write(json.dumps(record, ensure_ascii=False) + "\n")
                    log.flush()
                    detail = f"{record.get('seconds', 0):.2f}s"
                    if record.get("phases"):
                        detail += " (" + ", ".join(
                            f"{label} {record['phases'][p]:.2f}"
                            for p, label in zip(PHASES, ("plan", "planta", "grafo"))
                            if p in record["phases"]) + ")"
                    if record.get("nodes") is not None:
                        detail += (f", {record['machines']} máq, {record['nodes']} nós, "
                                   f"{record['edges']} lig, {record['warnings']} avisos")
                    if record.get("rss_peak_mb") is not None:
                        detail += f", RSS {record['rss_peak_mb']} MB"
                    if record.get("heap_peak_mb") is not None:
                        detail += f", heap {record['heap_peak_mb']} MB"
                    if record["status"] != "ok":
                        detail += (f" -> na fase {record.get('failed_phase', '-')}: "
                                   f"{cell(record.get('error'))[:150]}")
                    screen.line(f"[{clock(time.perf_counter() - started)}] {title} "
                                f"{index}/{total} {record['status'].upper():<7} "
                                f"{case['name']} | {detail}")
                s = summarize([r for r in records if r["category"] == category])
                screen.line(f"--- {category.upper()} acabou em "
                            f"{clock(time.perf_counter() - category_start)}: ok {s['ok']}, "
                            f"erro {s['error']}, timeout {s['timeout']}, crash {s['crash']}; "
                            f"soma dos cálculos {s['seconds']} s (plan {s['phase_seconds']['plan']}, "
                            f"planta {s['phase_seconds']['checklist_build']}, grafo "
                            f"{s['phase_seconds']['graph_prepare']}); RSS pico {s['rss_peak_mb']} MB")
                save(folder, report, records, started)
    except KeyboardInterrupt:
        report["interrupted"] = True
        screen.line("\nInterrompido: a gravar o relatório parcial.")
    finally:
        runner.stop(kill=report["interrupted"])
        save(folder, report, records, started)

    total = report["total"]
    screen.line()
    print(f"Script completo em {clock(report['elapsed_seconds'])}\nTOTAL: {total['cases']} casos; ok {total['ok']}, erro {total['error']}, "
          f"timeout {total['timeout']}, crash {total['crash']}\n"
          f"Tempo {total['seconds']} s (CPU {total['cpu_seconds']} s); RSS pico "
          f"{total['rss_peak_mb']} MB; heap pico {total['heap_peak_mb']} MB\n"
          f"{folder / 'relatorio.md'}")
    return 130 if report["interrupted"] else 0


if __name__ == "__main__":
    mp.freeze_support()
    sys.exit(main())