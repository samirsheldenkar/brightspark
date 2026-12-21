#!/bin/sh
set -eu

if [ "$(id -u)" = "0" ]; then
  mkdir -p /data
  if chown -R app:app /data 2>/dev/null; then
    exec setpriv --reuid=app --regid=app --init-groups "$@"
  fi
  # Some bind-mount filesystems (e.g. macOS Colima virtiofs) forbid chown; drop to
  # the mount owner's non-root UID/GID instead so /data remains writable without root.
  owner_uid="$(stat -c '%u' /data)"
  owner_gid="$(stat -c '%g' /data)"
  if [ "$owner_uid" != "0" ]; then
    exec setpriv --reuid="$owner_uid" --regid="$owner_gid" --clear-groups "$@"
  fi
fi

exec "$@"
