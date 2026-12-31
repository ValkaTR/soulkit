#!/usr/bin/env bash
# Wakes a character in the Resonite world that is open now.
#   ./start.sh                 who is named in config.json ("character"), with the usual mind
#   ./start.sh --who NAME      somebody else from characters/
#   ./start.sh --as host       a creature in the world you have open, under your own account
#   ./start.sh --as own        a user of Resonite with an account of their own, signed in on this computer
#   ./start.sh --mind claude   start with another mind
#   ./start.sh --console       stay in the terminal, even if a world is open
# Without Resonite she lives in the terminal and you type to her there. F3 brings her into the world when it is ready, and out of it again.
# "Спокойной ночи" (good night) in the world, or /sleep here: she writes her diary and sleeps until you press on her for three seconds, or Enter here.
# Stop: Ctrl+C here, or «Выключить» under «Метрики» on her panel. She writes her diary first.
cd "$(dirname "$(readlink -f "$0")")" || exit 1

# For plain lines: NO_COLOR=1 ./start.sh
# With "caretaker": true in config.json caretaker.py wakes her again, in the terminal, if her program breaks
exec .venv/bin/python -u caretaker.py "$@"
