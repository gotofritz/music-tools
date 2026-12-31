#!/usr/bin/env bash
# Installs what the checks need on the runner, before `make qa`: ffmpeg, which pydub
# runs for anything that is not a wav, and which the tests render audio with. The
# runner's Ubuntu mirror has been very slow, so a download that stops is retried.
set -euo pipefail

apt=(sudo apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30)
"${apt[@]}" update
"${apt[@]}" install -y ffmpeg
