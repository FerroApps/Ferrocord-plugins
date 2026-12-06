<!-- One plugin per pull request. See CONTRIBUTING.md. -->

**Plugin:** <!-- name, id -->
**Kind:** <!-- new plugin / update / removal -->
**Source repository:** <!-- https://github.com/... -->

### Checklist

- [ ] I added (or updated / removed) the entry in `index.json`, sorted by name.
- [ ] I added (or updated / removed) the matching line in the README's plugin list.
- [ ] The source repository is public, holds the plugin's source and states its licence (`license` in the entry).
- [ ] `download_url` is a `.ferroplug` asset on that repository's GitHub Releases.
- [ ] `sha256` and `size` are those of that exact file (`sha256sum`, `stat -c %s`).
- [ ] `id`, `name`, `version`, `author`, `description`, `api_version`, `permissions` and `network_hosts` match the `plugin.toml` inside the package.
- [ ] Updates: the version number is new (the old release asset was not replaced).
- [ ] The plugin's README explains what it reads, stores and sends to each network host (and why).
- [ ] The wasm is built from the published source, not obfuscated.
- [ ] It does not automate the account (no messages, reactions or actions without an explicit user action each time).

### Permissions

<!-- Why the plugin needs each permission and network host. -->
