#!/usr/bin/env python3
"""
Generate a Hubitat Package Manager manifest that installs from this fork.

Reads the upstream manifest (Govee/packageManifest2.json), rewrites every
location/betaLocation from Mavrrick's main/beta branches to this fork's
branch, points the bundle at the fork-built zip, and writes
Govee/packageManifest2-fork.json.

The upstream files are left untouched so rebasing onto upstream stays clean.
Regenerate with `make fork-manifest` after each rebase.
"""

import argparse
import json
import os
import re

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPSTREAM_PREFIX = re.compile(r"^https://github\.com/Mavrrick/Hubitat-by-Mavrrick/raw/(main|beta)/")
UPSTREAM_BUNDLE = "Govee/bundle/Govee_Integration_v2.zip"
FORK_BUNDLE = "Govee/bundle/Govee_Integration_v2-fork.zip"


def rewrite(url, prefix):
    new, count = UPSTREAM_PREFIX.subn(prefix, url)
    if count != 1:
        raise ValueError(f"Unexpected location format: {url}")
    return new.replace(UPSTREAM_BUNDLE, FORK_BUNDLE)


def main():
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--owner", default="rmonk")
    parser.add_argument("--branch", default="feature/govee-scene-dropdown-ui")
    parser.add_argument("--src", default=os.path.join(REPO_ROOT, "Govee/packageManifest2.json"))
    parser.add_argument("--out", default=os.path.join(REPO_ROOT, "Govee/packageManifest2-fork.json"))
    args = parser.parse_args()

    prefix = f"https://github.com/{args.owner}/Hubitat-by-Mavrrick/raw/{args.branch}/"

    with open(args.src) as f:
        manifest = json.load(f)

    manifest["packageName"] = f"{manifest['packageName']} ({args.owner} fork)"
    note = f"Fork build from {args.owner}/Hubitat-by-Mavrrick branch {args.branch}.\n"
    manifest["releaseNotes"] = note + manifest.get("releaseNotes", "")
    manifest["betaReleaseNotes"] = note + manifest.get("betaReleaseNotes", "")

    count = 0
    for section in ("bundles", "apps", "drivers", "libraries"):
        for entry in manifest.get(section, []):
            for key in ("location", "betaLocation"):
                if key in entry:
                    entry[key] = rewrite(entry[key], prefix)
                    count += 1

    for entry in manifest.get("bundles", []):
        path = entry["location"][len(prefix):]
        if not os.path.exists(os.path.join(REPO_ROOT, path)):
            raise FileNotFoundError(f"Bundle not built: {path} (run `make fork-bundle`)")

    with open(args.out, "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(f"Wrote {os.path.relpath(args.out, REPO_ROOT)} ({count} locations -> {prefix})")


if __name__ == "__main__":
    main()
