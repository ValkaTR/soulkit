#!/usr/bin/env bash
# Checks whether the engine is in order: all tests, a few at a time. Nobody is woken or disturbed, and the character may stay awake meanwhile.
#   ./test.sh                  everything, about a minute or two
#   ./test.sh player notebook  only these: tests/test_player.py and tests/test_notebook.py
# They run in a copy without characters, memories and recordings, which is deleted afterwards, and play with a character of their own.
here=$(dirname "$(readlink -f "$0")"); cd "$here" || exit 1
[[ -x .venv/bin/python ]] || { echo "There is no .venv here yet: run ./setup.sh first."; exit 1; }
[[ $1 == -* ]] && { sed -n '2,5s/^# \?//p' "$0"; exit 1; }
those=()
for n in "$@"; do n=${n##*/}; n=${n#test_}; n=${n%.py}; [[ -f tests/test_$n.py ]] || { echo "There is no tests/test_$n.py"; exit 1; }; those+=("test_$n"); done
[[ $# -gt 0 ]] || for f in tests/test_*.py; do f=${f##*/}; those+=("${f%.py}"); done

copy=$(mktemp -d -t soulkit_test_XXXXXX) || exit 1
trap 'rm -rf "$copy"' EXIT; trap 'echo; kill $(jobs -p) 2>/dev/null; exit 130' INT TERM
mkdir "$copy/engine" "$copy/tmp" "$copy/out"
# the program itself, without what is large or somebody's own
find . -mindepth 1 \( -path ./characters -o -path ./qwen4 -o -path ./computer -o -path ./work -o -name __pycache__ -o -type d -name '.?*' \) -prune -o \( -type l -o -type f -size -4M \) ! -name '*.log' ! -name .lock -print0 | tar -c --null -T - | tar -x -C "$copy/engine" || exit 1
for c in characters/shoroh_*; do  # of the characters only the two that came with the program, and of them only what test_setup reads
  [[ -d $c ]] && mkdir -p "$copy/engine/$c" && cp "$c/soul.md" "$c/character.json" "$copy/engine/$c/" 2>/dev/null
done
mkdir -p "$copy/engine/voice"
ln -s "$here/.venv" "$copy/engine/.venv"; [[ -d voice/.venv ]] && ln -s "$here/voice/.venv" "$copy/engine/voice/.venv"
cd "$copy/engine" || exit 1
export copy TMPDIR=$copy/tmp

one() {
  local py=.venv/bin/python; [[ $1 == test_flatten ]] && py=voice/.venv/bin/python  # the one with Pillow
  if timeout 120 $py -B "tests/$1.py" > "$copy/out/$1" 2>&1; then echo "ok $1"; else echo "no $1"; fi
}
export -f one
n=0; fell=(); all=${#those[@]}; start=$SECONDS; many=$(( ($(nproc) * 3 + 3) / 4 ))
while read -r how t; do
  n=$((n + 1)); [[ $how == ok ]] || fell+=("$t")
  if [[ -t 1 ]]; then printf '\r\033[K%d of %d  %s' "$n" "$all" "$t"; fi
done < <(printf '%s\n' "${those[@]}" | xargs -P "$many" -I{} bash -c 'one {}')
[[ -t 1 ]] && printf '\r\033[K'

bad=()
for t in "${fell[@]}"; do  # some lose patience while the computer is busy: once more, alone
  [[ $(one "$t") == ok* ]] || { bad+=("$t"); echo "✗ $t"; tail -n 8 "$copy/out/$t" | sed 's/^/    /'; }
done
took=$((SECONDS - start))
[[ $n == "$all" ]] || { echo "Only $n of $all tests came to an end."; exit 1; }
if [[ ${#bad[@]} -gt 0 ]]; then echo "${#bad[@]} of $all tests failed, $took s."; exit 1; fi
echo "✓ All $all tests passed, $took s."
