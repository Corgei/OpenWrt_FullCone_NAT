#!/bin/sh
set -eu

repo=Corgei/OpenWrt_FullCone_NAT
state=/tmp/ow-firmware-update
image=openwrt-x86-64-generic-ext4-combined.img.gz
installed_file=/etc/ow-firmware-release

report() {
    printf '%s\n' "$*"
    logger -t ow-firmware-update "$*"
}

fail() {
    report "$*" >&2
    exit 1
}

valid_tag() {
    printf '%s\n' "$1" | grep -Eq '^owrt-[0-9]+\.[0-9]+\.[0-9]+-[0-9a-f]{12}-[0-9a-f]{8}$'
}

fetch() {
    wget -q -T 60 -O "$2" "$1"
}

[ "$(id -u)" = 0 ] || fail 'Run the updater as root.'
if [ "$(uname -m)" != x86_64 ] || [ -d /sys/firmware/efi ]; then
    fail 'This updater requires an x86/64 BIOS installation.'
fi
installed=${1:-}
if [ -s "$installed_file" ]; then
    installed=$(cat "$installed_file")
fi
valid_tag "$installed" || fail 'Supply the installed release tag for images without a release marker.'

umask 077
mkdir -p "$state"
# The path is fixed and newline-free. OpenWrt's minimal BusyBox can omit stat.
# shellcheck disable=SC2012
directory_permissions=$(LC_ALL=C ls -ldn "$state" | awk '{print $1 ":" $3}')
if [ "$directory_permissions" != drwx------:0 ]; then
    fail "Unsafe staging directory $state."
fi
mkdir "$state/lock" 2>/dev/null || fail "Another check is running or $state/lock is stale."
trap 'rm -rf "$state/lock"' EXIT
trap 'exit 1' HUP INT TERM
work=$state/lock
fetch "https://api.github.com/repos/$repo/releases/latest" "$work/release.json" ||
    fail 'Could not query the latest regular GitHub release.'
latest=$(jsonfilter -i "$work/release.json" -e '@.tag_name')
valid_tag "$latest" || fail 'GitHub returned an invalid firmware tag.'
if [ "$latest" = "$installed" ]; then
    report "OW already runs $installed."
    exit 0
fi
if [ -s "$state/$latest/$image" ]; then
    report "$latest is already verified and staged at $state/$latest/$image."
    exit 0
fi

base=https://github.com/$repo/releases/download/$latest
fetch "$base/sha256sums" "$work/sha256sums" || fail "Could not download checksums for $latest."
awk -v image="$image" '
    $2 == image && length($1) == 64 && $1 ~ /^[[:xdigit:]]+$/ {
        print $1 "  " image
        matches++
    }
    END { if (matches != 1) exit 1 }
' "$work/sha256sums" > "$work/image.sha256" || fail "No unique checksum for $image."
fetch "$base/$image" "$work/$image" || fail "Could not download $latest."
(cd "$work" && sha256sum -c image.sha256) || fail "Checksum failed for $latest."
sysupgrade -T "$work/$image" || fail "OpenWrt rejected $latest."

# Publish the candidate only after both checks pass. Keep it until the next candidate is ready.
mkdir "$work/ready"
mv "$work/$image" "$work/ready/"
mv "$work/ready" "$state/$latest"
for candidate in "$state"/owrt-*; do
    if [ -d "$candidate" ] && [ "$candidate" != "$state/$latest" ]; then
        rm -rf "$candidate"
    fi
done
report "$latest is verified and staged at $state/$latest/$image."
