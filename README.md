# OpenWrt Full Cone NAT - x86/64

Build **official stable OpenWrt sources** with [SONiC-style Full Cone NAT](https://github.com/mufeng05/openwrt-sonic-fullcone), Firewall4 and LuCI integration. This project targets **x86/64 only** and produces generic ext4 combined images for BIOS and EFI.

Successful compilation does not establish that a VM boots or that Full Cone NAT works at runtime. Automated builds are published as regular **releases** after compilation and packaging checks, not after runtime validation. Test each candidate in an isolated VM before production use.

## Download firmware

Open [Releases](https://github.com/Corgei/OpenWrt_FullCone_NAT/releases) and choose a completed build. Download the BIOS `*-generic-ext4-combined.img.gz` or EFI `*-generic-ext4-combined-efi.img.gz`, along with `sha256sums`, `sources.lock.json` and `build-manifest.json`. Downloads are public and require no GitHub token.

GitHub's `/releases/latest` endpoint returns the latest regular release; the installer below also includes any prereleases.

Release titles, Actions artifacts and versioned firmware filenames use `owrt-<OpenWrt version>-<internal version>`, for example `owrt-25.12.6-v1.0-x86-64-generic-ext4-combined.img.gz`. Actions starts at `v1.0` for each OpenWrt version and increments the internal version for each new release, regardless of the day. An artifact-only rebuild keeps its existing release version. OpenWrt's version comes from the resolved lock, including on discovery builds. The release tag, source lock and build manifest identify the exact inputs.

New releases also retain the original unversioned image filenames and existing `owrt-...` tag format for compatibility with installed updaters and the Proxmox installer. The versioned and unversioned images are identical and both are listed in `sha256sums`.

Older releases were numbered retrospectively by publication time within each OpenWrt version; their original firmware, tags and checksums remain unchanged.

## Install a Proxmox VM

The Community Scripts-style setup wizard is included in **this repository**. A separate `ProxmoxVE` fork is not required. The wizard retains Default/Advanced settings, resource and storage selection, LAN/WAN configuration, disk import and the optional final VM start.

Read [the installation guide](docs/Proxmox.md) before running this pinned installer in the **Proxmox node Shell**:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Corgei/OpenWrt_FullCone_NAT/49b8e18db8a2e51d4f800bd751b7b3db87717867/install/proxmox-openwrt-fullcone.sh)"
```

This command runs a real installer after interactive confirmation. It creates a new VM and temporarily boots it without NICs to configure the guest. It then attaches the selected NICs and starts the VM if requested. Choose **Advanced** to isolate LAN and WAN; upstream defaults put both on `vmbr0`. The wizard uses a pinned official Community Scripts core; it does not depend on `Corgei/ProxmoxVE`.

For a smaller, manual import that leaves the VM stopped without NICs, use [the local-image helper](docs/Proxmox.md#manual-import-from-a-local-image).

## Automated and manual builds

- The **Firmware** workflow checks daily at **00:00 Vietnam time** (17:00 UTC on the previous day; GitHub may delay scheduled runs) for the official OpenWrt `stable_version`, the latest published SONiC integration release (or master when there are no published releases), and SONiC Git tag changes.
- **Actions > Firmware > Run workflow** builds the committed lock by default. Enable `discover` to resolve current upstream sources. Enable `rebuild` to rebuild an existing release as an Actions artifact without overwriting release assets.
- Discovery writes exact commits, feed pins and patch SHA256 values to `candidate-lock.json` before compilation. Successful releases include that lock. Review and commit a release lock to change the default source set.
- Changes to build scripts, firmware workflow, config or the lock trigger a build on `main`. Installer/documentation changes are checked by **Validate** and do not independently trigger a firmware build on push.
- Compatibility failures retain diagnostics and stop publication. Nothing automatically installs or updates firmware on a router or Proxmox host.

## Build locally on Linux

Use Ubuntu 24.04 with approximately 50 GB of free space and, as a practical starting point, 8 GB of RAM. Build as a normal user. Prerequisite packages are listed in the firmware workflow.

```bash
git clone https://github.com/Corgei/OpenWrt_FullCone_NAT.git
cd OpenWrt_FullCone_NAT
bash scripts/build.sh sources.lock.json
```

The `work/` directory must not already exist. Local builds use [config/release-version](config/release-version) unless `RELEASE_VERSION` is set. To rebuild a release, check out its `pipeline_commit`, use its release lock and set `RELEASE_VERSION` to its internal version. Sources and patches are pinned, but runner packages and the complete build environment are not frozen; **bit-for-bit reproducibility is not yet established**. Preserve source mirrors and downloads for long-term rebuilds.

## OW production packages

The production inventory contained 225 packages on December 5, 2026. The next image carries forward the previous firmware package set and the four packages explicitly selected on the production router since that build.

| Feature | Packages explicitly installed on OW |
| --- | --- |
| Let's Encrypt via Cloudflare DNS-01 | `luci-app-acme`, `acme-acmesh-dnsapi` |
| LuCI web server management and certificate tooling | `luci-app-uhttpd`, `px5g-mbedtls` |

APK brought in `acme-acmesh`, `acme-common`, `libopenssl-conf`, `openssl-util`, `socat`, and `wget-ssl` as dependencies. The firmware manifest check covers all ten additions.

The image also includes the following additions from the previous OW configuration and build.

| Feature | Selected packages |
| --- | --- |
| DNS | `smartdns`, `luci-app-smartdns` |
| Browser terminal | `ttyd`, `luci-app-ttyd` |
| Multi-WAN | `mwan3` and `luci-app-mwan3` from the pinned [dl12345 nftables fork](https://github.com/dl12345/mwan3), with `kmod-nf-conntrack-netlink` built against the image kernel |
| Proxmox and disk tools | `qemu-ga`, `virtio-console-helper`, `blkid`, `losetup`, `parted`, `resize2fs` |
| Management and diagnostics | `rpcd-mod-rpcsys`, `tcpdump` |

The build validates the non-default packages listed in [config/ow-vm-packages.txt](config/ow-vm-packages.txt) and publishes a complete generated manifest with each release. Production credentials, certificates, and router settings stay on the VM. Use **Keep settings** during sysupgrade to retain the existing configuration and the existing backup-listed ttyd renewal hook.

### Upgrade OW from GitHub Releases

In LuCI, open **System → Firmware Updates** to see the installed and latest release titles and last check. The underlying tags remain available as tooltips and are used for update validation and flashing. Titles from GitHub are refreshed during update checks; older installed builds without a stored title display "Title unavailable" with their tag until a check retrieves the title. OW checks on Mondays at 03:15 Vietnam time and may download and stage a newly published build in `/tmp`; publication alone does not establish runtime validation. Test that exact image in an isolated VM first. After backups and review, use **Review & flash** to install it directly on OW with settings retained. The router reboots only after explicit confirmation.

OW omits the stock Attended Sysupgrade app. Use **System → Firmware Updates** for regular releases from this repository. The updater uses OpenWrt’s built-in `sysupgrade` to validate and install the custom image.

Take a Proxmox snapshot and verify the image against the release's `sha256sums`. For the current BIOS VM, upload the `*-generic-ext4-combined.img.gz` image in **System → Backup / Flash Firmware** with **Keep settings** selected. After reboot, check DNS, both WANs, LuCI HTTPS, and Terminal HTTPS. Use the custom firmware pipeline for updates to the patched firewall or the bundled mwan3 fork.

## Configure and maintain

Full Cone NAT is **disabled by default**. Enable the global gate and the intended WAN zone in LuCI after testing the VM. No private network configuration or credentials are embedded in the image.

See [architecture and sources](docs/Architecture.md), [runtime validation](docs/Validation.md), [updates and rollback](docs/Updates.md), and [third-party notices](THIRD_PARTY.md).
