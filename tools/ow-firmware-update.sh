#!/bin/sh
set -e
# OpenWrt's jshn helpers use unset variables during JSON initialization.

repo=Corgei/OpenWrt_FullCone_NAT
state=/tmp/ow-firmware-update
image=openwrt-x86-64-generic-ext4-combined.img.gz
installed_file=/etc/ow-firmware-release
legacy_file=/etc/ow-firmware-local-release
installed_name_file=/etc/ow-firmware-name
installed_name=
latest=
latest_name=
last_check=
result=

report() {
    printf '%s\n' "$*"
    logger -t ow-firmware-update "$*"
}

write_status() {
    json_init
    json_add_string latest "$latest"
    json_add_string latest_name "$latest_name"
    json_add_string installed_tag "$installed"
    json_add_string installed_name "$installed_name"
    json_add_string last_check "$last_check"
    json_add_string result "$1"
    json_add_string message "$2"
    json_dump > "$work/status.json"
    mv "$work/status.json" "$state/status.json"
}

fail() {
    if [ "$result" = checking ]; then
        write_status error "$*"
    fi
    report "$*" >&2
    exit 1
}

valid_tag() {
    printf '%s\n' "$1" | grep -Eq '^owrt-[0-9]+\.[0-9]+\.[0-9]+-[0-9a-f]{12}-[0-9a-f]{8}$'
}

fetch() {
    wget -q -t 1 -T 60 -O "$2" "$1"
}

get_installed() {
    if [ -s "$installed_file" ]; then
        cat "$installed_file"
    elif [ -s "$legacy_file" ]; then
        cat "$legacy_file"
    else
        printf '%s\n' "$1"
    fi
}

get_installed_name() (
    if [ -s "$installed_name_file" ]; then
        if IFS= read -r name_tag && IFS= read -r name &&
            [ "$name_tag" = "$installed" ]; then
            printf '%s\n' "$name"
        fi < "$installed_name_file"
    fi
)

safe_state() (
    # The path is fixed and newline-free. OpenWrt's minimal BusyBox can omit stat.
    # shellcheck disable=SC2012
    permissions=$(LC_ALL=C ls -ldn "$state" | awk '{print $1 ":" $3}')
    [ "$permissions" = drwx------:0 ]
)

read_status() {
    if [ -s "$state/status.json" ]; then
        jsonfilter -i "$state/status.json" -e "@.$1"
    fi
}

show_status() (
    tag=$(read_status latest)
    latest_title=$(read_status latest_name) || latest_title=
    installed_tag=$(read_status installed_tag) || installed_tag=
    installed_title=$(read_status installed_name) || installed_title=
    if [ "$installed_tag" != "$installed" ]; then
        installed_title=
    fi
    if [ -z "$installed_title" ]; then
        installed_title=$(get_installed_name)
    fi
    checked=$(read_status last_check)
    outcome=$(read_status result)
    message=$(read_status message)
    busy=0
    [ ! -d "$state/lock" ] || busy=1
    if [ "$outcome" = staged ]; then
        if ! valid_tag "$tag" || [ "$tag" = "$installed" ] || [ ! -s "$state/$tag/$image" ]; then
            outcome=
            message='Check for updates again to stage the image.'
        fi
    fi

    json_init
    json_add_string installed "$installed"
    json_add_string installed_name "$installed_title"
    json_add_string latest "$tag"
    json_add_string latest_name "$latest_title"
    json_add_string last_check "$checked"
    json_add_string result "$outcome"
    json_add_string message "$message"
    json_add_boolean busy "$busy"
    json_dump
)

verified_candidate() {
    [ -f "$1/image.sha256" ] && [ -s "$1/$image" ] &&
        (cd "$1" && sha256sum -c image.sha256 >/dev/null 2>&1)
}

