# Environment reference (Phase 0b)

Lookup tables for the environment phase. Never write versions from memory: every "current" or "latest" value comes from a lookup at run time.

## Contents

1. Where versions are declared
2. Finding the target version
3. Machine: Docker and version managers
4. Stateful services
5. Docker and Compose notes
6. Compatibility pre-check

## 1. Where versions are declared

Every place in a row must move together. Grep for the old version string across the repo to catch the rest (README, docs, scripts).

| Runtime / tool | Declaration points |
|---|---|
| Node.js | `.nvmrc`, `.node-version`, `package.json` `engines.node` and `volta`, `.tool-versions`, `mise.toml`, `.prototools`, Dockerfile `FROM node:` / `ARG NODE_VERSION`, devcontainer, CI `node-version`, deploy configs (`vercel.json`, `netlify.toml` `NODE_VERSION`, Lambda `runtime`), `@types/node` major, `@tsconfig/node*` base |
| pnpm / yarn / npm | `package.json` `packageManager` (corepack), `engines.pnpm`, CI `pnpm/action-setup` `version`, Dockerfile `corepack prepare` |
| Bun / Deno | `package.json` `packageManager`, `.bun-version`, `deno.json`, Dockerfile `FROM oven/bun:` / `denoland/deno:`, CI setup actions |
| Python | `.python-version`, `pyproject.toml` `requires-python`, classifiers, `[tool.ruff] target-version`, `[tool.mypy] python_version`, pyright `pythonVersion`, `runtime.txt`, `Pipfile` `python_version`, Dockerfile `FROM python:`, CI `python-version` |
| Go | `go.mod` `go` and `toolchain` directives, `go.work`, Dockerfile `FROM golang:`, CI `go-version` / `go-version-file` |
| Rust | `rust-toolchain.toml`, `Cargo.toml` `rust-version` (MSRV), Dockerfile `FROM rust:`, CI toolchain |
| Java / Kotlin | Gradle `toolchain { languageVersion }`, `sourceCompatibility`, Maven `maven.compiler.release`, `.java-version`, `.sdkmanrc`, Gradle/Maven wrapper (`gradle-wrapper.properties`, `.mvn/wrapper/maven-wrapper.properties`), Dockerfile `FROM eclipse-temurin:`, CI `java-version` |
| .NET | `global.json` SDK, `<TargetFramework>` in `*.csproj` / `Directory.Build.props`, Dockerfile `mcr.microsoft.com/dotnet/*`, CI `dotnet-version` |
| PHP | `composer.json` `require.php` and `config.platform.php`, Dockerfile `FROM php:`, CI `php-version` |
| Ruby | `.ruby-version`, `Gemfile` `ruby`, Dockerfile `FROM ruby:`, CI `ruby-version` |
| Services | `compose*.y*ml` / `docker-compose*.y*ml` `image:`, CI `services:` images, Testcontainers images in test code (`new PostgreSqlContainer("postgres:..")`), Helm/k8s manifests, `.env.example` (e.g. `POSTGRES_VERSION`) |
| CI actions | `uses: owner/action@vN` in `.github/workflows/*`, GitLab `image:`, `.circleci/config.yml` images and orbs |

## 2. Finding the target version

**Release lines and support dates:** `https://endoflife.date/api/<product>.json`. Each entry has `cycle`, `lts` (date or false), `eol`, `latest`. Slugs: `nodejs`, `python`, `go`, `rust`, `eclipse-temurin`, `dotnet`, `php`, `ruby`, `bun`, `deno`, `pnpm`, `gradle`, `postgresql`, `mysql`, `mariadb`, `mongodb`, `redis`, `valkey`, `elasticsearch`, `opensearch`, `rabbitmq`, `apache-kafka`. For other products search the site; if it has none, use the official release page.

**Image tags:** Docker Hub official images: `https://hub.docker.com/v2/repositories/library/<image>/tags?page_size=100&name=<prefix>`; other namespaces: `.../repositories/<namespace>/<image>/tags`. For other registries (ghcr.io, quay.io, mcr.microsoft.com) use `docker buildx imagetools inspect <image>:<tag>` or the registry's tag list. Confirm that the exact tag you plan to write exists, including the variant suffix.

