#!/usr/bin/env python3
"""env_drift - which environments have drifted from what was declared.

A fleet of dev, QA and staging environments drifts the moment nobody is watching: an image
pinned a year ago, a staging box with a port open to the world, a backup policy that was
never applied, a GPU environment left running after the experiment. Each one is invisible
until it is either a bill or an incident.

This compares the declared spec of each environment with what is actually running and
reports the differences.

Usage:
    python3 env_drift.py fleet.json
    python3 env_drift.py --selftest
"""
import argparse
import json
import sys

PUBLIC_PORTS = (22, 3389, 5432, 3306, 6379, 27017)


def audit_env(env, policy):
    """Every difference between declared and observed, for one environment."""
    problems = []
    name = env.get("name") or "?"
    declared = env.get("declared") or {}
    observed = env.get("observed") or {}
    max_age = policy.get("max_age_days", 180)

    for field in ("image", "cpu", "memory_gb", "backup", "patch_level"):
        if field not in declared:
            problems.append("%s declares no %s" % (name, field))
            continue
        if field in observed and observed[field] != declared[field]:
            problems.append("%s %s is %s, declared %s"
                            % (name, field, observed[field], declared[field]))

    if declared.get("backup") in (None, "none", False):
        problems.append("%s has no backup policy" % name)

    for port in observed.get("open_ports") or []:
        if port in PUBLIC_PORTS:
            problems.append("%s exposes port %d, which should not face the internet" % (name, port))

    age = observed.get("age_days")
    if age is not None and age > max_age:
        problems.append("%s has been running %d days, past the %d day rebuild point"
                        % (name, age, max_age))

    if observed.get("gpu") and not env.get("gpu_justified"):
        problems.append("%s holds a GPU with no justification recorded" % name)

    if observed.get("cpu_percent") is not None and observed["cpu_percent"] < 5 and age and age > 30:
        problems.append("%s has averaged %.1f percent CPU for %d days, so it is idle"
                        % (name, observed["cpu_percent"], age))

    return problems


def audit(fleet):
    """Findings per environment, plus a count of what is running."""
    policy = fleet.get("policy") or {}
    rows = []
    for env in fleet.get("environments") or []:
        rows.append({"name": env.get("name") or "?", "problems": audit_env(env, policy)})
    drifted = sum(1 for row in rows if row["problems"])
    return {"rows": rows, "total": len(rows), "drifted": drifted}


def report(fleet):
    result = audit(fleet)
    lines = ["%d environment(s), %d drifted." % (result["total"], result["drifted"])]
    for row in result["rows"]:
        for problem in row["problems"]:
            lines.append("  %s" % problem)
    return "\n".join(lines)


FLEET = {
    "policy": {"max_age_days": 180},
    "environments": [
        {"name": "qa-api", "gpu_justified": False,
         "declared": {"image": "api:2026.12", "cpu": 2, "memory_gb": 4, "backup": "nightly",
                      "patch_level": "2026-12"},
         "observed": {"image": "api:2026.12", "cpu": 2, "memory_gb": 4, "backup": "nightly",
                      "patch_level": "2026-12", "open_ports": [443], "age_days": 20,
                      "cpu_percent": 42.0}},
        {"name": "staging-web", "gpu_justified": False,
         "declared": {"image": "web:2026.11", "cpu": 4, "memory_gb": 8, "backup": "weekly",
                      "patch_level": "2026-11"},
         "observed": {"image": "web:2026.08", "cpu": 4, "memory_gb": 8, "backup": "weekly",
                      "patch_level": "2026-08", "open_ports": [443, 5432], "age_days": 240,
                      "cpu_percent": 31.0}},
        {"name": "ml-scratch", "gpu_justified": False,
         "declared": {"image": "ml:2026.12", "cpu": 8, "memory_gb": 32, "backup": "none",
                      "patch_level": "2026-12"},
         "observed": {"image": "ml:2026.12", "cpu": 8, "memory_gb": 32, "backup": "none",
                      "patch_level": "2026-12", "open_ports": [22], "age_days": 90,
                      "gpu": True, "cpu_percent": 1.2}},
        {"name": "dev-db",
         "declared": {"image": "pg:16", "cpu": 2, "memory_gb": 8},
         "observed": {"image": "pg:16", "cpu": 2, "memory_gb": 8, "open_ports": [5432],
                      "age_days": 15, "cpu_percent": 12.0}},
    ],
}


def selftest():
    result = audit(FLEET)
    by_name = {row["name"]: row["problems"] for row in result["rows"]}

    assert by_name["qa-api"] == [], by_name["qa-api"]

    staging = " | ".join(by_name["staging-web"])
    assert "staging-web image is web:2026.08, declared web:2026.11" in staging, staging
    assert "exposes port 5432" in staging, staging
    assert "past the 180 day rebuild point" in staging, staging

    scratch = " | ".join(by_name["ml-scratch"])
    assert "has no backup policy" in scratch, scratch
    assert "holds a GPU with no justification recorded" in scratch, scratch
    assert "so it is idle" in scratch, scratch

    devdb = " | ".join(by_name["dev-db"])
    assert "declares no backup" in devdb, devdb
    assert "exposes port 5432" in devdb, devdb

    assert result["total"] == 4 and result["drifted"] == 3, result
    text = report(FLEET)
    assert text.startswith("4 environment(s), 3 drifted."), text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Find environments that drifted from their declared spec.")
    parser.add_argument("path")
    args = parser.parse_args(argv[1:])
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
