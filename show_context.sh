#!/usr/bin/env bash
# Shows everything the mind of a character reads before it answers: who it is, where it is, what it remembers, its tools, and your words at the very end.
#   ./show_context.sh                  as it has just woken up, and you say "hello"
#   ./show_context.sh "how are you"    the same for your words, then a line of ####, and then it really thinks and answers: thoughts, tools, what they gave, the answer
#   ./show_context.sh --no-answer "…"  your words, but only the context: some bring memories or tools along
#   ./show_context.sh --from host      you speak as the host, and not as somebody unknown at the console
#   ./show_context.sh --who NAME       somebody else from characters/
#   ./show_context.sh --now            together with the talk that is not in the diary yet
#   ./show_context.sh > context.txt    into a file. It holds private memories: think before you show it around
# No memory changes: it is a copy that answers. It also works while the character is awake.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
exec .venv/bin/python -B context.py "$@"
