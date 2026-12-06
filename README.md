# Ferrocord plugins

The community plugin catalog of [Ferrocord](https://github.com/FerroApps/Ferrocord).
Ferrocord reads [`index.json`](index.json) from this repository when you open
**User Settings → Plugins → Browse** (never at startup), shows every plugin
with its permissions, and installs the one you pick after checking its
SHA-256. A new plugin is always installed **turned off**: nothing runs until
you turn it on and accept its permissions.

> Plugins are third-party code. Ferrocord sandboxes them (WebAssembly, no
> files, no token, no raw Discord access) and limits each one to the
> permissions you grant, but only install plugins you trust. Plugins that
> automate your account (selfbots) break Discord's Terms of Service and are
> not accepted here.

## Plugins

<!-- One line per index.json entry, sorted by name; CI checks that both lists match. -->
| Plugin | Id | What it does | Permissions |
|---|---|---|---|
| [Calculator & Converter](https://github.com/Dasemu/ferrocord-plugin-calc) | `calc` | /calc for math and percentages, /conv for unit conversion. Inserts the answer into the message box. | composer |
| [ClearURLs](https://github.com/Dasemu/ferrocord-plugin-clearurls) | `clearurls` | Strips tracking parameters (utm_*, fbclid, gclid, si, Amazon ref/tag, ...) from links in the messages you send. Pure and offline. | transform_outgoing |
| [EditHistory](https://github.com/Dasemu/ferrocord-plugin-edithistory) | `edithistory` | Shows what a message said before it was edited. Never records deletions. | decorations, read_messages, storage |
| [FixEmbeds](https://github.com/Dasemu/ferrocord-plugin-fixembeds) | `fixembeds` | Rewrites X/Twitter, Instagram, TikTok, Reddit, Bluesky and Pixiv links to embed-fixing mirrors before you send them. | clipboard, transform_outgoing |
| [PronounDB](https://github.com/Dasemu/ferrocord-plugin-pronoundb) | `pronoundb` | Shows people's pronouns from PronounDB under their messages. | decorations, network, read_messages, storage |
| [Timezones](https://github.com/Dasemu/ferrocord-plugin-timezones) | `timezones` | Remember where people live and see their local time next to their messages. | composer, decorations, read_messages, storage |
| [Translate](https://github.com/Dasemu/ferrocord-plugin-translate) | `translate` | Translates messages with a LibreTranslate-compatible server: message menu action and /tr. | clipboard, composer, decorations, network, storage |

## How it works

- Each plugin lives in **its author's own repository** and is published as a
  `.ferroplug` file on that repository's GitHub Releases.
- This repository only holds `index.json`: one entry per plugin, with the
  download URL and the **SHA-256** of the release file. Ferrocord refuses a
  download whose checksum or size does not match.
- Every pull request is checked by [`validate.yml`](.github/workflows/validate.yml):
  the [JSON schema](schema/index.schema.json), unique ids and names, the
  download answering, its size and SHA-256, the `plugin.toml` inside matching
  the entry, and the module instantiating under Ferrocord's ABI.

## Add or update a plugin

Every addition, update or removal is a **pull request**; maintainers review
it and decide whether it joins the official list. Ferrocord only shows what
is merged on `main` (it fetches `index.json` from `main`).

1. Write the plugin: see [docs/creating-a-plugin.md](docs/creating-a-plugin.md).
2. Publish `<id>-<version>.ferroplug` on your repository's GitHub Releases.
3. Fork this repository, add your entry to `index.json` **and** a line to
   the list above, and open a pull request (one plugin per PR). Get the
   file's `sha256` and `size` with:

   ```sh
   curl -LO https://github.com/YOU/ferrocord-plugin-ID/releases/download/v1.0.0/ID-1.0.0.ferroplug
   sha256sum ID-1.0.0.ferroplug     # -> "sha256"
   stat -c %s ID-1.0.0.ferroplug    # -> "size"
   ```

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the entry format and the review
rules. Check locally with `pip install jsonschema wasmtime && python3 scripts/validate.py index.json`.

## Format

`index.json` is `{"schema": 1, "plugins": [...]}`. Each entry mirrors the
plugin's `plugin.toml` (`id`, `name`, `version`, `author`, `description`,
`api_version`, `permissions`, `network_hosts`) and adds catalog-only fields:
`homepage` (source repository), `license`, `icon_url`, `min_app_version`
(optional), `download_url`, `sha256` and `size`. Ferrocord ignores fields it
does not know; this repository's schema does not, so typos are caught in
review. See Ferrocord's [docs/plugins.md](https://github.com/FerroApps/Ferrocord/blob/development/docs/plugins.md)
§1.

## Licence

The catalog (`index.json`, schema, scripts) is MIT. Each plugin has its own
licence, linked from its repository.
