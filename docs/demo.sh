#!/usr/bin/env bash
# Script behind docs/demo.gif. Recorded with:
#   asciinema rec --cols 100 --rows 30 -c docs/demo.sh demo.cast
#   agg --theme monokai --font-size 16 --idle-time-limit 2 demo.cast docs/demo.gif
# Needs Ollama running with nomic-embed-text and llama3.2:3b. Run from the repo root.
set -euo pipefail
export CITEWISE_CHROMA_DIR="${TMPDIR:-/tmp}/citewise-demo-db" PATH="$PWD/.venv/bin:$PATH"
rm -rf "$CITEWISE_CHROMA_DIR"
type_cmd() { printf '\033[1;32m$\033[0m '; for ((i=0;i<${#1};i++)); do printf '%s' "${1:i:1}"; sleep 0.03; done; echo; sleep 0.4; }
type_cmd 'citewise ingest eval/corpus'
citewise ingest eval/corpus
sleep 1.2
type_cmd 'citewise query -k 2 "How do I keep database files when a container is deleted?"'
citewise query -k 2 "How do I keep database files when a container is deleted?"
sleep 2
type_cmd 'citewise query "Who won the 2011 Cricket World Cup final?"'
citewise query "Who won the 2011 Cricket World Cup final?"
sleep 3
rm -rf "$CITEWISE_CHROMA_DIR"
