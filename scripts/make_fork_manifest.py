#!/usr/bin/env python3
"""
Generate a Hubitat Package Manager manifest that installs from this fork.

Reads the upstream manifest (Govee/packageManifest2.json), rewrites every
location/betaLocation from Mavrrick's main/beta branches to this fork's
branch, points the bundle at the fork-built zip, and writes
Govee/packageManifest2-fork.json. Also writes repository-fork.json, an HPM
repository listing for the fork manifest, so HPM's Match Up (with Fast Match
off) can link already-installed code to the fork package.

The upstream files are left untouched so rebasing onto upstream stays clean.
Regenerate with `make fork-manifest` after each rebase.

Fork version suffix: every version/betaVersion gets a numeric fourth part
(2.3.1 -> 2.3.1.N) so Hubitat Package Manager offers fork updates. HPM strips
everything except digits and dots before comparing, so the suffix must be
numeric; 2.3.1.N sorts above 2.3.1 and below upstream's next 2.3.2. When
--fork-version is omitted the suffix in the existing fork manifest is reused;
--bump increments it.
"""

import argparse
import json
import os
import re
import uuid

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPSTREAM_PREFIX = re.compile(r"^https://github\.com/Mavrrick/Hubitat-by-Mavrrick/raw/(main|beta)/")
UPSTREAM_BUNDLE = "Govee/bundle/Govee_Integration_v2.zip"
FORK_BUNDLE = "Govee/bundle/Govee_Integration_v2-fork.zip"


def rewrite(url, prefix):
    new, count = UPSTREAM_PREFIX.subn(prefix, url)
    if count != 1:
        raise ValueError(f"Unexpected location format: {url}")
    return new.replace(UPSTREAM_BUNDLE, FORK_BUNDLE)


def current_fork_version(path):
    """Return N from the existing fork manifest's first versioned entry, or None."""
    if not os.path.exists(path):
        return None
    with open(path) as f:
        manifest = json.load(f)
    for section in ("bundles", "apps", "drivers", "libraries"):
        for entry in manifest.get(section, []):
            if "version" in entry:
                parts = entry["version"].split(".")
                return int(parts[3]) if len(parts) == 4 and parts[3].isdigit() else None
    return None


def add_suffix(version, fork_version):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"Expected a three-part numeric version, got: {version}")
    return f"{version}.{fork_version}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--owner", default="rmonk")
    parser.add_argument("--branch", default="feature/govee-scene-dropdown-ui")
    parser.add_argument("--src", default=os.path.join(REPO_ROOT, "Govee/packageManifest2.json"))
    parser.add_argument("--out", default=os.path.join(REPO_ROOT, "Govee/packageManifest2-fork.json"))
    parser.add_argument("--repo-out", default=os.path.join(REPO_ROOT, "repository-fork.json"))
    parser.add_argument("--fork-version", type=int,
                        help="numeric suffix N appended as version.N (default: reuse existing)")
    parser.add_argument("--bump", action="store_true",
                        help="increment the existing fork version suffix")
    args = parser.parse_args()

    existing = current_fork_version(args.out)
    if args.fork_version is not None and args.bump:
        parser.error("use either --fork-version or --bump, not both")
    if args.bump:
        fork_version = (existing or 0) + 1
    elif args.fork_version is not None:
        fork_version = args.fork_version
    else:
        fork_version = existing
    if fork_version is not None and fork_version < 1:
        parser.error("--fork-version must be a positive integer")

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
            if fork_version is not None:
                for key in ("version", "betaVersion"):
                    if key in entry:
                        entry[key] = add_suffix(entry[key], fork_version)

    for entry in manifest.get("bundles", []):
        path = entry["location"][len(prefix):]
        if not os.path.exists(os.path.join(REPO_ROOT, path)):
            raise FileNotFoundError(f"Bundle not built: {path} (run `make fork-bundle`)")

    with open(args.out, "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    manifest_url = (f"https://raw.githubusercontent.com/{args.owner}/Hubitat-by-Mavrrick/"
                    f"{args.branch}/{os.path.relpath(args.out, REPO_ROOT)}")
    repository = {
        "author": args.owner,
        "gitHubUrl": f"https://github.com/{args.owner}",
        "packages": [{
            "id": str(uuid.uuid5(uuid.NAMESPACE_URL, manifest_url)),
            "name": manifest["packageName"],
            "category": "Convenience",
            "location": manifest_url,
            "description": f"Govee integration v2 from the {args.owner} fork ({args.branch})",
            "tags": ["Misc. Devices", "Cloud", "Lights & Switches", "Appliances", "Integrations"],
        }],
    }
    with open(args.repo_out, "w") as f:
        json.dump(repository, f, indent=2)
        f.write("\n")
    print(f"Wrote {os.path.relpath(args.repo_out, REPO_ROOT)} -> {manifest_url}")

    suffix = f", version suffix .{fork_version}" if fork_version is not None else ", no version suffix"
    print(f"Wrote {os.path.relpath(args.out, REPO_ROOT)} ({count} locations -> {prefix}{suffix})")


if __name__ == "__main__":
    main()
