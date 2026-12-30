#!/usr/bin/env python3
"""Checks of the Tatarnetes catalog.

cozypkg validates the structure of the repository and the chart references of
the application definitions. This script checks what cozypkg does not look at:
the references inside the HelmReleases that our applications render, the schemas
next to the default values, and the promises about access that the README makes.

A check of a rule comes with a mutation: the rule is broken in a copy, and the
check has to notice.

    COZYPKG=/path/to/cozypkg check.py
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGES = pathlib.Path("repos/tatarnetes/packages")
COZYPKG = os.environ.get("COZYPKG") or shutil.which("cozypkg")
FIELDS = {"name", "ociRef", "version", "description", "homepage", "maintainer", "tags", "signing"}
APPS = ["tatarnetes", "tatarnetes-handbook", "tatarnetes-lab", "tatarnetes-workbench"]
NEEDS_CLUSTER = {"tatarnetes", "tatarnetes-workbench"}
SHARD = "sharding.fluxcd.io/key"
HOST = "tatar.example.org"
failures: list[str] = []


def report(ok: bool, text: str) -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {text}")
    if not ok:
        failures.append(text)


def run(*args: str, cwd: pathlib.Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)


def render(chart: pathlib.Path, *sets: str) -> list[dict] | None:
    """The objects of a chart, or None when helm refuses the values."""
    flags = [f for s in sets for f in ("--set", s)]
    r = run("helm", "template", "tatarnetes-demo", str(chart), "--namespace", "tenant-demo", *flags)
    if r.returncode != 0:
        return None
    try:
        return [d for d in yaml.safe_load_all(r.stdout) if d]
    except yaml.YAMLError:
        return None


def of_kind(docs: list[dict] | None, kind: str) -> list[dict]:
    return [d for d in docs or [] if d["kind"] == kind]


def artifacts(tree: pathlib.Path) -> set[str]:
    source = yaml.safe_load((tree / "sources/tatarnetes.yaml").read_text(encoding="utf-8"))
    prefix = source["metadata"]["name"].replace(".", "-")
    return {f"{prefix}-{v['name']}-{c['name']}" for v in source["spec"]["variants"] for c in v["components"]}


def required(app: str) -> list[str]:
    return ["cluster=demo"] if app in NEEDS_CLUSTER else []


def mutate(name: str, old: str, new: str, broken: Callable[[pathlib.Path], bool], text: str) -> None:
    """Replaces old by new in a copy of the packages; broken has to say yes."""
    with tempfile.TemporaryDirectory() as tmp:
        tree = pathlib.Path(tmp) / "packages"
        shutil.copytree(ROOT / PACKAGES, tree)
        file = tree / name
        before = file.read_text(encoding="utf-8")
        if old not in before:
            report(False, f"mutation: {name} has no {old!r}")
            return
        file.write_text(before.replace(old, new), encoding="utf-8")
        report(broken(tree), f"mutation: {text}")


def check_index() -> None:
    print("Index entry")
    entry = yaml.safe_load((ROOT / "index/tatarnetes.yaml").read_text(encoding="utf-8"))
    report(set(entry) == FIELDS, "has the eight fields of the index")
    report(entry["signing"]["identity"].endswith("/publish.yml@refs/heads/main"), "names the identity that publish.yml signs with")
    r = run(COZYPKG, "search", "--index", "index", "tatar")
    report(r.returncode == 0 and "tatarnetes" in r.stdout, "cozypkg search finds it")
    with tempfile.TemporaryDirectory() as tmp:
        (pathlib.Path(tmp) / "t.yaml").write_text(yaml.safe_dump({**entry, "kind": "Image"}), encoding="utf-8")
        r = run(COZYPKG, "search", "--index", tmp)
        report(r.returncode != 0 or "unknown field" in r.stdout + r.stderr, "mutation: a ninth field is refused")


def valid(tree: pathlib.Path) -> bool:
    """Without errors and warnings.

    cozypkg skips an application definition that has "{{" in it, and ours name
    their Services with {{ .name }}, so it reads a copy with a name filled in.
    """
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp) / tree.name
        shutil.copytree(tree, copy)
        for file in copy.rglob("cozyrds/*.yaml"):
            file.write_text(file.read_text(encoding="utf-8").replace("{{ .name }}", "demo"), encoding="utf-8")
        r = run(COZYPKG, "validate", str(copy))
    return r.returncode == 0 and "0 error(s), 0 warning(s)" in r.stdout


def check_validate() -> None:
    print("cozypkg validate")
    report(valid(ROOT / "repos/tatarnetes"), "the repository in git")
    with tempfile.TemporaryDirectory() as tmp:
        r = run("tools/stage.sh", tmp)
        staged = pathlib.Path(tmp) / "tatarnetes"
        report(r.returncode == 0 and valid(staged), "the staged tree")
        report(valid(staged / "packages"), "the staged tree in the form of the artifact, without packages/")
        report(not any(p.is_symlink() for p in staged.rglob("*")), "the staged tree has no symlinks")
    mutate(
        "system/tatarnetes-rd/cozyrds/tatarnetes-lab.yaml", "tatarnetes-apps-default-tatarnetes-lab", "nonsense",
        lambda tree: not valid(tree), "a definition with a wrong chart reference is refused",
    )


def dangling(tree: pathlib.Path) -> set[str]:
    refs = set()
    for app in NEEDS_CLUSTER:
        refs |= {r["spec"]["chartRef"]["name"] for r in of_kind(render(tree / "apps" / app, "cluster=demo"), "HelmRelease")}
    return (refs or {"nothing rendered"}) - artifacts(tree)


def check_references() -> None:
    print("HelmReleases of the applications")
    tree = ROOT / PACKAGES
    report(not dangling(tree), "every chart they name is a component of this repository")
    for app in sorted(NEEDS_CLUSTER):
        for file in ("_helpers.tpl", "releases.yaml"):
            name = f"apps/{app}/templates/{file}"
            if (tree / name).exists() and "tatarnetes-apps-default-" in (tree / name).read_text(encoding="utf-8"):
                mutate(name, "tatarnetes-apps-default-", "tatarnetes-default-", lambda t: bool(dangling(t)), f"a wrong prefix in {name} is noticed")
    inner = of_kind(render(tree / "apps/tatarnetes", "cluster=demo"), "HelmRelease")
    report(len(inner) == 2 and all(r["metadata"]["labels"].get(SHARD) == "tenants" for r in inner), "so do the two releases of tatarnetes")
    for chart, count in (("tatarnetes-freeze", 6), ("tatarnetes-toolbox", 5)):
        report(len(render(tree / "system" / chart) or []) >= count, f"{chart} renders")
    releases = of_kind(render(tree / "apps/tatarnetes-workbench", "cluster=demo"), "HelmRelease")
    report(len(releases) == 3, "the workbench orders three applications")
    for r in releases:
        app = r["spec"]["chartRef"]["name"].removeprefix("tatarnetes-apps-default-")
        with tempfile.NamedTemporaryFile("w", suffix=".yaml") as f:
            yaml.safe_dump(r["spec"]["values"], f)
            f.flush()
            ok = run("helm", "template", "x", str(tree / "apps" / app), "-f", f.name).returncode == 0
        report(ok, f"the chart {app} accepts the workbench's values")
        report(r["metadata"]["labels"].get(SHARD) == "tenants", f"{app}: its release goes to the controllers of tenants")


def check_schemas() -> None:
    print("Schemas")
    r = run(sys.executable, "tools/gen-appdefs.py", "--check")
    report(r.returncode == 0, "the application definitions match the charts")
    for app in APPS:
        chart = ROOT / PACKAGES / "apps" / app
        schema = json.loads((chart / "values.schema.json").read_text(encoding="utf-8"))
        values = yaml.safe_load((chart / "values.yaml").read_text(encoding="utf-8"))
        report(same_shape(schema, values), f"{app}: the schema has the keys and the defaults of values.yaml")
        report(render(chart, *required(app), "_cluster.solver=http01", "_namespace.host=x") is not None, f"{app}: accepts what the engine adds")
        report(render(chart, *required(app), "host=https://x/", "hosts.lab=https://x/") is None, f"{app}: refuses a host that is a URL")
    for app in sorted(NEEDS_CLUSTER):
        report(render(ROOT / PACKAGES / "apps" / app) is None, f"{app}: refuses to install without a cluster")
    chart = ROOT / PACKAGES / "apps/tatarnetes"
    for wrong in ("freeze.mode=block", "freeze.colour=red", "toolbox.role=cluster-admin", "freeze.today=tomorrow"):
        report(render(chart, "cluster=demo", wrong) is None, f"tatarnetes: refuses {wrong}")


def same_shape(schema: dict, values: dict) -> bool:
    props = schema["properties"]
    if set(props) != set(values):
        return False
    for key, prop in props.items():
        if prop["type"] == "object":
            if not same_shape(prop, values[key]):
                return False
        elif key not in schema.get("required", []) and prop["default"] != values[key]:
            return False
    return True


def reads_admin(tree: pathlib.Path) -> list[str]:
    """Long-running containers that mount the administrator's Secret."""
    out = []
    for d in of_kind(render(tree / "apps/tatarnetes", "cluster=demo"), "Deployment"):
        spec = d["spec"]["template"]["spec"]
        admin = {v["name"] for v in spec["volumes"] if "secret" in v}
        out += [c["name"] for c in spec["containers"] if admin & {m["name"] for m in c["volumeMounts"]}]
    return out


