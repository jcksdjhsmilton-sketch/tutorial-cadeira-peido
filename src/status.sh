#!/bin/bash
# uso: status.sh arquivo...  (grava no branch 'status')
set -e
tmp=$(mktemp -d); cp "$@" "$tmp/"
git config user.name bot; git config user.email bot@users.noreply.github.com
for i in 1 2 3; do
  git reset -q --hard; git clean -qfd
  if git fetch -q origin status; then git checkout -q -B status FETCH_HEAD; else git checkout -q --orphan status; git rm -rfq .; fi
  cp "$tmp"/* .
  for f in "$tmp"/*; do git add "$(basename "$f")"; done
  git commit -qm status || exit 0
  git push -q origin HEAD:status && exit 0
done
exit 1
