# Architecture and source provenance

## Initial pinned source set

Verified on December 2-3, 2026:

- OpenWrt's official stable metadata selected **25.12.6**, commit `64900e756efa667774214f9c6b17c113222e01f7`. Its x86 target uses Linux 6.12; the original target build used 6.12.112. The release feed manifest contains exact `^commit` pins.
- The initial SONiC integration commit is `f87ac2a95b77270af9180a16590cc548617336a1` from [mufeng05/openwrt-sonic-fullcone](https://github.com/mufeng05/openwrt-sonic-fullcone). Upstream advertises support for Linux 6.6, 6.12 and 6.18. That statement does not guarantee every future OpenWrt/SONiC combination will compile.
- The initial firmware build completed compilation and packaging checks. BIOS/EFI boot, LuCI rendering and external NAT behavior remain untested on an actual VM.

## Patch integration

The pipeline does not execute upstream's `add_sonic_fullcone.sh`, which clones a moving master and may skip missing components. Instead, it stages an explicit set of SHA256-verified patches from the locked commit:

| Component | Patches |
| --- | --- |
| Linux | 984-987: SONiC core, iptables/kernel target, nftables expression and additional fixes |
| libnftnl | 001: fullcone serialization |
| nftables | 002-003: expression support and JSON/optimizer handling |
| Firewall4 | 001: global/per-zone/per-protocol integration |
| LuCI firewall | 001: configuration controls |

The firmware uses Firewall4. It does not add Firewall3 or iptables userspace integration; kernel patch 985 remains part of upstream's kernel series.

The libnftnl package receives `PKG_FIXUP:=autoreconf` because its patch changes `Makefile.am`. A new pre-existing fixup stops integration for review. VirtIO NET/BLK/SCSI/PCI are built into this x86/64 kernel; the pipeline checks both target and compiled kernel configs instead of selecting nonexistent VirtIO kmod packages.

OpenWrt's preparation and build process applies ordered patch series. LuCI uses the patch mechanism in `luci.mk`. After compilation, the pipeline checks prepared-source markers, required package manifests and image assets. Patch fuzz, rejected patches or missing required configuration stop publication. Merely copying patch files is not evidence of successful application. The nftables-json source check accounts for its nested `BUILD_VARIANT` directory.

## Proxmox installation

The full setup wizard lives at `install/proxmox-openwrt-fullcone.sh` in this firmware repository. It adapts the [official Community Scripts OpenWrt VM script](https://github.com/community-scripts/ProxmoxVE/blob/0c08052a3267f44ec5064a375b708e72293a4101/vm/openwrt-vm.sh) and uses the official core at `62822fd906a53deb070077e81ef902f8b4ecdc02`. Bootstrap SHA256: `345ac831554a9ba167922b4ccca2ca67b70917444aac722323889871649f0de1`.

It preserves the upstream dialog/import/guest-network flow while resolving this project's public releases, including prereleases. It enforces image SHA256 and gzip checks before creating a VM, including after a cached-image decision. It explicitly selects SeaBIOS, adds confirmation for the custom firmware/network plan, disables unattended mode and custom-image telemetry, and retains newly created failed VMs for inspection. It does not require a `Corgei/ProxmoxVE` fork or modify existing host bridges.

The separate local-image helper leaves the VM stopped without NICs. See [the installation guide](Proxmox.md) for the behavior of each option.

## Discovery and reproducibility limits

Discovery follows the integration repository's master and Git tags. Changes only to release descriptions/assets, without source/tag changes, do not change the source lock. The pipeline does not follow SONiC NOS or `sonic-net` directly.

Sources and patches are pinned, but upstream code may still contain defects. Unsupported kernel versions and failed patch applications require review; the pipeline does not substitute patches from a nearby version. GitHub runner updates and unpinned apt packages prevent a current claim of bit-for-bit reproducibility. A frozen build container, preserved source/package mirrors and matching hashes from independent builds would be needed to establish that stronger guarantee.
