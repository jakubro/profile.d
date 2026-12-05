#!/bin/bash
# Runs inside a distribution container: installs prerequisites, then runs the tests.

log_header() {

  local yellow="\e[93m"
  local endcolor="\e[0m"

  echo -ne "$yellow"
  echo "###########################################################################################"
  echo "###########################################################################################"
  echo "##"
  echo "## ${*}"
  echo "##"
  echo "###########################################################################################"
  echo "###########################################################################################"
  echo -ne "$endcolor"

}

script_dir=$(dirname "$(realpath "$0")") || exit 1
root_dir=$(realpath "$script_dir"/../..) || exit 1

cd ~ || exit 1

log_header "Installing prerequisites"

if command -v dnf &>/dev/null; then

  dnf install -y gettext || exit 1

elif command -v apt &>/dev/null; then

  export DEBIAN_FRONTEND=noninteractive
  export TZ=Etc/UTC

  apt update -y || exit 1
  apt install -y gettext || exit 1

else

  echo "Unsupported Linux distro"
  exit 1

fi

log_header "Testing install script functions"

"$script_dir"/test-install.sh || exit 1

log_header "Testing prompt hook registration"

"$script_dir"/test-prompt-hooks.sh || exit 1

log_header "Testing installation"

PLUGIN_SOURCE="$root_dir"/plugins envsubst <"$script_dir"/.profiledrc >~/.profiledrc || exit 1

install_errors=$(mktemp) || exit 1

set -o pipefail
{ /bin/bash "$root_dir"/src/bin/install 2>&1 1>&3 | tee "$install_errors" >&2; } 3>&1 || exit 1
set +o pipefail

log_header "Testing that every listed plugin installed"

# A failed plugin still leaves its link and the installer exits 0: check the directory and stderr.
not_installed=$(
  PROFILE_D_DEFINE_ONLY=1 \. "$root_dir"/src/bin/install || exit 1
  \. ~/.profiledrc || exit 1

  for entry in "${PLUGINS[@]}"; do
    name=$(plugin_name "$entry") || name=$entry
    if [ ! -d ~/.profile.d/plugins/"$name" ] || grep -qF -- "$entry" "$install_errors"; then
      echo "$name"
    fi
  done
) || exit 1

if [ -n "$not_installed" ]; then
  echo "Plugins that did not install:" >&2
  echo "$not_installed" >&2
  exit 1
fi

log_header "Testing update"

# The install above ran from the checkout; this one runs the installed copy, which resolves to
# itself. Nothing below would notice the tree being deleted, so assert it survived.
/bin/bash ~/.profile.d/lib/bin/install || exit 1
[ -r ~/.profile.d/lib/src/include ] || exit 1

log_header "Testing loading"

set -o allexport
\. ~/.bashrc || exit 1
set +o allexport

log_header "Testing mise"

mkdir -p ~/project || exit 1
cat >~/project/mise.toml <<'TOML' || exit 1
[env]
PROFILE_D_TEST = "hello world"

[tools]
node = "24"
TOML

mise trust ~/project/mise.toml || exit 1
(cd ~/project && mise install) || exit 1

[ "$(bash -lc 'cd ~/project && printenv PROFILE_D_TEST')" = "hello world" ] || exit 1
[[ "$(bash -lc 'cd ~/project && node --version')" == v24.* ]] || exit 1
