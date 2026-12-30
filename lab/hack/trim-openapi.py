#!/usr/bin/env python3
"""Keeps of a cluster's OpenAPI only what the lab's cluster stores.

  kubectl get --raw /openapi/v3/apis/apps/v1 > apps.json
  kubectl get --raw /openapi/v3/api/v1       > core.json
  hack/trim-openapi.py apps.json core.json > cluster/schema.json

The result feeds kubectl explain and the strict field check of the lab, so both
speak from the schema of a real API server.
"""
import json
import sys

KINDS = {
    "deployments": ("apps", "Deployment"),
    "replicasets": ("apps", "ReplicaSet"),
    "pods": ("", "Pod"),
    "services": ("", "Service"),
    "configmaps": ("", "ConfigMap"),
    "namespaces": ("", "Namespace"),
    "nodes": ("", "Node"),
    "events": ("", "Event"),
}
KEEP = ("description", "type", "format", "enum", "required", "x-kubernetes-int-or-string")


def ref_of(schema):
    """The $ref of a schema, also when it is wrapped in a one-element allOf."""
    ref = schema.get("$ref")
    if not ref and len(schema.get("allOf", [])) == 1:
        ref = schema["allOf"][0].get("$ref")
    return ref.rsplit("/", 1)[1] if ref else None


def trim(schema, queue):
    out = {k: schema[k] for k in KEEP if k in schema}
    ref = ref_of(schema)
    if ref:
        out["ref"] = ref
        queue.append(ref)
    if "items" in schema:
        out["items"] = trim(schema["items"], queue)
    if isinstance(schema.get("additionalProperties"), dict):
        out["map"] = trim(schema["additionalProperties"], queue)
    if "properties" in schema:
        out["properties"] = {k: trim(v, queue) for k, v in schema["properties"].items()}
    return out


def main():
    schemas = {}
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            schemas.update(json.load(f)["components"]["schemas"])
    by_gvk = {}
    for name, schema in schemas.items():
        for gvk in schema.get("x-kubernetes-group-version-kind", []):
            by_gvk[(gvk["group"], gvk["kind"])] = name
    kinds, queue = {}, []
    for plural, (group, kind) in KINDS.items():
        kinds[plural] = {"group": group, "kind": kind, "version": "v1", "ref": by_gvk[(group, kind)]}
        queue.append(by_gvk[(group, kind)])
    defs = {}
    while queue:
        name = queue.pop()
        if name not in defs:
            defs[name] = {}
            defs[name] = trim(schemas[name], queue)
    json.dump({"kinds": kinds, "defs": defs}, sys.stdout, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
