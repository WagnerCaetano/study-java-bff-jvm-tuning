"""Shared helpers: scenario registry and Grafana dashboard queries (stdlib only)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SCENARIOS_FILE = ROOT / "bench" / "scenarios.json"
DASHBOARD_FILE = ROOT / "grafana" / "provisioning" / "dashboards" / "bff-comprehensive.json"

SERVICES = ("bff-blocking", "bff-reactive", "bff-golang")


def load_registry(path=SCENARIOS_FILE):
    registry = json.loads(Path(path).read_text(encoding="utf-8"))
    seen = set()
    for index, scenario in enumerate(registry["scenarios"]):
        if "profile" in scenario:  # a profile holds settings shared by several scenarios
            if scenario["profile"] not in registry["profiles"]:
                raise ValueError(f"{scenario['id']}: unknown profile {scenario['profile']!r}")
            scenario = registry["profiles"][scenario["profile"]] | scenario
            registry["scenarios"][index] = scenario
        sid = scenario["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", sid):
            raise ValueError(f"scenario id {sid!r} must be lowercase letters, digits, '.', '_' or '-'")
        if sid in seen:
            raise ValueError(f"duplicate scenario id {sid!r}")
        seen.add(sid)
        if scenario["service"] not in SERVICES:
            raise ValueError(f"{sid}: unknown service {scenario['service']!r} (add it to SERVICES in common.py)")
        if "gc" in scenario and scenario["gc"] not in registry["gc"]:
            raise ValueError(f"{sid}: unknown gc profile {scenario['gc']!r}")
    for scenario in registry["scenarios"]:
        if scenario.get("compare_to") and scenario["compare_to"] not in seen:
            raise ValueError(f"{scenario['id']}: compare_to {scenario['compare_to']!r} does not exist")
    return registry


def java_opts(registry, scenario, gclog):
    """JVM flags for a scenario, or None for non-JVM services."""
    if "gc" not in scenario:
        return None
    heap = scenario.get("heap", registry["defaults"]["heap"])
    return f"{registry['gc'][scenario['gc']]} {registry['java_common'].format(gclog=gclog, heap=heap)}"


def dashboard_queries(application, path=DASHBOARD_FILE):
    """Every distinct query of the Grafana dashboard, bound to one application.

    The dashboard is the single source of truth: a panel added there shows up in the
    analysis without any code change.
    """
    dashboard = json.loads(Path(path).read_text(encoding="utf-8"))
    queries, seen = [], set()
    panels = list(dashboard["panels"])
    while panels:
        panel = panels.pop(0)
        panels.extend(panel.get("panels", []))
        title = panel.get("title", "").replace("$application — ", "")
        unit = panel.get("fieldConfig", {}).get("defaults", {}).get("unit", "")
        for target in panel.get("targets", []):
            expr = target["expr"].replace("$application", application)
            if expr in seen:
                continue
            seen.add(expr)
            queries.append({
                "panel": title,
                "legend": target.get("legendFormat", ""),
                "unit": unit,
                "expr": expr,
            })
    return queries
