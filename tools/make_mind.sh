#!/usr/bin/env bash
# Puts Soul's mind into Ollama from the files in this project: the language model (mind_model/) and its eyes (eyes_model/).
#   tools/make_mind.sh           makes "soulkit-eyes", the model named in config.json
#   tools/make_mind.sh NAME      makes it under another name
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
sha256sum -c mind_model/SHA256SUMS
cd mind_model
ollama create "${1:-soulkit-eyes}" -f Modelfile
