# Creating a Ferrocord plugin

A Ferrocord plugin is a WebAssembly module (`plugin.wasm`) plus a manifest
(`plugin.toml`). Plugins never draw: they declare commands, message-menu
items, settings and message decorations, and Ferrocord renders them. The
full reference (ABI, permissions, limits) is Ferrocord's
[docs/plugins.md](https://github.com/FerroApps/Ferrocord/blob/development/docs/plugins.md);
this page is the short path from an empty folder to a catalog entry.

## 1. The project

One repository per plugin, named `ferrocord-plugin-<id>` by convention.

```toml
# Cargo.toml
[package]
name = "ferrocord-plugin-shout"
version = "1.0.0"
edition = "2024"
license = "MIT"

[lib]
crate-type = ["cdylib"]

[dependencies]
# The SDK is not on crates.io: take it from git, pinned to a tag or commit.
ferrocord-plugin-sdk = { git = "https://github.com/FerroApps/Ferrocord", tag = "v0.22.3" }

[profile.release]
opt-level = "s"
lto = true
codegen-units = 1
panic = "abort"
strip = true
```

```rust
// src/lib.rs
use ferrocord_plugin_sdk::prelude::*;

#[derive(Default)]
struct Shout;

impl Plugin for Shout {
    fn transform(&mut self, input: TransformInput) -> Option<String> {
        input.text.strip_prefix("!shout ").map(str::to_uppercase)
    }
}

register_plugin!(Shout);
```

```toml
# plugin.toml
id = "shout"                 # a-z 0-9 . _ -, unique in the catalog
name = "Shout"
version = "1.0.0"            # bump it for every release
author = "you"
description = "Turns !shout text into UPPERCASE before it is sent."
api_version = 1
permissions = ["transform_outgoing"]
```

Ask for the fewest permissions you need; users see all of them before they
turn the plugin on. Keep `plugin.toml` to the documented keys: store
metadata (homepage, icon, licence, minimum app version) goes in the
catalog entry, not in the manifest. Ferrocord 0.22.3 and older refuse
unknown manifest keys.

Plugins can be tested natively: on a non-wasm target the SDK's host calls go
to a recorder (`host::testing::reply`, `host::testing::take_calls`), so
`cargo test` runs your logic.

## 2. Build and package

```sh
#!/bin/sh
# build.sh: builds dist/<id>-<version>.ferroplug
set -eu
cd "$(dirname "$0")"
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown
id=$(sed -n 's/^id *= *"\(.*\)"/\1/p' plugin.toml)
version=$(sed -n 's/^version *= *"\(.*\)"/\1/p' plugin.toml)
crate=$(sed -n 's/^name *= *"\(.*\)"/\1/p' Cargo.toml | head -n1 | tr - _)
rm -rf dist && mkdir -p dist/pkg
cp plugin.toml dist/pkg/
cp "target/wasm32-unknown-unknown/release/$crate.wasm" dist/pkg/plugin.wasm
cp README.md LICENSE dist/pkg/ 2>/dev/null || true
(cd dist/pkg && zip -X -q "../$id-$version.ferroplug" *)
sha256sum "dist/$id-$version.ferroplug"
```

A `.ferroplug` is a plain zip:

```
shout-1.0.0.ferroplug
├── plugin.toml     required
├── plugin.wasm     required (at most 8 MiB)
├── icon.png        optional (PNG, at most 256 KiB)
├── README.md       optional
└── LICENSE         optional (or LICENSE.md / LICENSE.txt)
```

The whole file must be at most 16 MiB. Anything else in it is ignored, and
archives with absolute paths, `..` or symlinks are refused.

Try it: Ferrocord → User Settings → Plugins → **Install from file…** (or drop
the file on the Plugins page), then turn it on.

## 3. Release workflow

Publish from CI so the release is built from the tagged source. This
workflow releases whenever `plugin.toml`'s `version` changes on `main`:

```yaml
# .github/workflows/release.yml
name: Release
on:
  push:
    branches: [main]
    paths: ["plugin.toml"]
  workflow_dispatch:
permissions:
  contents: write
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Version
        id: v
        run: |
          echo "version=$(sed -n 's/^version *= *"\(.*\)"/\1/p' plugin.toml)" >> "$GITHUB_OUTPUT"
          echo "id=$(sed -n 's/^id *= *"\(.*\)"/\1/p' plugin.toml)" >> "$GITHUB_OUTPUT"
      - name: Skip if released
        id: exists
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          if gh release view "v${{ steps.v.outputs.version }}" >/dev/null 2>&1; then
            echo "skip=true" >> "$GITHUB_OUTPUT"
          fi
      - uses: dtolnay/rust-toolchain@stable
        if: steps.exists.outputs.skip != 'true'
        with:
          targets: wasm32-unknown-unknown
      - name: Build
        if: steps.exists.outputs.skip != 'true'
        run: sh build.sh
      - name: Publish
        if: steps.exists.outputs.skip != 'true'
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          f="dist/${{ steps.v.outputs.id }}-${{ steps.v.outputs.version }}.ferroplug"
          sha256sum "$f" | tee "$f.sha256"
          gh release create "v${{ steps.v.outputs.version }}" "$f" "$f.sha256" \
            --title "v${{ steps.v.outputs.version }}" --notes "SHA-256: $(cut -d' ' -f1 "$f.sha256")"
```

Never replace the asset of a published release: the catalog pins its
checksum. Bump the version instead.

## 4. Add it to the catalog

Fork [FerroApps/Ferrocord-plugins](https://github.com/FerroApps/Ferrocord-plugins),
add your entry to `index.json` (sorted by name), and open a pull request:

```sh
curl -LO https://github.com/YOU/ferrocord-plugin-shout/releases/download/v1.0.0/shout-1.0.0.ferroplug
sha256sum shout-1.0.0.ferroplug    # "sha256"
stat -c %s shout-1.0.0.ferroplug   # "size"
pip install jsonschema wasmtime
python3 scripts/validate.py index.json
```

The fields are described in [CONTRIBUTING.md](../CONTRIBUTING.md), along with
the review rules. For an update, publish a new release and change `version`,
`download_url`, `sha256` and `size` in your entry.
