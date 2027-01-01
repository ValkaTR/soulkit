#!/usr/bin/env bash
# Sets everything up, or looks whether all is well and brings what is missing. It asks first and works afterwards; it may be stopped and started again at any time.
#   ./setup.sh             questions, then everything: Python packages, models, the mod for Resonite, a check at the end
#   ./setup.sh --check     only looks and says what is missing; changes nothing
#   ./setup.sh --yes       no questions: keeps what is set already and takes what is recommended for the rest
# Everything lies in this folder, except: what you allow it to install in the system (it shows the command first), Ollama's models, and the mods in the folder of Resonite.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
. tools/download.sh
[[ ! -e .made_by_release ]] || stop "This folder is the template of the release. Make a copy with git clone and start setup.sh there."
[[ -d own_account ]] || stop "This is not a copy of SoulKITx: its characters are set up by hand."
[[ $(uname -sm) == "Linux x86_64" ]] || stop "This script is for Linux on x86-64. For anything else see SETUP.md."
for a; do [[ $a =~ ^(--check|--yes)$ ]] || { sed -n '2,6s/^# \{0,1\}//p' "$0"; [[ $a == -h || $a == --help ]] && exit; exit 1; }; done
for p in curl sha256sum tar; do command -v "$p" >/dev/null || stop "The program $p is missing."; done
python=3.14 v=0.14.0
works() { [[ $("$1/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null) == "$2" ]]; }

if [[ " $* " == *" --check "* ]]; then
  works .venv $python || stop "Nothing is set up yet: .venv is missing. Start ./setup.sh"
else
  export UV_PYTHON_INSTALL_DIR=$PWD/.tools/python
  if [[ $(.tools/uv --version 2>/dev/null) != "uv $v"* ]]; then  # uv brings Python and its packages, without touching the system
    get "https://github.com/astral-sh/uv/releases/download/$v/uv-x86_64-unknown-linux-musl.tar.gz" "$PWD/.tools/uv.tar.gz" faea6f7a44be208b108a0356a889cad02491e558920276c8622cf8c9d2caca08:19079478
    tar xzf .tools/uv.tar.gz -C .tools --strip-components=1
    rm .tools/uv.tar.gz
  fi
  works .venv $python || .tools/uv venv -q --clear --seed --python $python .venv
  .tools/uv pip install -q --python .venv/bin/python -r requirements.txt
fi
exec .venv/bin/python -B tools/setup.py "$@"
