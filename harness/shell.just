# Shell development recipes: the shell flavour's steps, which the standard recipes of common.just run.
# The repository's justfile sets NAME, TESTS, allow-duplicate-variables and allow-duplicate-recipes.
# It imports this file; a variable or a recipe it defines replaces the one here.
# Shell files are the tracked ones named *.sh or *.bash or opening with a shell shebang, outside harness/,
# under PATHS where it is set.

import 'common.just'

TESTS := ""
SHELL_TEST_MINUTES := "5"
SHELL_TEST_MEMORY_MB := "4096"
SHELL_TEST_PROCESS_MB := "8192"

SHELLCHECK := "uvx -q --from shellcheck-py==" + PIN_SHELLCHECK_PY + " shellcheck -x --rcfile " + source_directory() / "shellcheckrc"
SHFMT := "uvx -q --from shfmt-py==" + PIN_SHFMT_PY + " shfmt -ln bash -i 2 -ci -bn"
FIND_SHELL := '''
files=()
while IFS= read -r -d '' file; do
    [ -f "$file" ] || continue
    case $file in harness/*) continue ;; esac
    first=
    IFS= read -r first <"$file" 2>/dev/null || true
    if [[ $file == *.sh || $file == *.bash || $first =~ ^'#!'.*(^|[/\ ])(ba|da|k)?sh([[:space:]]|$) ]]; then
        files+=("$file")
    fi
done < <(git ls-files -z --cached --others --exclude-standard -- "${paths[@]}")
'''

# Fetch the pinned shellcheck and shfmt
install-shell:
    {{ SHELLCHECK }} --version 2>&1 | {{ WARNINGS }}
    {{ SHFMT }} --version 2>&1 | {{ WARNINGS }}

# Run the test scripts of TESTS, or the ones named in ARGS, each under a time and memory cap
[positional-arguments]
test-shell *ARGS:
    #!/usr/bin/env bash
    set -euo pipefail

    scripts=({{ TESTS }})
    [ "$#" -eq 0 ] || scripts=("$@")
    status=0

    for script in "${scripts[@]}"; do
        echo "==> $script"
        nice -n 19 {{ RUN_CAPPED }} {{ SHELL_TEST_MINUTES }} {{ SHELL_TEST_MEMORY_MB }} {{ SHELL_TEST_PROCESS_MB }} -- bash "$script" 2>&1 || status=1
    done

    exit "$status"

# Shellcheck and shfmt over the repository's shell files; run from the repository root
lint-shell:
    #!/usr/bin/env bash
    set -euo pipefail
    paths=({{ PATHS }})
    {{ FIND_SHELL }}
    [ "${#files[@]}" -gt 0 ] || { echo "no shell files"; exit 1; }
    {
        echo "==> shellcheck"
        {{ SHELLCHECK }} "${files[@]}"
        echo "==> shfmt"
        {{ SHFMT }} -d "${files[@]}"
    } 2>&1 | {{ WARNINGS }}

# Format the shell files with shfmt
fix-shell:
    #!/usr/bin/env bash
    set -euo pipefail
    paths=({{ PATHS }})
    {{ FIND_SHELL }}
    {{ SHFMT }} -w "${files[@]}"

# Run the tests of TESTS, which have no coverage
[positional-arguments]
test-cov-shell *ARGS:
    just test-shell "$@"