def check_access() -> None:
    print("Access")
    tree = ROOT / PACKAGES
    report(not reads_admin(tree), "Headlamp's container does not see the administrator's kubeconfig")
    mutate(
        "apps/tatarnetes/templates/headlamp.yaml", "- {name: kube, mountPath: /kube, readOnly: true}",
        "- {name: admin, mountPath: /kube, readOnly: true}", lambda t: bool(reads_admin(t)), "Headlamp with that kubeconfig is noticed",
    )
    for app in ("tatarnetes", "tatarnetes-handbook", "tatarnetes-lab"):
        chart = tree / "apps" / app
        report(not of_kind(render(chart, *required(app)), "Ingress"), f"{app}: no Ingress without a host")
        found = of_kind(render(chart, *required(app), f"host={HOST}"), "Ingress")
        report(
            len(found) == 1 and found[0]["spec"]["tls"][0]["hosts"] == [HOST]
            and found[0]["metadata"]["annotations"]["nginx.ingress.kubernetes.io/ssl-redirect"] == "true",
            f"{app}: an Ingress for a host is HTTPS only",
        )


def main() -> int:
    if not COZYPKG:
        sys.exit("cozypkg is not in $PATH; set COZYPKG")
    for check in (check_index, check_validate, check_references, check_schemas, check_access):
        check()
    print("Versions in the installation pages")
    r = run(sys.executable, "tools/check-docs.py")
    print(r.stdout + r.stderr, end="")
    report(r.returncode == 0, "every command names the released version")
    print(f"\n{len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
