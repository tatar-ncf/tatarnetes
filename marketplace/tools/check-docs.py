#!/usr/bin/env python3
"""Checks that the installation pages name the released version.

Every command in INSTALL.md has to work when a stranger copies it, so each
reference to something this repository publishes has to carry the version in
index/. The same holds for the catalog in the READMEs. Each rule is then broken
in a copy of the page, and has to be noticed. Needs PyYAML.
"""
import pathlib
import re
import sys

import yaml

MARKET = pathlib.Path(__file__).resolve().parent.parent
ROOT = MARKET.parent
ENTRY = yaml.safe_load(next((MARKET / "index").glob("*.yaml")).read_text(encoding="utf-8"))
NAME, CATALOG, VERSION = ENTRY["name"], ENTRY["ociRef"].removeprefix("oci://"), ENTRY["version"]
OWNER = "/".join(CATALOG.split("/")[:2])  # ghcr.io/<owner>
# The product may have another version than its catalog: the chart names it.
VALUES = MARKET / f"repos/{NAME}/packages/apps/{NAME}/values.yaml"
PRODUCT = yaml.safe_load(VALUES.read_text(encoding="utf-8")).get("version", VERSION)
PAGES = ["INSTALL.md", "INSTALL.ru.md"]
READMES = ["README.md", "marketplace/README.md"]


def joined(text: str) -> list[str]:
    """The lines of a page, with continued commands as one line."""
    return re.sub(r"\\\n\s*", " ", text).splitlines()


def wrong_tags(text: str) -> list[str]:
    tags = re.findall(re.escape(CATALOG) + r":([^\s`\"')]+)", text)
    return [f"{CATALOG}:{t} should be {VERSION}" for t in tags if t != VERSION]


def problems(text: str) -> list[str]:
    found = wrong_tags(text)
    for bad in ("<version>", "releases/latest", ":latest"):
        found += [f"{bad} is not a version"] * text.count(bad)
    for line in joined(text):
        if f"oci://{OWNER}/charts/" in line:
            version = re.search(r"--version[ =](\S+)", line)
            if not version or version[1] != VERSION.removeprefix("v"):
                found.append(f"should have --version {VERSION.removeprefix('v')}: {line}")
        for tag in re.findall(rf"github\.com/[\w-]+/{NAME}/releases/(?:download|tag)/([^/\s)\"]+)", line):
            if tag != PRODUCT:
                found.append(f"release {tag} should be {PRODUCT}")
    return found


def main() -> int:
    failed = 0

    def say(ok: bool, text: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {text}")

    for page in PAGES + READMES:
        file = ROOT / page
        if not file.exists():
            say(page not in PAGES, f"{page} does not exist")
            continue
        text = file.read_text(encoding="utf-8")
        found = problems(text) if page in PAGES else wrong_tags(text) + ["<version> in a command"] * text.count("catalog:<version>")
        say(not found, f"{page} names {VERSION}" + "".join(f"\n     {f}" for f in found))

    page = (ROOT / PAGES[0]).read_text(encoding="utf-8")
    chart = VERSION.removeprefix("v")
    for what, old, new in (
        ("another tag of the catalog", f"{CATALOG}:{VERSION}", f"{CATALOG}:v0.0.1"),
        ("another version of a chart", f"--version {chart}", "--version 0.0.1"),
        ("a chart without a version", f"--version {chart}", ""),
        ("another release", f"releases/download/{PRODUCT}/", "releases/download/v0.0.1/"),
        ("the latest release", f"releases/download/{PRODUCT}/", "releases/latest/download/"),
        ("a placeholder", f"{CATALOG}:{VERSION}", f"{CATALOG}:<version>"),
    ):
        broken = page.replace(old, new, 1)
        say(broken != page and bool(problems(broken)), f"notices {what}")
    return failed > 0


if __name__ == "__main__":
    sys.exit(main())
