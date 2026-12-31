#!/usr/bin/env bash
# Downloads the models a character needs and puts each into its folder. All come from huggingface.co.
#   tools/get_models.sh                  mind, voice and ears: what the usual set-up needs, 20 GB
#   tools/get_models.sh voice ears       only these. Any of:
#     mind         Qwen3.8 27B with its eyes, 16.5 GB; is put into Ollama as "soulkit-eyes". Needs about 17 GB of video memory
#     small-mind   Qwen3.5 9B, 6.6 GB, through Ollama as "soulkit-small". Needs about 6 GB of video memory
#     voice        Qwen3-TTS 0.6B, 2.5 GB
#     ears         GigaAM v4, 0.5 GB: Russian and English
#     big-voice    Qwen3-TTS 1.7B, 4.5 GB: a larger voice to choose
#     whisper      Whisper turbo, 1.6 GB: ears for about a hundred languages; needs "ears", too
#     sounds       AST, 0.3 GB: recognises the sounds that people give the character
# Qwen4 has a script of its own: tools/get_qwen4.sh
# For Linux. It can be stopped with Ctrl+C at any time and started again: it goes on where it was, and what is there and whole is not loaded again.
# Every file is compared with the checksum its makers publish. No password is needed.
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/download.sh"
home=$(dirname "$(dirname "$(readlink -f "$0")")")
[[ $(uname -s) == Linux ]] || stop "This script is for Linux. For anything else see SETUP.md."
for p in curl sha256sum; do command -v "$p" >/dev/null || stop "The program $p is missing."; done
(( $# )) || set -- voice ears mind
for part; do
  case $part in
    voice | ears | mind | small-mind | big-voice | whisper | sounds) ;;
    -h | --help) sed -n '2,/^set /{/^#/s/^# \{0,1\}//p}' "$0"; exit ;;
    *) stop "I do not know \"$part\". There are: mind, small-mind, voice, ears, big-voice, whisper, sounds" ;;
  esac
  case $part in mind | small-mind)
    command -v ollama >/dev/null || stop "\"$part\" needs Ollama: install it from https://ollama.com and start this script again."
    ollama list >/dev/null 2>&1 || stop "Ollama is installed but does not answer. Start it (ollama serve) and then this script again." ;;
  esac
done

from() { # REPOSITORY REVISION FOLDER, and on standard input lines of: CHECKSUM:SIZE FILE
  local sum name
  while read -r sum name; do get "https://huggingface.co/$1/resolve/$2/$name" "$home/$3/$name" "$sum"; done
}

voice() { # FOLDER REPOSITORY REVISION, checksums of the two files that differ
  from "$2" "$3" "voice/models/$1" <<END
$4 config.json
f1b90b4513f3b34c62851049e2492d7b4c5940daf1276f89c82b8ef04127f3aa:245 generation_config.json
599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3:1671839 merges.txt
efdde1022ea9d76928bf7a9cd53139138f5ba2e466e837f08f6105ab1af1c119:127 preprocessor_config.json
ee65bb901c876664ab8707c487157aa1a6ee57c65969b28fb5ec9dc211e68167:2336 speech_tokenizer/config.json
6bc26d64eb5024b4d1dab5a52371958b429256d6c9d59787f1f5294a54e0cebd:76 speech_tokenizer/configuration.json
fcb3805e597e786d4067706e602f6688524640f8d3396790e2e09b5942fcbdfb:234 speech_tokenizer/preprocessor_config.json
836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258:682293092 speech_tokenizer/model.safetensors
dc3c31c3bdaedd5016382bb3cbe07323026775ad51f5a4fb564505992ae4a670:7344 tokenizer_config.json
ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910:2776833 vocab.json
$5 model.safetensors
END
}

for part; do
  echo "== $part"
  case $part in
    voice) voice 0.6B-Base Qwen/Qwen3-TTS-12Hz-0.6B-Base 5d83992436eae1d760afd27aff78a71d676296fc \
      2e714c787c8edb98b05432685cddb634add2de4d4e645f653d68251ef72ba011:4494 180b3b10eb1c9f1b4db7806d5475bae3071c0243c299d49926bab1da3b6946f6:1829344272 ;;
    big-voice) voice 1.7B-Base Qwen/Qwen3-TTS-12Hz-1.7B-Base fd4b254389122332181a7c3db7f27e918eec64e3 \
      b4f01752d15a488abde3e1ab44723ae4f4b9e68a4037257b098b3737893cc1f9:4494 38fc7fc51c5e776e840414b6fd443962e9411b9654888fd7913e4da643cb857c:3857413744 ;;
    ears) from ai-sage/GigaAM-v4 9fe3ebf50c9e0cce5eed60d546938632238b6a96 hearing/models/gigaam-v4-rnnt <<END ;;
