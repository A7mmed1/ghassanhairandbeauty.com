#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for page in index.php home.html pricing.html gallery.html services.html contact.html contact.php js/contact.js; do
  test -s "site/$page" || { echo "Missing $page"; exit 1; }
done
test -z "$(find site -type l -print -quit)"
test -z "$(find site -name '.*' -print -quit)"

while IFS= read -r -d '' f; do php -l "$f"; done < <(find site -name '*.php' -print0)
grep -q 'contact.php' site/contact.html
if grep -rIlE 'AIza[A-Za-z0-9_-]{35}|BEGIN (OPENSSH |RSA |EC )?PRIVATE KEY' site; then exit 1; fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/old"
ln -s old "$work/current"
cp -r site "$work/candidate"
test "$(grep -o '__GHASSAN_MAPS_KEY__' site/contact.html | wc -l)" -eq 1
sed -i 's/__GHASSAN_MAPS_KEY__/test-only/' "$work/candidate/contact.html"
switch() {
  ln -s "$1" "$work/next"
  mv -Tf "$work/next" "$work/current"
}
switch candidate
test -s "$work/current/index.php"
grep -q 'test-only' "$work/current/contact.html"
switch old
test "$(readlink "$work/current")" = old
echo 'Staging and rollback rehearsal passed'
