#!/usr/bin/env python3
"""Adapts a staged tree to a sandbox without our published images and without a tap.

    sandbox-stage.py <packages directory> <namespace of the artifacts> <URL of the files>

Three things change. The HelmReleases look for their charts in the given
namespace. The site and Headlamp run on their public base images, and an init
container unpacks what our images would add: the pages and the plugin. The two
sites get half of their CPU limit, because the quota of the sandbox is shared.
All else stays as it is published. A replacement that finds nothing is an
error, so the sandbox cannot drift away from the charts without notice.
"""
import pathlib
import sys

SITE = "nginxinc/nginx-unprivileged:1.27-alpine"
HEADLAMP = "ghcr.io/headlamp-k8s/headlamp:v0.47.0"


def replace(file: pathlib.Path, *pairs: tuple[str, str]) -> None:
    text = file.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            sys.exit(f"{file}: no {old!r}")
        text = text.replace(old, new)
    file.write_text(text, encoding="utf-8")


def unpack(archive: str, image: str, indent: str = "        ") -> str:
    lines = f"""- name: sandbox-files
  image: {image}
  command: [/bin/sh, -ec, "wget -qO- {archive} | tar -xz -C /files"]
  resources: {{requests: {{cpu: 10m, memory: 16Mi}}, limits: {{cpu: 50m, memory: 64Mi}}}}
  securityContext:
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities: {{drop: [ALL]}}
  volumeMounts:
    - {{name: files, mountPath: /files}}
"""
    return "".join(indent + line + "\n" for line in lines.splitlines())


def main() -> None:
    packages, namespace, url = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    chart_ref = ("namespace: cozy-system", f"namespace: {namespace}")
    replace(packages / "apps/tatarnetes/templates/_helpers.tpl", chart_ref)
    replace(packages / "apps/tatarnetes-workbench/templates/releases.yaml", chart_ref)

    files = ("- {name: tmp, emptyDir: {}}", "- {name: tmp, emptyDir: {}}\n        - {name: files, emptyDir: {}}")
    for app in ("tatarnetes-handbook", "tatarnetes-lab"):
        (packages / "apps" / app / "images/site.tag").write_text(SITE + "\n", encoding="utf-8")
        replace(
            packages / "apps" / app / "charts/tatarnetes-web/templates/_web.tpl",
            ("      containers:\n", "      initContainers:\n" + unpack(f"{url}/site.tgz", SITE) + "      containers:\n"),
            ("- {name: tmp, mountPath: /tmp}", "- {name: tmp, mountPath: /tmp}\n            - {name: files, mountPath: /usr/share/nginx/html, readOnly: true}"),
            ("limits: {cpu: 100m, memory: 64Mi}", "limits: {cpu: 50m, memory: 64Mi}"),
            files,
        )
    (packages / "apps/tatarnetes/images/headlamp.tag").write_text(HEADLAMP + "\n", encoding="utf-8")
    replace(
        packages / "apps/tatarnetes/templates/headlamp.yaml",
        ("      initContainers:\n", "      initContainers:\n" + unpack(f"{url}/plugin.tgz", HEADLAMP)),
        ("- {name: tmp, mountPath: /tmp}", "- {name: tmp, mountPath: /tmp}\n            - {name: files, mountPath: /headlamp/plugins, readOnly: true}"),
        files,
    )


if __name__ == "__main__":
    main()
