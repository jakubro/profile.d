# profile.d development tasks

set allow-duplicate-variables
set allow-duplicate-recipes

NAME := "profile.d"
TESTS := "tests/test-install.sh tests/test-prompt-hooks.sh"
IMAGES := "fedora ubuntu"

import 'harness/node.just'
import 'harness/shell.just'

# Run the install test in a container per distribution image; needs docker
test-images *ARGS:
    #!/usr/bin/env bash
    set -euo pipefail

    for image in {{ if ARGS == "" { IMAGES } else { ARGS } }}; do
        tests/test.sh "$image"
    done

# Build the documentation site
[group('site')]
[working-directory('site')]
site:
    npm ci
    npm run build 2>&1 | {{ WARNINGS }}

# Serve docs/ with live reload
[group('site')]
[working-directory('site')]
preview HOST="127.0.0.1" PORT="4321":
    npm ci
    npm run dev -- --host {{ HOST }} --port {{ PORT }}
