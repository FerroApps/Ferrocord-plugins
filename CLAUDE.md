# Ferrocord plugin catalog

The official list of Ferrocord community plugins. Ferrocord fetches `index.json` from `main`.

## Commands
- Install: `bash .github/scripts/ci.sh install`
- Quick checks (before commit): `bash .github/scripts/ci.sh quick`
- Full CI (same as the `ci` job): `bash .github/scripts/ci.sh full`

## Structure
- `index.json`: the catalog; `README.md` must list the same ids.
- `schema/`, `scripts/validate.py`: entry schema and validator (downloads each package).
- `docs/`: guide for plugin authors.

## Git workflow
- Forge: GitHub. Remote name: `origin`.
- Branches: `feat/*` and `fix/*` from `development`, PR into `development`; `hotfix/*` from `main`, PR into `main`; release = PR `development` → `main`, merge commit only.
- Community contributions are the exception: forks open PRs against `main` (see `CONTRIBUTING.md`).
- `main` and `development` are protected: no direct commits, no force push, no deletion; required check: `ci`.
- Versions are bumped only by `.github/workflows/version.yml`; files with the version: see `.github/version-files`.
- No packages.
- Hooks in `.claude/` block commits when quick CI fails or the branch name is wrong, block pushes to protected branches and run full CI before finishing. In cloud sessions they also install dependencies at start and require the branch to be pushed at the end.
- Cloud sessions: reachable (GitHub).
