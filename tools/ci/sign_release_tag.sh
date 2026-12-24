#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Makes a signed, annotated release tag on the checked-out commit, and checks it (tag-release.yml, docs/releasing.md).
#
#   GPG_KEY=... GPG_PASS=... tools/ci/sign_release_tag.sh v1.2.0
#
# GPG_KEY is the armoured secret key and GPG_PASS its passphrase. It does not push the tag. It stops, and leaves no tag, when
# the tag is not signed by the key in docs/signing-key.asc: people check a release against that key.

set -euo pipefail

tag="${1:?usage: sign_release_tag.sh <tag>}"
: "${GPG_KEY:?the secret REPO_GPG_PRIVATE_KEY is missing}"
: "${GPG_PASS:?the secret REPO_GPG_PASSPHRASE is missing}"
root="$(git rev-parse --show-toplevel)"
public_key="$root/docs/signing-key.asc"

work="$(mktemp -d)"
cleanup() {
  GNUPGHOME="$work/sign" gpgconf --kill gpg-agent 2>/dev/null || true
  rm -rf "$work"
}
trap cleanup EXIT
mkdir -m 700 "$work/sign" "$work/verify"

wanted="$(gpg --batch --show-keys --with-colons "$public_key" 2>/dev/null | awk -F: '/^fpr:/ {print $10; exit}')"
export GNUPGHOME="$work/sign"
printf '%s' "$GPG_KEY" | gpg --batch --quiet --import
found="$(gpg --batch --list-secret-keys --with-colons | awk -F: '/^fpr:/ {print $10; exit}')"
if [ -z "$wanted" ] || [ "$found" != "$wanted" ]; then
  echo "::error::the secret key is ${found:-missing}, but docs/signing-key.asc is ${wanted:-missing}"
  exit 1
fi

# git has no option for a passphrase, so it signs through a small program that gives gpg the passphrase from a file.
(umask 077 && printf '%s' "$GPG_PASS" > "$work/pass")
unset GPG_KEY GPG_PASS
cat > "$work/gpg-sign" <<EOF
#!/usr/bin/env bash
exec gpg --batch --pinentry-mode loopback --passphrase-file "$work/pass" "\$@"
EOF
chmod 700 "$work/gpg-sign"

# The tagger is the name and address on the key.
uid="$(gpg --batch --list-secret-keys --with-colons | awk -F: '/^uid:/ {print $10; exit}')"
GIT_COMMITTER_NAME="${uid% <*}"
GIT_COMMITTER_EMAIL="${uid##*<}"
GIT_COMMITTER_EMAIL="${GIT_COMMITTER_EMAIL%>}"
export GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL
git -c gpg.format=openpgp -c gpg.program="$work/gpg-sign" tag --sign --local-user "$wanted" --message "$tag" "$tag"

# Checked with the public key alone, as a person who downloads the release does.
export GNUPGHOME="$work/verify"
gpg --batch --quiet --import "$public_key"
status="$(git -c gpg.format=openpgp -c gpg.program=gpg verify-tag --raw "$tag" 2>&1 || true)"
if ! grep -q "^\[GNUPG:\] VALIDSIG .*$wanted" <<< "$status"; then
  git tag --delete "$tag"
  echo "::error::the signature of $tag does not verify against docs/signing-key.asc"
  exit 1
fi
echo "$tag is signed by $wanted on $(git rev-parse "$tag^{commit}")"