**Default target policy** (the user can override per component):

| Kind | Default target |
|---|---|
| Same release line (patch/minor) | Always the latest in that line |
| Node.js | Newest line in Active LTS (`lts` date in the past, not EOL). Never an odd/non-LTS line unless asked |
| Python | Newest stable line that **every** dependency supports (wheels published, `requires-python` of deps). Often one line behind the newest |
| Java, .NET | Newest LTS |
| Go | Newest stable (only the two newest lines are supported) |
| Rust | `stable` channel for apps; MSRV of a published library is a policy decision, ask |
| PHP, Ruby | Newest line in active support that the framework (Laravel, Symfony, Rails) supports |
| Databases and services | See section 4. Never above what production runs |
| CI actions | Newest major of each action; read its release notes for breaking input changes |

Hard limits that override the table: the production platform's supported runtimes (Vercel, Netlify, Lambda, Cloud Run base images, managed databases such as RDS, Cloud SQL, Neon, Supabase), and whether the framework supports the target (Next.js, Django, Rails, Spring Boot, Laravel document supported runtimes).

**Published libraries:** raising the minimum runtime is a breaking change for consumers. Ask, and prefer adding the new version to the CI matrix over replacing the old one.

## 3. Machine: Docker and version managers

**Docker:**

| Check | Command | Meaning |
|---|---|---|
| CLI installed | `docker --version` | missing → cannot verify containers |
| Compose v2 | `docker compose version` | the plugin, use this form |
| Compose v1 | `docker-compose --version` | legacy, EOL; report it, use v2 if present |
| Daemon running | `docker info` (non-zero exit = not running) | ask the user to start Docker Desktop / the service |
| Podman | `podman --version`, `podman compose version` | use if the project targets Podman (`Containerfile`) |

**Runtime version managers.** Detect which one the user has before switching anything. Use the one the repo's version file belongs to (`.nvmrc` → nvm/fnm, `.tool-versions` → asdf/mise, `volta` in `package.json` → Volta, `.prototools` → proto).

| Runtime | Managers (check with `--version`) | Switch / install |
|---|---|---|
| Node.js | fnm, nvm (Unix), nvm-windows (`nvm version`), Volta, mise, asdf, proto | `fnm install && fnm use`, `nvm install <v> && nvm use <v>`, `volta pin node@<v>`, `mise use node@<v>` |
| pnpm / yarn | corepack | `corepack use pnpm@<v>` (updates `packageManager`). Newer Node lines may stop bundling corepack: check `corepack --version` after a Node switch; if it is missing, install it (`npm i -g corepack`) or use the manager's own installer, and update Dockerfiles that call `corepack enable` |
| Python | uv, pyenv / pyenv-win, mise, asdf, `py` launcher (Windows) | `uv python install <v> && uv python pin <v>`, `pyenv install <v>` |
| Go | none needed from 1.21 on: `GOTOOLCHAIN` downloads the `toolchain` from `go.mod` | `go get go@<v> toolchain@go<v>` |
| Rust | rustup | `rustup toolchain install <v>`; `rust-toolchain.toml` is picked up automatically |
| Java | SDKMAN, mise, asdf, jabba; Gradle toolchains auto-provision | `sdk install java <id>` |
| .NET | side-by-side SDKs, `dotnet --list-sdks` | install SDK; `global.json` selects it |
| Ruby | rbenv, rvm, chruby, mise, asdf | `rbenv install <v>` |

No manager found → do not install the runtime system-wide on your own. Report the target and let the user install it, or ask for consent first.

