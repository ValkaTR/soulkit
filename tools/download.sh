# What get_models.sh and get_qwen4.sh have in common: loads a file, goes on where it was, compares it with the checksum its makers publish. Not to be started by itself.
stop() { echo "$*" >&2; exit 1; }

whole() { [[ -f $1 && $(stat -c %s "$1") == "$3" ]] && echo "$2  $1" | sha256sum --status -c -; }

get() { # URL FILE CHECKSUM:SIZE
  mkdir -p "$(dirname "$2")"
  local file=$2 sum=${3%:*} size=${3#*:} part=$2.part have=0 free
  if [[ -f $file ]]; then
    echo "checking $(basename "$file")..."
    whole "$file" "$sum" "$size" && { echo "  is there already"; return; }
    echo "  is not the file its makers publish; it is kept as $(basename "$file").old"
    mv "$file" "$file.old"
  fi
  [[ -f $part ]] && have=$(stat -c %s "$part")
  (( have <= size )) || { rm "$part"; have=0; }
  free=$(df --output=avail -B1 "$(dirname "$file")" | tail -1)
  (( free > size - have + 2000000000 )) || stop "Not enough room on the disk: $(basename "$file") needs $(( (size - have) / 1000000000 + 2 )) GB, $(( free / 1000000000 )) GB are free."
  echo "loading $(basename "$file")$( (( size < 1000000 )) || echo ", $(( size / 1000000 )) MB")"
  (( have == size )) || curl -fL --progress-bar --retry 5 --retry-delay 5 -C - -o "$part" "$1" || stop "The download broke off. Start this script again, it goes on from there."
  whole "$part" "$sum" "$size" || { rm "$part"; stop "The checksum of $(basename "$file") is wrong, so it was thrown away. Start this script again."; }
  mv "$part" "$file"
}
