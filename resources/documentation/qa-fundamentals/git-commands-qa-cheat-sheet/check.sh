#!/usr/bin/env bash
# check.sh — the bisect check. Copy it into the fixture repo as an untracked
# file so it survives the checkouts bisect performs. Exit codes follow the
# git-bisect convention: 0 means good, 1 means bad.
bash tests/run.sh >/dev/null 2>&1