**After a runtime switch, rebuild what was built for the old one:** `node_modules` with native addons (reinstall with the project's manager, or `pnpm rebuild` / `npm rebuild`), Python virtualenvs (`uv sync` recreates the venv for a new `.python-version`; poetry: `poetry env use <v>`), Rust/Go build caches are fine.

## 4. Stateful services

A container image bump on a service that keeps data on a volume is a **data upgrade**, not a tag change.

| Service | Within a major | Major upgrade |
|---|---|---|
| PostgreSQL | Safe: data directory is compatible, just pull and restart | Data directory incompatible; the new server refuses to start on the old volume. Run `pg_dumpall` against the old server while it still runs (the docs prefer the **newer** version's client, e.g. `docker run --rm postgres:<new> pg_dumpall -h <old-host> …`; the old container's own `pg_dumpall` is the simple fallback), start the new major on a **new** volume, restore. Or `pg_upgrade` (needs both binaries). **Official image from 18 on:** `PGDATA` is `/var/lib/postgresql/<major>/docker` and the `VOLUME` is `/var/lib/postgresql`; mounts at `/var/lib/postgresql/data` must move, or the data lands in an anonymous volume. Read the image README for the target major |
| MySQL | Safe within an LTS series | In-place upgrade supported only to the next series; read the upgrade notes. Skipping series is not supported |
| MariaDB | Safe | Usually in place; run `mariadb-upgrade` (official image: `MARIADB_AUTO_UPGRADE=1`) |
| MongoDB | Safe | One major at a time, and `featureCompatibilityVersion` must be raised between steps |
| Redis / Valkey | Usually safe | Newer versions read older RDB/AOF; downgrade is not possible. Check the licence change when moving between Redis and Valkey (a decision for the user) |
| Elasticsearch / OpenSearch | Safe | One major at a time; indices created two majors back must be reindexed first |
| RabbitMQ | Safe | Feature flags must be enabled before the next major; follow the upgrade path |

Rules for every stateful service:

- **Match production.** Dev, CI and test containers should run the same major as production. If production is managed (RDS, Cloud SQL, Neon, Supabase, Atlas), ask which version it runs. Don't move dev past it.
- **Never delete data without explicit consent.** `docker compose down -v`, `docker volume rm` and recreating a bind-mounted data directory are destructive. Before a major upgrade: take a dump from the old server while it runs, store it outside the volume, tell the user where it is.
- **Read the image's own docs for the target tag**, not only the server's release notes: data paths, `VOLUME`, env vars and entrypoint behaviour change between image majors.
- **Ask how to carry the data over** when the data is not trivially recreatable: dump and restore, `pg_upgrade`, or start empty and rerun migrations and seeds (fine for throwaway dev data, the user decides).
- **Extension images follow the server major:** `postgis/postgis:<pg>-<postgis>`, `pgvector/pgvector:pg<N>`, `timescale/timescaledb:*-pg<N>`. Confirm the image for the target major exists before choosing the target.
- **Clients must support the target:** ORM/driver support matrix (Prisma, TypeORM, SQLAlchemy/psycopg, Hibernate), and `pg_dump`/`mysqldump` used in scripts or backups must be at least the server version.
- **Test images too:** Testcontainers and CI `services:` must use the same version as compose.

## 5. Docker and Compose notes

- Keep the tag style the project uses: major only (`postgres:17`), major.minor (`17.4`), variant (`-alpine`, `-slim`, `-bookworm`), digest pin (`@sha256:` → update the digest along with the tag, via `docker buildx imagetools inspect`). Do not switch `alpine` ↔ `debian` on your own: musl vs glibc breaks native modules and wheels.
- When the base distro changes with the new tag (e.g. a new Debian codename), check `apt-get install` package names and versions in the Dockerfile.
- Multi-stage Dockerfiles: update every stage that uses the runtime; build and runtime stage must agree.
- The top-level `version:` key in compose files is obsolete and Compose v2 warns about it. Propose removing it; it is a separate cleanup, not part of a version bump.
- Validate without running: `docker compose config -q`. Build: `docker compose build` or `docker build .`. Run: `docker compose up -d`, then `docker compose ps` for health status and `docker compose logs <service>` for startup errors.
- `latest` tags: report them as unpinned; propose pinning to the current major, but ask, since some teams rely on it.

## 6. Compatibility pre-check

Run it against the versions **resolved in the lockfile**, before changing anything. Read-only: no install, no lockfile write. Report each finding as: package · locked version · why it doesn't support the target (source) · first supporting version or "none".

**What absence of a signal means:** most `engines` / `requires-python` ranges are lower bounds only, so "no upper bound" is not proof of support. Count it as a pass and rely on the native-addon and framework checks plus Phase 0b verification for the rest.

| Ecosystem | Check | How |
|---|---|---|
| Node: declared support | `engines.node` of every package vs the target | pnpm lockfile has `engines: {node: '…'}` per package; npm `package-lock.json` has `"engines"` per package; yarn/bun: read `node_modules/<pkg>/package.json`. Evaluate each range against the target (e.g. `npx semver -r "<range>" <target>`) and flag only the ranges it fails |
| Node: native addons | Prebuilt binaries for the new Node ABI / N-API, or a working build | Candidates: npm `"hasInstallScript": true` in `package-lock.json`; pnpm (lockfile v9 no longer marks them): `onlyBuiltDependencies` in `package.json` / `pnpm-workspace.yaml`, `pnpm ignored-builds`; any `node_modules/**/binding.gyp`. For each, check release notes or prebuild assets for the target. N-API addons usually survive a Node major; NAN/V8-API addons usually need a new version |
| Node: first supporting version | Newer versions and their `engines` | `npm view <pkg> engines --json`, `npm view <pkg>@"<range>" engines --json` |
| Python | Resolution with wheels for the target | `uv pip compile pyproject.toml --python-version <target> --only-binary :all: -o <scratch-file>` (or the requirements file); never write over the project's files. Each failure names a package without a wheel or whose `requires-python` excludes the target. Add `--python-platform` for the Docker/CI platform when it differs from the machine. Without uv: PyPI pages (wheel tags `cp<NN>`, `Requires-Python`) |
| Python: tools | Type checker, linter, test runner, compiled extensions | mypy/pyright/ruff release notes; Cython / pybind11 / Rust (PyO3) extensions need wheels built for the new version |
| Java / Kotlin | Build tool and framework support | Gradle ↔ Java compatibility matrix (Gradle docs), Kotlin ↔ JDK, Spring Boot supported Java, Lombok / Mockito / ByteBuddy (bytecode-level libraries break first on new JDKs) |
| .NET | Target framework | Every package must ship an asset for the new TFM or a compatible lower one; check on nuget.org (Frameworks tab) |
| PHP / Ruby | Declared support | `composer why-not php <target>`; Ruby: `required_ruby_version` of each gem in `Gemfile.lock` (rubygems.org page or `gem specification <gem> -r required_ruby_version`) |
| Go / Rust | Usually nothing to check | Newer Go toolchains build older modules; newer stable Rust builds older crates. Watch for new `go vet` / clippy lints failing CI |
| Frameworks | Official supported-runtime list | Next.js, Nuxt, Angular, NestJS, Django, Rails, Laravel, Spring Boot publish supported Node/Python/Java/PHP versions |
| Databases | Clients and extensions support the target | ORM/driver support matrix (Prisma, TypeORM, Drizzle, SQLAlchemy/psycopg, Hibernate, Doctrine), extension images for the target major (PostGIS, pgvector, TimescaleDB), dump tools used in scripts |
| Docker | Image variant still exists | Same variant (`-alpine3.x`, `-slim`, `-bookworm`) for the target tag; native modules and wheels for that libc and architecture |

Decision per finding:

- **Supporting version exists** → required bump, applied with the runtime in Phase 0b. If it is a major, research it as in Phase 2/3 first.
- **No supporting version** (abandoned, fix unreleased) → the target is blocked. Offer the highest target that works, a replacement library as a separate decision, or waiting. Never force it.
- **Unclear** (no declared range, no release notes) → a risk: name it in the question and cover it in Phase 0b verification with a test that exercises the package.
