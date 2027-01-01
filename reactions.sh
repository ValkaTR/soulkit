#!/usr/bin/env bash
# How the host took the answers of a character: corrected, puzzled, praised, went on... From the logs on this computer; changes nothing.
#   ./reactions.sh                       the table and the latest examples
#   ./reactions.sh corrected --most 20   only the corrections, twenty of them
#   ./reactions.sh --days 7              only the last week
#   ./reactions.sh --who NAME            somebody else from characters/
#   ./reactions.sh --save FILE           everything into a file, one line for each answer. It holds private talks
cd "$(dirname "$(readlink -f "$0")")" || exit 1
exec .venv/bin/python -B reactions.py "$@"
