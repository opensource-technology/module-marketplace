#!/usr/bin/env python3
"""Builds the published site of the marketplace from list.json and files/.

    build.py --out dist            writes dist/marketplace.json (unsigned) and dist/files/
    build.py --out dist --check    the same, for a pull request: no expectation of a working key

list.json is written by people and holds everything except what comes from the files: sequence, issued, expires,
and of each release the url, SHA-256 and size of its files. Every release file must lie in
files/<module>/<version>/ and carry a signature of a key of the module's publisher.
"""

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
VALID_DAYS = 30  # D38
MAX_JAR = 200 * 1024 * 1024  # the installer takes no larger file


class Refused(Exception):
    pass


def digest(path):
    return {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size": path.stat().st_size}


def check_tools():
    """The signing tools are committed binaries: they must be the ones SHA256SUMS names."""
    sums = HERE / "tools" / "SHA256SUMS"
    if not sums.is_file():
        raise Refused("tools/SHA256SUMS is missing (see tools/README.md)")
    listed = dict(reversed(line.split()) for line in sums.read_text().splitlines() if line.strip())
    for name in ("hos-key.jar", "hos-module.jar"):
        tool = HERE / "tools" / name
        if not tool.is_file() or listed.get(name) != digest(tool)["sha256"]:
            raise Refused(f"tools/{name} is not the file tools/SHA256SUMS names")


def manifest_value(jar, key):
    with zipfile.ZipFile(jar) as z:
        text = z.read("META-INF/hos-module.yaml").decode("utf-8")
    for line in text.splitlines():
        if line.startswith(key + ":"):
            return line.split(":", 1)[1].split("#")[0].strip().strip("\"'")
    return None


def verify_signature(jar, keys):
    if not keys:
        raise Refused(f"{jar.name}: the publisher has no key in list.json")
    with tempfile.TemporaryDirectory() as tmp:
        command = ["java", "-jar", str(HERE / "tools" / "hos-module.jar"), "verify-signature", "--jar", str(jar)]
        for i, key in enumerate(keys):
            public = pathlib.Path(tmp) / f"{i}.pub.json"
            public.write_text(json.dumps(key))
            command += ["--key", str(public)]
        done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0:
        raise Refused(f"{jar.name}: {(done.stderr or done.stdout).strip()}")


def release_files(base, module, release, keys):
    version = release["version"]
    folder = pathlib.Path("files") / module / version
    jar = HERE / folder / f"{module}-{version}.jar"
    signature = jar.with_name(jar.name + ".sig")
    sources = jar.with_name(f"{module}-{version}-sources.jar")
    for needed in (jar, signature, sources):
        if not needed.is_file():
            raise Refused(f"{module} {version}: {needed.relative_to(HERE)} is missing")
    if jar.stat().st_size > MAX_JAR:
        raise Refused(f"{jar.name} is larger than the installer takes")
    for key, wanted in (("id", module), ("version", version)):
        found = manifest_value(jar, key)
        if found != wanted:
            raise Refused(f"{jar.name}: the manifest says {key} {found}, the list says {wanted}")
    verify_signature(jar, keys)
    # same host as the list: the installer follows no redirect and fetches from no other host
    url = lambda f: f"{base}/{folder.as_posix()}/{f.name}"
    return {
        **release,
        "file": {"url": url(jar), **digest(jar)},
        "signature": {"url": url(signature)},
        "sources": {"url": url(sources), **digest(sources)},
    }


def build(out, now):
    check_tools()
    listed = json.loads((HERE / "list.json").read_text(encoding="utf-8"))
    base = listed["url"].rsplit("/", 1)[0]
    publishers = {p["id"]: p["keys"] for p in listed["publishers"]}
    seen = set()
    for module in listed["modules"]:
        if module["id"] in seen:
            raise Refused(f"{module['id']} is listed twice: a module id has one publisher")
        seen.add(module["id"])
        if module["publisher"] not in publishers:
            raise Refused(f"{module['id']}: unknown publisher {module['publisher']}")
        module["releases"] = [
            release_files(base, module["id"], r, publishers[module["publisher"]]) for r in module["releases"]
        ]
    stamp = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    site = {
        **listed,
        # seconds since 1970: rises with every publication without keeping a counter anywhere
        "sequence": int(now.timestamp()),
        "issued": stamp(now),
        "expires": stamp(now + timedelta(days=VALID_DAYS)),
    }
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(HERE / "files", out / "files", ignore=shutil.ignore_patterns(".gitkeep"))
    (out / "marketplace.json").write_text(json.dumps(site, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return site


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--check", action="store_true", help="a pull request: signing keys may be absent")
    args = parser.parse_args()
    try:
        site = build(args.out, datetime.fromtimestamp(int(time.time()), timezone.utc))
        if not args.check and not site["signingKeys"]:
            raise Refused("list.json has no certificate of a working key (docs/22 section 5 of hospital-os-web)")
    except Refused as e:
        sys.exit(f"refused: {e}")
    releases = sum(len(m["releases"]) for m in site["modules"])
    print(f"{args.out}: sequence {site['sequence']}, expires {site['expires']}, {releases} release(s)")


if __name__ == "__main__":
    main()