d02ed0afc408cb4ed5eb34b233096ad8c3db8b6751cd9385276a6725dbf92925:1061 LICENSE
05bc09964ee47e29c1e926ef01d70978e3d686d102f1ca0324067bead88682ca:2826 config.json
f547bcb38e071694ef1ddb25d9d40c86b4ab88cd0b16ab9fd52f27dd52c48e39:14686 e2e_tokenizer.model
dc0b2b56e98c55dddcce2ec6400ea8df3958883a700c153a869577bcf4f52db8:177771 modeling_gigaam.py
dcbe2598d1b374065091832970593a06065d498a43fbb1787de73e180d0556bc:15374 raw_tokenizer.model
a2668614c2e0f8385115b6676c10c4cc02eb105bec4b4982582c56838c4b1141:767 vad_config.json
fd8dfeba717992416d7f76689977c4ae9e9cc99737c1853ed625355b9f2bf692:5378188 vad.safetensors
2c38690c38edbd9dfc2190f1a2dacdcfbea2a692078457fc145a6034c031840a:486276070 model.safetensors
END
    whisper) from openai/whisper-large-v3-turbo 41f01f3fe87f28c78e2fbf8b568835947dd65ed9 hearing/models/whisper-turbo <<END
3c51f66c4c21f9e126970078f11ae77a78c74aee8df606ee9daba86e467108e0:34648 added_tokens.json
c5b526b3e3cd64cd8940dabb45e8ba726629e22d8ed389c29b552f9140daf04a:1256 config.json
cce11bfe3aaa6ae9e072ea2637caaec8795e68d9b67e655a5af16ee509681a4c:3772 generation_config.json
2df2990a395e35e8dfbc7511e08c12d56018d8d04691e0133e5d63b21e154dc6:493869 merges.txt
bf1c507dc8724ca9cf9903640dacfb69dae2f00edee4f21ceba106a7392f26dd:52666 normalizer.json
7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711:340 preprocessor_config.json
baea4ea09372eb4fca86b4e4346139fd73cb807d5087e9de0948e971739c3e74:2186 special_tokens_map.json
297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd:2710337 tokenizer.json
844b642c73a91359722f47b35705f7174686df33d252695d8572cf9ac03a6389:282843 tokenizer_config.json
e2aa043ef015641d363d8288e7c241c85e36a5c761fb303598e0710233344387:1036558 vocab.json
542566a422ae4f3fd23f1ba11add198fca01bbf82e66e6a2857b3f608b1eb9d1:1617824864 model.safetensors
END
      [[ -f $home/hearing/models/gigaam-v4-rnnt/vad.safetensors ]] || echo "Whisper finds speech with a part of GigaAM: run also  tools/get_models.sh ears" ;;
    sounds) from MIT/ast-finetuned-audioset-10-10-0.4593 f826b80d28226b62986cc218e5cec390b1096902 sounds/models/ast-audioset <<END ;;
a93d525511d77e8ecc933d09674b85099815bbbb417c228a4edd655e252fb9ff:26763 config.json
8d04ba5a9c6fca5d39d0de2b1fd05ecf79deb589fbba279728bbebac39934231:297 preprocessor_config.json
ae0c1e2ad4e1381d851fa9bf298ba13ebc9c5a914cdee2dbe427a6583869924d:346404948 model.safetensors
END
    mind)
      from mradermacher/Qwen3.8-27B-Heretic-Uncensored-BF16-GGUF 0a960bc9900078db68779f4920619b29d17dff61 eyes_model \
        <<<"8c4365f463aa857e15f4360d78ace2c6e6cf007b141484021f9eb94e053ee61d:927607552 Qwen3.8-27B-Heretic-Uncensored-BF16.mmproj-f16.gguf"
      from mradermacher/Qwen3.8-27B-Heretic-Uncensored-BF16-i1-GGUF dc151437549a4ee9b33bb02327abac75b278a02b mind_model \
        <<<"1752d14095fd2e58572f4c2c4c57c500c6a89e793a9bf61ac289dd5963a6b85b:15586315936 Qwen3.8-27B-Heretic-Uncensored-BF16.i1-Q4_K_S.gguf"
      echo "putting it into Ollama, which keeps a copy of its own (another 16.5 GB)"
      "$home/tools/make_mind.sh" ;;
    small-mind) ollama create soulkit-small -f "$home/own_account/Modelfile" ;;
  esac
done
echo
echo "Done. F4 › Модели, or /model in the console, shows what is there."
