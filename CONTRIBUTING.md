# Contributing to the Ferrocord plugin catalog

This repository is a list, not a code host: your plugin lives in your own
repository and its releases. Every addition, update and removal arrives as
a **pull request**; maintainers review it and decide whether to merge it
into the official list. Ferrocord only shows what is merged on `main` (it
fetches `index.json` from `main`), so nothing reaches users before review.

## Adding a plugin, step by step

1. Publish your plugin's `.ferroplug` on **your repository's GitHub
   Releases** (see [docs/creating-a-plugin.md](docs/creating-a-plugin.md)).
   The repository must be public and hold the plugin's source.
2. **Fork** [FerroApps/Ferrocord-plugins](https://github.com/FerroApps/Ferrocord-plugins)
   and create a branch: `git checkout -b add-<id>`.
3. Add your entry to **`index.json`** (format below; keep entries sorted by
   `name`).
4. Add one line to the plugin list in **`README.md`**, in the same position:

   ```
   | [Name](https://github.com/you/ferrocord-plugin-id) | `id` | One-line description. | permissions |
   ```

   CI fails if `index.json` and the README list do not name the same ids.
5. Check locally (optional): `pip install jsonschema wasmtime && python3 scripts/validate.py index.json`.
6. Open a pull request against `main`, **one plugin per PR**, and fill in
   the checklist of the template.

## The entry

```json
{
  "id": "fixembeds",
  "name": "FixEmbeds",
  "version": "1.0.0",
  "author": "Dasemu",
  "description": "Rewrites X/Twitter, Instagram, TikTok, Reddit, Bluesky and Pixiv links to embed-fixing mirrors before you send them.",
  "api_version": 1,
  "permissions": ["clipboard", "transform_outgoing"],
  "network_hosts": [],
  "homepage": "https://github.com/Dasemu/ferrocord-plugin-fixembeds",
  "license": "MIT",
  "icon_url": "",
  "download_url": "https://github.com/Dasemu/ferrocord-plugin-fixembeds/releases/download/v1.0.0/fixembeds-1.0.0.ferroplug",
  "sha256": "b73e5c17f822d7a5b3f4b97acd30fbaa594e78c58274a22b01657823ff3ca046",
  "size": 77447
}
```

- `id`, `name`, `version`, `author`, `description`, `api_version`,
  `permissions` (sorted) and `network_hosts` must be **exactly** what the
  package's `plugin.toml` says. CI compares them.
- `homepage`: the public repository with the plugin's source.
- `download_url`: a `.ferroplug` on **GitHub Releases** of that repository
  (`https://github.com/<owner>/<repo>/releases/download/...`).
- `sha256` / `size`: of that exact file. Ferrocord refuses a download that
  does not match, so an asset replaced after review never installs.
- `min_app_version` (optional): the oldest Ferrocord your plugin needs.
- Keep entries sorted by `name`. One plugin per pull request.

## Updating a plugin

Publish a new release with a **new version number** (never replace the asset
of a reviewed release; CI refuses a new checksum under the same version),
then open a PR that bumps `version`, `download_url`, `sha256` and `size`
(and any changed mirrored field, plus the README line if the description or
permissions changed). Updates that add permissions or hosts get the same
review as a new plugin. In Ferrocord, an update that asks for more
permissions is turned off until the user reviews them again.

## Removing a plugin

Authors can ask for removal at any time with a PR that deletes the entry
from `index.json` and its README line. Maintainers remove entries whose
release disappeared, whose checksum stopped matching, or that break the
rules below. Users who installed it keep their copy; it just stops being
offered.

## What CI checks

The `Validate index` workflow runs on every pull request (`pull_request`
from forks: read-only token, no secrets, no write access):

- `index.json` against [the JSON schema](schema/index.schema.json);
- unique ids and names;
- the README list and `index.json` name the same ids;
- for each new or changed entry: the download answers, the file's size and
  SHA-256 match, it is a safe zip holding `plugin.toml` + `plugin.wasm`, the
  `plugin.toml` inside matches the entry (`id`, `name`, `version`, `author`,
  `description`, `api_version`, `permissions`, `network_hosts`), and the
  module instantiates (wasmtime, fuel and memory capped) and reports ABI 1.

## Review rules

A maintainer reviews every entry; CI passing is necessary, not sufficient.
Reviewers check:

- the **source repository is public** and the release is built from it
  (ideally by a release workflow), under an OSI licence stated in `license`;
- the `download_url` is an asset of **that repository's GitHub Releases**;
- the `sha256` and `size` match the asset (CI);
- `permissions` and `network_hosts` match the `plugin.toml` inside the
  `.ferroplug` (CI) and what the plugin actually needs;
- the wasm is **not obfuscated** and matches the source;
- the plugin's **README explains what it does with data**: what it reads,
  what it stores, and what (if anything) it sends to each host.

Accepted:

- Plugins with public source in the linked repository, under an OSI licence,
  built from that source (a release workflow like the one in
  [docs/creating-a-plugin.md](docs/creating-a-plugin.md) makes this
  checkable).
- Permissions that match what the plugin does, nothing more. Every
  `network_hosts` entry is explained in the README of the plugin (what is
  sent there and why).

Refused:

- **Selfbots and automation**: anything that sends messages, reacts or acts
  on the account without the user's explicit action each time, scrapes
  messages or users, or works around rate limits. (The host already makes
  most of this impossible; trying is grounds for removal.)
- Plugins that send message content, user ids or other personal data to a
  host without saying so in their description and README.
- Obfuscated code, binaries that do not match the source, tracking,
  advertising, cryptocurrency mining.
- Names or descriptions that impersonate Ferrocord, Discord or another
  plugin, or misleading text (the app strips control and bidi characters
  and caps text, but reviewers check it too).
- Plugins that bundle Discord's or other companies' assets without the right
  to do so.

Removal: an entry whose release disappears, whose checksum stops matching,
or that turns out to break these rules is removed. Report problems in an
issue.
