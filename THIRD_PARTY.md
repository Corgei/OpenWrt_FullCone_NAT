# Third-party notices

## Firmware and patches

OpenWrt, its feeds and the patched kernel/userspace components retain their respective copyrights and licenses. Consult the [OpenWrt licenses](https://github.com/openwrt/openwrt/tree/main/LICENSES), package `PKG_LICENSE` fields, and the headers in [mufeng05/openwrt-sonic-fullcone](https://github.com/mufeng05/openwrt-sonic-fullcone). This repository does not assign a new blanket license to those components or patches.

## Community Scripts installer

`install/proxmox-openwrt-fullcone.sh` is adapted from `community-scripts/ProxmoxVE`'s `vm/openwrt-vm.sh` at commit `0c08052a3267f44ec5064a375b708e72293a4101`. Its original authors and MIT copyright notice are retained. The full permission notice is included in [LICENSES/Community-Scripts-MIT.txt](LICENSES/Community-Scripts-MIT.txt).

The wizard downloads the official `community-scripts/core` engine at commit `62822fd906a53deb070077e81ef902f8b4ecdc02`. The bootstrap is verified against a pinned SHA256. The engine and its helpers remain subject to their upstream MIT notices. A separate full Community Scripts fork is not needed, but Internet access to the pinned official core is still required.

The simpler `scripts/proxmox-import.sh` helper is independently written, using a similar `qm create` / disk import / `qm set` sequence.

## Source availability

When distributing firmware binaries, provide corresponding source, patches, configuration and build instructions as required by the applicable licenses. Release locks and manifests identify pinned sources, but upstream URLs can disappear. Preserve source archives, feed mirrors and applicable notices when arranging long-term or wider distribution.

The owner made this firmware repository public on December 3, 2026. Historic release archives retain the documentation shipped with their original builds; newly built documentation uses English.
