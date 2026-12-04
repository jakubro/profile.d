# mise

Installs and activates [mise](https://mise.jdx.dev/), which installs tool versions per project from a `mise.toml` file and sets environment variables as you change directory. It supersedes [direnv](direnv.md), [nvm](nvm.md) and [pyenv](pyenv.md).

## Enable it

```bash
PLUGINS=(
  https://github.com/jakubro/profile.d-mise
)
```

```bash
profile.d-install
\. ~/.bashrc
```

## What it does

**At install time**, when a `mise` found on `PATH` is not `~/.local/bin/mise` — a package manager's copy — it prints `Using mise from <path>` and installs nothing, since a second copy in `~/.local/bin` would shadow the first. Otherwise it pipes `https://mise.run` into `sh`, mise's own installer, which puts mise at `~/.local/bin/mise` and keeps a newer copy already there. A failed download fails the plugin's install.

**In every shell**, provided `mise` is on `PATH`, it evaluates `mise activate bash`. `~/.local/bin` is already on `PATH` by then: profile.d's own `init` hook prepends it before any plugin's `init` hook runs. The hook runs at the `init` stage and is not restricted to interactive shells, so activation also applies after a `cd` inside `bash -lc 'cd project && node --version'`. Where mise is not installed, the hook does nothing at all.

## Using it

```console
$ mise use node@24              # pins node 24 for this directory, in mise.toml
$ mise install                  # installs what mise.toml pins
$ mise trust                    # trusts the mise.toml in this directory
$ mise --version
2026.11.2 linux-x64 (2026-11-05)
```

A `mise.toml` also sets environment variables, which apply while you are inside its directory:

```toml
[env]
DATABASE_URL = "postgres://localhost/dev"

[tools]
node = "24"
```

A `mise.toml` takes effect only once it is trusted. An untrusted one prints a warning and sets nothing until `mise trust` runs in its directory.

## Requirements

`curl`, for the installer this plugin pipes into `sh`, unless mise comes from a package manager.
