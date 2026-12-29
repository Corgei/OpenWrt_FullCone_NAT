# OW maintenance

Respond to the owner in Vietnamese. Use English for system changes, UI strings, documentation, commits and GitHub activity. Follow .github/copilot-instructions.md, docs/Updates.md and docs/Validation.md.

## Production access

- Start with read-only diagnostics. Obtain explicit approval for each production change. Never infer permission to flash, reboot, restart services or change networking from permission to check releases or update this repository.
- Use the owner's local project SSH folder and its README to verify the ED25519 host fingerprint before authenticating to OW. Use OpenSSH or PuTTY with the matching key. Keep keys, host details, configuration and backups out of GitHub and logs. If SSH is unavailable, use the owner's authenticated LuCI or Terminal tab in Chrome. Verify the actual target before proceeding.
- Use the owner's GitHub connector for repository changes. Check current main and the live files first to avoid duplicating fixes.

## Firmware Updates

1. Compare the GitHub releases/latest response with `ubus call ow-firmware status`. "Latest promoted release" must display the release name via latest_name. Never derive a version from a hash or hardcode it. Keep tag_name as latest for identity, downloads, verification and flash requests. Display installed_name for the running build. Preserve the explicit unavailable-title fallback for legacy data.
2. Trace tools/ow-firmware-update.sh and luci/root/www/luci-static/resources/view/system/ow-firmware.js through scripts/build.sh. The build installs both and writes the installed title marker. Run the firmware title tests in tests/ using the validation workflow. Check that the visible name and the submitted tag differ in the test fixture.
3. For an approved live backport, inspect local differences, back up both files privately, verify hashes and shell syntax, then replace each file atomically with its original permissions. Restore the saved pair if validation fails. A check may stage an image. Never invoke flash as a test.
4. After an authorized check, verify RPC names and tags, the served LuCI script and the displayed title after a hard refresh. Preserve any staged image. Recheck after the next build.

On 2026-12-29 the running v1.1 installation received the updater and view from eaeb3d8dfb3ba42e1999aea68647eb6d0bf7e4c3. RPC reported owrt-25.12.7-v1.2 as the promoted title. The candidate remained staged. No firmware was flashed. Treat this as historical evidence only.
