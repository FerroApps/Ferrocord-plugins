#!/usr/bin/env python3
"""Validates index.json for pull requests.

Usage: validate.py [--base BASE_INDEX] [--readme README] [--offline] INDEX

Checks every entry against the JSON schema, for unique ids and names, and
that the README's plugin list names exactly the ids of the index. Entries that
are new or changed compared with BASE_INDEX (all of them without --base) are
also downloaded and checked: the URL answers, the file is at most 16 MiB,
its size and SHA-256 match, it is a safe zip holding plugin.toml + plugin.wasm, the
manifest matches the entry, and (when the `wasmtime` module is installed)
the module instantiates and reports ABI 1.

This script never runs code from a plugin outside the wasm sandbox, and it
never extracts archives to disk.
"""

import argparse
import hashlib
import io
import json
import re
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

MAX_PACKAGE = 16 * 1024 * 1024
MAX_UNPACKED = 24 * 1024 * 1024
MAX_ENTRIES = 64
MAX_WASM = 8 * 1024 * 1024
MAX_MANIFEST = 64 * 1024
MIRRORED = [
    "id",
    "name",
    "version",
    "author",
    "description",
    "api_version",
    "permissions",
    "network_hosts",
]
ALLOWED_REDIRECTS = (
    "https://github.com/",
    "https://objects.githubusercontent.com/",
    "https://release-assets.githubusercontent.com/",
)

errors: list[str] = []


