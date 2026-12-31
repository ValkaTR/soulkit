#!/usr/bin/env bash
# Downloads all that Qwen4 needs (about 34 GB) into the folder qwen4/: llama.cpp, which runs it, and the model itself with its eyes and a small repair for its Russian.
#   tools/get_qwen4.sh           to the folder of this project
#   tools/get_qwen4.sh FOLDER    to another one; then set QWEN4_HOME to it
# For Linux with an NVIDIA card. It can be stopped with Ctrl+C at any time and started again: it goes on where it was, and what is there and whole is not loaded again.
# Every file is compared with the checksum its makers publish. Nothing is installed in the system, no password is needed.
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/download.sh"
home=$(dirname "$(dirname "$(readlink -f "$0")")")
to=$(realpath -m "${1:-$home/qwen4}")
[[ $(uname -sm) == "Linux x86_64" ]] || stop "This script is for Linux on x86-64. For anything else see SETUP.md."
for p in curl sha256sum tar; do command -v "$p" >/dev/null || stop "The program $p is missing."; done
mkdir -p "$to/model" "$to/llama"

b=b13841
cuda=$(nvidia-smi 2>/dev/null | grep -oE 'CUDA[^:]*Version: *[0-9]+' | grep -oE '[0-9]+$' || true)  # the newest one that the driver knows
[[ $cuda ]] || echo "nvidia-smi does not answer: without the NVIDIA driver the model will not run on the graphics card."
if (( ${cuda:-13} >= 13 )); then
  cuda=13.5 engine=45a1b9172eecb1e40660df3e4d7ea38bca08d3e220af0a9db66ad27672630667:228798258 libs=5ac61698cae50815c3296a459721e833dc381da31bcce891849f784352451173:444080286
else
  cuda=12.8 engine=091ba09c4ad688acb08ee99be3050dae6200521bb52f4119e2064d82176b189d:245014636 libs=730eb339aadb7e2da06be99a08c4c3f778fcd4e13e0fc48de6c653921b792cf1:594379619
fi
llama=https://github.com/ggml-org/llama.cpp/releases/download/$b
qwen=https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/e1bd2361e113c6445bcacb4f1f9c8b99e46a2dda
repair=https://huggingface.co/0xHgageface/Qwen4-35B-A3B-Russian-Fix-LoRA/resolve/289a2b35907041f16ecad96db824991f54ffd7ed

unpack() { # NAME FOLDER CHECKSUM:SIZE
  [[ -f $to/llama/$2/.whole ]] && { echo "$2 is there already"; return; }
  get "$llama/$1.tar.gz" "$to/llama/$1.tar.gz" "$3"
  tar xzf "$to/llama/$1.tar.gz" -C "$to/llama"
  touch "$to/llama/$2/.whole"
  rm "$to/llama/$1.tar.gz"
}

unpack "llama-$b-bin-ubuntu-cuda-$cuda-x64" "llama-$b" "$engine"
unpack "cudart-llama-$b-bin-ubuntu-cuda-$cuda-x64" "cudart-llama-$b-bin-ubuntu-cuda-$cuda-x64" "$libs"
get "$repair/qwen4-35b-a3b-ru-fix.gguf" "$to/model/ru-fix.gguf" d8d2c8702883a8502660d10b7a076bda4415c3e3a5a9b906ea432ddceae9d62a:501216
get "$qwen/mmproj-F16.gguf" "$to/model/mmproj-F16.gguf" 3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6:899283200
get "$qwen/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf" "$to/model/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf" 9ac1d6d207656af457571f7acd06896f0af1a71c40cd14ea1c99d2c1d2bd1832:20516282464
get "$qwen/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" "$to/model/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" 419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4:11520258240

LD_LIBRARY_PATH=$to/llama/llama-$b:$to/llama/cudart-llama-$b-bin-ubuntu-cuda-$cuda-x64 "$to/llama/llama-$b/llama-server" --version >/dev/null 2>&1 || stop "All files are there, but llama.cpp does not start on this system."
echo
echo "Done: $to. Now wake your character and choose Qwen4: F4 › Модели, or type /model qwen4"
[[ $to == "$home/qwen4" ]] || echo "Before that:  export QWEN4_HOME=$to"