flash_candidate() {
    latest=$(read_status latest)
    last_check=$(read_status last_check)
    if ! valid_tag "$1" || [ "$1" != "$latest" ] ||
        [ "$latest" = "$installed" ] || [ "$(read_status result)" != staged ]; then
        fail 'The requested release is not staged. Check for updates again.'
    fi

    candidate=$state/$latest
    if ! verified_candidate "$candidate" || ! /sbin/sysupgrade -T "$candidate/$image"; then
        fail 'Firmware verification failed. Check for updates again.'
    fi

    write_status flashing 'Starting firmware upgrade with current settings.'
    (
        trap 'rm -rf "$work"' EXIT
        if ! /sbin/sysupgrade -k "$candidate/$image" > "$state/flash.log" 2>&1; then
            write_status error 'Sysupgrade failed. See System Log for details.'
            logger -t ow-firmware-update "$(tail -n 12 "$state/flash.log")"
        fi
    ) </dev/null >/dev/null 2>&1 &
    # The upgrade process owns the lock until failure or reboot.
    trap - EXIT
}

# shellcheck source=/dev/null
. /usr/share/libubox/jshn.sh

action=check
case "${1:-}" in
    --status|--flash) action=$1; shift ;;
esac
if [ "$action" = check ]; then
    installed=$(get_installed "${1:-}")
else
    installed=$(get_installed '')
fi
if [ "$action" = --status ]; then
    if [ -e "$state" ] && ! safe_state; then
        fail 'The staging directory is unsafe.'
    fi
    show_status
    exit 0
fi

[ "$(id -u)" = 0 ] || fail 'Run the updater as root.'
if [ "$(uname -m)" != x86_64 ] || [ -d /sys/firmware/efi ]; then
    fail 'This updater requires an x86/64 BIOS installation.'
fi
valid_tag "$installed" || fail 'Supply the installed release tag for images without a release marker.'

umask 077
mkdir -p "$state"
safe_state || fail "Unsafe staging directory $state."
mkdir "$state/lock" 2>/dev/null || fail "Another check is running or $state/lock is stale."
trap 'rm -rf "$state/lock"' EXIT
trap 'exit 1' HUP INT TERM
work=$state/lock
if [ "$action" = --flash ]; then
    flash_candidate "${1:-}"
    exit 0
fi

result=checking
last_check=$(date +%s)
fetch "https://api.github.com/repos/$repo/releases/latest" "$work/release.json" ||
    fail 'Could not query the latest regular GitHub release.'
latest=$(jsonfilter -i "$work/release.json" -e '@.tag_name')
valid_tag "$latest" || fail 'GitHub returned an invalid firmware tag.'
latest_name=$(jsonfilter -i "$work/release.json" -e '@.name') || latest_name=
if [ "$latest" = "$installed" ]; then
    installed_name=$latest_name
    write_status current 'OW is running the latest promoted release.'
    report "OW already runs $installed."
    exit 0
fi
# Compare the actual release creation times so a prerelease already installed
# on OW is never offered an older promoted build.
fetch "https://api.github.com/repos/$repo/releases/tags/$installed" "$work/installed.json" ||
    fail 'Could not establish the order of the installed and promoted releases.'
installed_name=$(jsonfilter -i "$work/installed.json" -e '@.name') || installed_name=
installed_date=$(jsonfilter -i "$work/installed.json" -e '@.created_at')
latest_date=$(jsonfilter -i "$work/release.json" -e '@.created_at')
if [ -z "$installed_date" ] || [ -z "$latest_date" ]; then
    fail 'GitHub did not provide both release dates.'
fi
if ! awk -v installed="$installed_date" -v latest_date="$latest_date" 'BEGIN {exit !(latest_date > installed)}'; then
    write_status current 'OW is already running a build as new as the promoted release.'
    report "OW already runs a build as new as $latest."
    exit 0
fi

if verified_candidate "$state/$latest"; then
    write_status staged 'The verified firmware image is ready to flash.'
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
mv "$work/$image" "$work/image.sha256" "$work/ready/"
rm -rf "${state:?}/${latest:?}"
mv "$work/ready" "$state/$latest"
for candidate in "$state"/owrt-*; do
    if [ -d "$candidate" ] && [ "$candidate" != "$state/$latest" ]; then
        rm -rf "$candidate"
    fi
done
write_status staged 'The verified firmware image is ready to flash.'
report "$latest is verified and staged at $state/$latest/$image."