def fail(where: str, msg: str) -> None:
    errors.append(f"{where}: {msg}")
    print(f"::error::{where}: {msg}")


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(ALLOWED_REDIRECTS):
            raise urllib.error.URLError(f"redirect to {newurl.split('?')[0]} refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url: str) -> bytes:
    opener = urllib.request.build_opener(_Redirects)
    req = urllib.request.Request(url, headers={"User-Agent": "ferrocord-plugins-ci"})
    with opener.open(req, timeout=60) as r:
        data = r.read(MAX_PACKAGE + 1)
    if len(data) > MAX_PACKAGE:
        raise ValueError("package is larger than 16 MiB")
    return data


def safe_name(name: str) -> bool:
    n = name.replace("\\", "/")
    return (
        n
        and not n.startswith("/")
        and ".." not in n.split("/")
        and ":" not in n
        and "\0" not in n
    )


def read_package(data: bytes) -> tuple[dict, bytes]:
    z = zipfile.ZipFile(io.BytesIO(data))
    infos = z.infolist()
    if len(infos) > MAX_ENTRIES:
        raise ValueError("more than 64 files")
    total = 0
    for i in infos:
        if not safe_name(i.filename):
            raise ValueError(f"unsafe path {i.filename!r}")
        mode = (i.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ValueError(f"symlink {i.filename!r}")
        total += i.file_size
    if total > MAX_UNPACKED:
        raise ValueError("unpacks to more than 24 MiB")
    names = {i.filename for i in infos}
    prefix = ""
    if "plugin.toml" not in names:
        tops = {n.split("/", 1)[0] for n in names if "/" in n}
        if len(tops) == 1 and f"{next(iter(tops))}/plugin.toml" in names:
            prefix = next(iter(tops)) + "/"
        else:
            raise ValueError("no plugin.toml at the top level")
    toml = z.read(prefix + "plugin.toml")
    if len(toml) > MAX_MANIFEST:
        raise ValueError("plugin.toml is larger than 64 KiB")
    try:
        wasm = z.read(prefix + "plugin.wasm")
    except KeyError:
        raise ValueError("no plugin.wasm") from None
    if len(wasm) > MAX_WASM or not wasm.startswith(b"\0asm"):
        raise ValueError("plugin.wasm is not a WebAssembly module under 8 MiB")
    return tomllib.loads(toml.decode("utf-8")), wasm


def check_wasm(wasm: bytes) -> str | None:
    """Instantiates the module with stub imports; None if wasmtime is missing."""
    try:
        import wasmtime
    except ImportError:
        return None
    config = wasmtime.Config()
    config.consume_fuel = True
    engine = wasmtime.Engine(config)
    store = wasmtime.Store(engine)
    store.set_fuel(50_000_000)
    store.set_limits(memory_size=16 * 1024 * 1024)
    module = wasmtime.Module(engine, wasm)
    linker = wasmtime.Linker(engine)
    i32 = wasmtime.ValType.i32()
    linker.define_func(
        "ferrocord", "host_call", wasmtime.FuncType([i32, i32, i32], [i32]), lambda *a: -5
    )
    linker.define_func(
        "ferrocord", "host_take", wasmtime.FuncType([i32, i32], [i32]), lambda *a: 0
    )
    inst = linker.instantiate(store, module)
    exports = inst.exports(store)
    for name in ("memory", "fc_abi_version", "fc_alloc", "fc_call"):
        if name not in exports:
            raise ValueError(f"missing export {name}")
    return str(exports["fc_abi_version"](store))


def check_entry(e: dict, offline: bool) -> None:
    where = e.get("id", "?")
    if "TODO" in e.get("download_url", "") or e.get("sha256") == "0" * 64:
        fail(where, "download_url / sha256 are placeholders")
        return
    if offline:
        return
    try:
        data = download(e["download_url"])
    except Exception as ex:  # noqa: BLE001 - report any download failure
        fail(where, f"download failed: {ex}")
        return
    if e.get("size") and len(data) != e["size"]:
        fail(where, f"size is {e['size']} in the index but the file has {len(data)} bytes")
        return
    digest = hashlib.sha256(data).hexdigest()
    if digest != e["sha256"]:
        fail(where, f"sha256 mismatch: the file is {digest}")
        return
    try:
        manifest, wasm = read_package(data)
    except Exception as ex:  # noqa: BLE001
        fail(where, f"bad package: {ex}")
        return
    for key in MIRRORED:
        want = e.get(key, [] if key in ("permissions", "network_hosts") else "")
        got = manifest.get(key, [] if key in ("permissions", "network_hosts") else "")
        if key in ("permissions", "network_hosts"):
            want, got = sorted(set(want)), sorted(set(got))
        if want != got:
            fail(where, f"`{key}` is {want!r} in the index but {got!r} in plugin.toml")
    try:
        abi = check_wasm(wasm)
    except Exception as ex:  # noqa: BLE001
        fail(where, f"the module does not instantiate: {ex}")
        return
    if abi is None:
        print(f"{where}: wasmtime not installed, module not instantiated")
    elif abi != str(e.get("api_version")):
        fail(where, f"the module reports ABI {abi}, the entry says {e.get('api_version')}")
    else:
        print(f"{where}: ok ({len(data)} bytes, ABI {abi})")


def readme_ids(path: Path) -> list[str]:
    """The ids (second column, in backticks) of the README's plugin table."""
    ids = []
    in_list = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_list = line.strip() == "## Plugins"
            continue
        if in_list and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            m = re.fullmatch(r"`([a-z0-9][a-z0-9._-]*)`", cells[1]) if len(cells) > 1 else None
            if m:
                ids.append(m.group(1))
    return ids


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("index")
    ap.add_argument("--base", help="index.json of the target branch")
    ap.add_argument("--offline", action="store_true", help="skip downloads")
    ap.add_argument("--readme", help="README.md whose plugin list must match (default: next to INDEX)")
    args = ap.parse_args()

    index = json.loads(Path(args.index).read_text(encoding="utf-8"))
    schema = json.loads(
        (Path(__file__).parent.parent / "schema" / "index.schema.json").read_text()
    )
    try:
        import jsonschema
    except ImportError:
        print("::error::pip install jsonschema")
        return 2
    validator = jsonschema.Draft202012Validator(schema)
    for err in sorted(validator.iter_errors(index), key=lambda e: list(e.path)):
        fail("/".join(map(str, err.path)) or "index", err.message)

    plugins = index.get("plugins", []) if isinstance(index, dict) else []
    ids = [p.get("id") for p in plugins if isinstance(p, dict)]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        fail(str(dup), "duplicate id")
    names = [p.get("name", "").lower() for p in plugins if isinstance(p, dict)]
    for dup in sorted({n for n in names if n and names.count(n) > 1}):
        fail(dup, "duplicate name")

    readme = Path(args.readme) if args.readme else Path(args.index).parent / "README.md"
    if readme.is_file():
        listed = readme_ids(readme)
        for dup in sorted({i for i in listed if listed.count(i) > 1}):
            fail("README.md", f"`{dup}` is listed twice")
        for missing in sorted(set(ids) - set(listed)):
            fail("README.md", f"`{missing}` is in index.json but not in the README's plugin list")
        for extra in sorted(set(listed) - set(ids)):
            fail("README.md", f"`{extra}` is in the README's plugin list but not in index.json")
    else:
        fail("README.md", "missing")

    base = {}
    if args.base and Path(args.base).is_file():
        old = json.loads(Path(args.base).read_text(encoding="utf-8"))
        base = {p.get("id"): p for p in old.get("plugins", []) if isinstance(p, dict)}
    changed = [p for p in plugins if isinstance(p, dict) and base.get(p.get("id")) != p]
    print(f"{len(plugins)} entries, {len(changed)} new or changed")
    for e in changed:
        old = base.get(e.get("id"))
        if old and old.get("version") == e.get("version") and old.get("sha256") != e.get("sha256"):
            fail(e.get("id", "?"), "a new package needs a new version number")
        check_entry(e, args.offline)

    if errors:
        print(f"\n{len(errors)} problem(s)")
        return 1
    print("index.json is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
