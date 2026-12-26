import os
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / 'tools/ow-firmware-update.sh').read_text(encoding='utf-8')
BASH = os.environ.get('FULLCONE_TEST_BASH') or shutil.which('bash')
SHOW_STATUS = 'show_status() (' + TEXT.split('show_status() (', 1)[1].split('\nverified_candidate()', 1)[0]
CHECK_TITLES = TEXT.split('result=checking\n', 1)[1].split('\nif verified_candidate ', 1)[0]
EMBEDDED_TITLE = 'get_installed_name() (' + TEXT.split('get_installed_name() (', 1)[1].split('\nsafe_state()', 1)[0]
WRITE_STATUS = 'write_status() {' + TEXT.split('write_status() {', 1)[1].split('\nfail()', 1)[0]


@unittest.skipUnless(BASH, 'Bash is required')
class FirmwareTitleTests(unittest.TestCase):
    def run_shell(self, script, **env):
        result = subprocess.run([BASH, '-c', script], env={**os.environ, **env},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_status_uses_cached_title_only_for_matching_installed_tag(self):
        harness = r'''
installed=installed-tag
state=/unused
image=image
read_status() {
    if [ "${MISSING_FIELDS:-0}" = 1 ]; then
        case "$1" in latest_name|installed_tag|installed_name) return 1 ;; esac
    fi
    case "$1" in
        latest) echo latest-tag ;;
        latest_name) echo "Latest release" ;;
        installed_tag) echo "$CACHED_TAG" ;;
        installed_name) echo "Cached installed" ;;
        result) echo current ;;
    esac
}
get_installed_name() { echo "Embedded installed"; }
json_init() { :; }
json_add_string() { printf '%s=%s\n' "$1" "$2"; }
json_add_boolean() { :; }
json_dump() { :; }
''' + SHOW_STATUS + '\nshow_status\n'
        matching = self.run_shell(harness, CACHED_TAG='installed-tag')
        stale = self.run_shell(harness, CACHED_TAG='older-tag')
        legacy = self.run_shell(harness, CACHED_TAG='', MISSING_FIELDS='1')
        self.assertIn('installed_name=Cached installed\n', matching)
        self.assertIn('installed_name=Embedded installed\n', stale)
        self.assertIn('latest_name=Latest release\n', matching)
        self.assertIn('latest=latest-tag\n', matching)
        self.assertIn('installed_name=Embedded installed\n', legacy)
        self.assertIn('latest=latest-tag\n', legacy)

    def test_check_reads_titles_for_same_and_different_tags(self):
        harness = r'''
set -e
work=/unused
installed=installed-tag
installed_name=
latest=
latest_name=
fetch() { :; }
valid_tag() { return 0; }
jsonfilter() {
    case "$*" in
        *release.json*tag_name*) echo "$LATEST_TAG" ;;
        *release.json*name*) echo "Latest title" ;;
        *installed.json*name*) echo "Installed title" ;;
        *installed.json*created_at*) echo 2026-02-01 ;;
        *release.json*created_at*) echo 2026-01-01 ;;
    esac
}
write_status() { printf 'installed=%s\nlatest=%s\ntag=%s\n' "$installed_name" "$latest_name" "$latest"; }
report() { :; }
''' + CHECK_TITLES
        same = self.run_shell(harness, LATEST_TAG='installed-tag')
        different = self.run_shell(harness, LATEST_TAG='other-tag')
        self.assertIn('installed=Latest title\n', same)
        self.assertIn('latest=Latest title\n', same)
        self.assertIn('installed=Installed title\n', different)
        self.assertIn('latest=Latest title\n', different)
        self.assertIn('tag=other-tag\n', different)

    def test_embedded_title_requires_matching_tag(self):
        harness = r'''
set -e
installed_name_file=$(mktemp)
trap 'rm -f "$installed_name_file"' EXIT
printf 'original-tag\nOriginal title\n' > "$installed_name_file"
installed="$INSTALLED_TAG"
''' + EMBEDDED_TITLE + '\nget_installed_name\n'
        self.assertEqual(self.run_shell(harness, INSTALLED_TAG='original-tag'), 'Original title\n')
        self.assertEqual(self.run_shell(harness, INSTALLED_TAG='different-tag'), '')

    def test_write_status_keeps_titles_bound_to_tags(self):
        harness = r'''
set -e
work=$(mktemp -d)
state="$work/state"
mkdir "$state"
trap 'rm -f "$work/status.json" "$state/status.json"; rmdir "$state" "$work"' EXIT
installed=installed-tag
installed_name="Installed title"
latest=latest-tag
latest_name="Latest title"
last_check=123
json_init() { values=; }
json_add_string() { values="${values}${1}=${2}
"; }
json_dump() { printf '%s' "$values"; }
''' + WRITE_STATUS + r'''
write_status staged "Ready"
cat "$state/status.json"
'''
        output = self.run_shell(harness)
        self.assertIn('installed_tag=installed-tag\n', output)
        self.assertIn('installed_name=Installed title\n', output)
        self.assertIn('latest=latest-tag\n', output)
        self.assertIn('latest_name=Latest title\n', output)


if __name__ == '__main__':
    unittest.main()
