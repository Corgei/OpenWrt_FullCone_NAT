"""Run the actual wizard/install body with fake Proxmox and fake guest console.

No VM, bridge or host settings are touched; remote engine code is never sourced.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'install/proxmox-openwrt-fullcone.sh'
TEXT = SCRIPT.read_text(encoding='utf-8')
FUNCTIONS = TEXT.split('# FULLCONE_FUNCTIONS_BEGIN\n', 1)[1].split('# FULLCONE_FUNCTIONS_END', 1)[0]
DEFINITIONS = TEXT[TEXT.index('function send_line_to_vm()'):TEXT.index('vm_start_script "Use Default Settings?')]
BODY = TEXT[TEXT.index('vm_start_script "Use Default Settings?'):]
BASH = os.environ.get('FULLCONE_TEST_BASH') or shutil.which('bash')

MOCKS = r'''
set -Eeuo pipefail
GEN_MAC=02:00:00:00:00:01 GEN_MAC_LAN=02:00:00:00:00:02
CONTAINERID= BOLD= DGN= BGN= CL= HOSTNAME= CPUCORE= RAMSIZE= DISKSIZE= BRIDGE= MACADDRESS= RD= BL= TAB= YW=
METHOD= var_version= DISK_SIZE=1G TEMP_DIR="$TEST_TMP" STD=''
record() { printf '%s\n' "$*" >> "$TEST_TMP/calls"; }
msg_info() { :; }; msg_ok() { :; }; msg_warn() { :; }; msg_error() { printf '%s\n' "$*" >&2; }
header_info() { :; }; vm_apply_machine_type() { :; }; post_to_api_vm() { :; }
get_valid_nextid() { echo 900; }
vm_prompt_vmid() { VMID=900; }; vm_prompt_hostname() { HN=openwrt-fullcone; }
vm_prompt_cpu_cores() { CORE_COUNT=2; }; vm_prompt_ram() { RAM_SIZE=1024; }
vm_prompt_disk_size() { DISK_SIZE=1G; }; vm_prompt_keyboard() { :; }; vm_prompt_verbose() { :; }
vm_prompt_start_vm() { START_VM=yes; }; vm_confirm_advanced_settings() { return 0; }
validate_mac_address() { return 0; }; validate_vlan_tag() { return 0; }; validate_mtu() { return 0; }
vm_start_script() {
  if [[ "${TEST_ADVANCED:-0}" == 1 ]]; then advanced_settings; else default_settings; fi
  START_VM="${TEST_START:-yes}" BRG=vmbr0 LAN_BRG=vmbr1
}
vm_dialog() {
  record "dialog $1 $2"
  if [[ "$1" == inputbox ]]; then VM_DIALOG_RESULT="$6"; return 0; fi
  [[ "${TEST_CANCEL:-0}" != 1 ]]
}
exit_script() { exit 0; }
vm_select_storage() { STORAGE=local-lvm; }
resolve_fullcone_release() {
  FULLCONE_TAG=owrt-25.12.6-test var_version=25.12.6 URL=https://example.com/test.img.gz
  printf 'mock disk' | gzip -c > "$TEST_TMP/good.gz"
  FULLCONE_SHA256=$(sha256sum "$TEST_TMP/good.gz" | awk '{print $1}')
}
vm_image_cache_path() { echo "$TEST_TMP/cache.img.gz"; }
vm_fetch_image() {
  record "fetch $*"
  if [[ "${TEST_BAD_CACHE:-0}" == 1 ]]; then printf 'bad cache' > "$2"; else cp "$TEST_TMP/good.gz" "$2"; fi
}
vm_extract_image() { record extract; VM_IMAGE_FILE="$TEST_TMP/raw.img"; gzip -dc "$1" > "$VM_IMAGE_FILE"; }
vm_claim_vmid() { record claim; }; vm_mark_created() { record mark-created; }
vm_import_disk() { record import; VM_IMPORTED_DISK=local-lvm:vm-900-disk-0; }
set_description() { record description; }
qm() {
  record "qm $*"
  case "$1" in
    create) echo stopped > "$TEST_TMP/state" ;;
    start) echo running > "$TEST_TMP/state" ;;
    status) printf 'status: %s\n' "$(cat "$TEST_TMP/state")" ;;
  esac
}
send_line_to_vm() { record "guest $*"; [[ "$*" != poweroff ]] || echo stopped > "$TEST_TMP/state"; }
sleep() { :; }; vm_print_summary() { record "summary $*"; }; vm_next_steps() { :; }; vm_finish() { record finish; }
'''


@unittest.skipUnless(BASH and os.name != 'nt', 'Full Bash/coreutils environment in Linux CI')
class WizardTests(unittest.TestCase):
    def body(self, **values):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, TEST_TMP=Path(directory).as_posix(), **values)
            script = Path(directory) / 'mock-wizard.sh'
            script.write_text(DEFINITIONS + '\n' + MOCKS + '\n' + BODY, encoding='utf-8', newline='\n')
            result = subprocess.run([BASH, script.as_posix()], env=env, capture_output=True, text=True)
            calls = Path(directory, 'calls')
            return result, calls.read_text() if calls.exists() else ''

    def test_shell_syntax(self):
        result = subprocess.run([BASH, '-n', str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_default_install_runs_full_network_setup_before_attaching_nics(self):
        result, calls = self.body()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertLess(calls.index('extract'), calls.index('qm create'))
        self.assertLess(calls.index('guest uci set network.lan.ipaddr=192.168.1.1'), calls.index('-net0'))
        self.assertLess(calls.index('guest poweroff'), calls.index('-net0'))
        self.assertIn('guest uci set network.wan.device=eth1', calls)
        self.assertIn('guest uci set network.lan.device=eth0', calls)
        self.assertEqual(calls.count('qm start 900'), 2)
        self.assertIn('Full Cone Release=owrt-25.12.6-test', calls)
        self.assertNotIn('destroy', calls)
        self.assertIn('finish', calls)

    def test_advanced_prompts_flow_into_vm_resources(self):
        result, calls = self.body(TEST_ADVANCED='1')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('dialog inputbox WAN BRIDGE', calls)
        self.assertIn('dialog inputbox LAN IP ADDRESS', calls)
        self.assertIn('qm create 900 -cores 2 -memory 1024', calls)
        self.assertIn('-bios seabios', calls)

    def test_no_final_start_still_boots_offline_once_for_setup(self):
        result, calls = self.body(TEST_START='no')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls.count('qm start 900'), 1)
        self.assertIn('-net0', calls)

    def test_checksum_failure_stops_before_vm_creation_even_if_cache_was_kept(self):
        result, calls = self.body(TEST_BAD_CACHE='1')
        self.assertEqual(result.returncode, 115, result.stderr)
        self.assertIn('SHA256 mismatch', result.stderr)
        self.assertNotIn('qm create', calls)
        self.assertNotIn('import\n', calls)

    def test_cancel_stops_before_download_and_creation(self):
        result, calls = self.body(TEST_CANCEL='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('fetch ', calls)
        self.assertNotIn('qm create', calls)


@unittest.skipUnless(BASH and shutil.which('jq'), 'jq and Bash available in Linux CI')
class ResolverTests(unittest.TestCase):
    def resolve(self, releases, sums):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            (base / 'releases').write_text(json.dumps(releases))
            (base / 'sums').write_text(sums)
            stub = r'''
set -Eeuo pipefail
msg_error() { echo "$*" >&2; }
curl() {
  local url="${!#}"
  case "$url" in
    *api.github.com*) cat "$TEST_TMP/releases" ;;
    *) cat "$TEST_TMP/sums" ;;
  esac
}
resolve_fullcone_release
printf '%s\n%s\n%s\n' "$FULLCONE_TAG" "$URL" "$FULLCONE_SHA256"
'''
            script = base / 'resolve.sh'
            script.write_text(FUNCTIONS + stub, encoding='utf-8', newline='\n')
            return subprocess.run([BASH, script.as_posix()], env=dict(os.environ, TEST_TMP=base.as_posix()), capture_output=True, text=True)

    def release(self, tag='owrt-25.12.6-test', **values):
        prefix = f'https://github.com/Corgei/OpenWrt_FullCone_NAT/releases/download/{tag}/'
        return dict(tag_name=tag, draft=False, prerelease=True, published_at='2026-12-03T00:00:00Z',
                    assets=[dict(name=n, browser_download_url=prefix + n) for n in ['openwrt-x86-64-generic-ext4-combined.img.gz', 'sha256sums']], **values)

    def test_selects_prerelease_and_valid_checksum(self):
        result = self.resolve([self.release()], 'a' * 64 + '  openwrt-x86-64-generic-ext4-combined.img.gz\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('owrt-25.12.6-test', result.stdout)

    def test_rejects_duplicate_checksum(self):
        line = 'a' * 64 + '  openwrt-x86-64-generic-ext4-combined.img.gz\n'
        result = self.resolve([self.release()], line + line)
        self.assertNotEqual(result.returncode, 0)

    def test_rejects_foreign_asset_url(self):
        release = self.release()
        release['assets'][0]['browser_download_url'] = 'https://example.com/untrusted'
        result = self.resolve([release], '')
        self.assertNotEqual(result.returncode, 0)

    def test_rejects_draft_or_incomplete_release(self):
        release = self.release()
        release['draft'] = True
        result = self.resolve([release], '')
        self.assertNotEqual(result.returncode, 0)
        release['draft'] = False
        release['assets'].pop()
        self.assertNotEqual(self.resolve([release], '').returncode, 0)


if __name__ == '__main__':
    unittest.main()
