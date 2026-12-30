#!/usr/bin/env python3
"""Makes the ApplicationDefinitions of the catalog from appdefs.yaml.

The schema of an application is the values.schema.json of its chart and the
icon is the chart's logo, so the catalog cannot offer what the chart does not
accept.

    gen-appdefs.py           write cozyrds/
    gen-appdefs.py --check   fail when cozyrds/ differs
"""
import base64
import json
import pathlib
import sys

import yaml

PACKAGES = pathlib.Path(__file__).resolve().parent.parent / "repos/tatarnetes/packages"
RD = PACKAGES / "system/tatarnetes-rd"
HEADER = "# Made by tools/gen-appdefs.py from appdefs.yaml and the chart's schema and logo.\n"


def artifact_name(source: str, variant: str, component: str) -> str:
    """The rule of Cozystack for the name of a component's ExternalArtifact."""
    return "-".join(part.replace(".", "-") for part in (source, variant, component))


def keys_order(schema: dict, path: tuple[str, ...] = ("spec",)) -> list[list[str]]:
    order = []
    for name, prop in schema.get("properties", {}).items():
        order.append([*path, name])
        order += keys_order(prop, (*path, name))
    return order


def definition(spec: dict, app: dict) -> dict:
    name = app["component"]
    chart = PACKAGES / "apps" / name
    schema = json.loads((chart / "values.schema.json").read_text(encoding="utf-8"))
    shown = [{"resourceNames": [f"{name}-{{{{ .name }}}}"]}]
    return {
        "apiVersion": "cozystack.io/v1alpha1",
        "kind": "ApplicationDefinition",
        "metadata": {"name": name},
        "spec": {
            "application": {
                "kind": app["kind"],
                "plural": app["pluralName"],
                "singular": app["kind"].lower(),
                "openAPISchema": json.dumps(schema, separators=(",", ":"), ensure_ascii=False),
            },
            "release": {
                "prefix": f"{name}-",
                "labels": {"sharding.fluxcd.io/key": "tenants"},
                "chartRef": {
                    "kind": "ExternalArtifact",
                    "name": artifact_name(spec["packageSource"], spec["variant"], name),
                    "namespace": spec["artifactNamespace"],
                },
                # Helm's legacy strategy waits for workloads and not for HelmReleases. The
                # default one waits for both, and then a few orders at a time hold every
                # worker of helm-controller, and the releases they wait for never start.
                # healthCheckExprs do not help: a release not yet started counts as in
                # progress whatever the expression says (seen with helm-controller 1.5.0).
                **({"waitStrategy": "legacy"} if app.get("makesReleases") else {}),
            },
            "dashboard": {
                "category": spec["category"],
                "singular": app["singular"],
                "plural": app["plural"],
                "description": app["description"],
                "tags": app["tags"],
                "weight": app["weight"],
                "icon": base64.b64encode((chart / f"logos/{name}.svg").read_bytes()).decode("ascii"),
                "keysOrder": [["apiVersion"], ["kind"], ["metadata"], ["metadata", "name"], *keys_order(schema)],
            },
            "services": {"exclude": [], "include": shown},
            "ingresses": {"exclude": [], "include": shown},
        },
    }


def build() -> dict[str, str]:
    """The files of cozyrds/, by name."""
    spec = yaml.safe_load((RD / "appdefs.yaml").read_text(encoding="utf-8"))
    return {
        f"{app['component']}.yaml": HEADER + yaml.safe_dump(definition(spec, app), allow_unicode=True, sort_keys=False, width=10**6)
        for app in spec["apps"]
    }


def main() -> int:
    dest = RD / "cozyrds"
    files = build()
    if "--check" in sys.argv[1:]:
        have = {p.name: p.read_text(encoding="utf-8") for p in dest.glob("*.yaml")}
        if have != files:
            print("cozyrds/ differs from what the charts say: run make gen", file=sys.stderr)
            return 1
        return 0
    dest.mkdir(exist_ok=True)
    for name, text in files.items():
        (dest / name).write_text(text, encoding="utf-8")
        print(f"cozyrds/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
