# Updates and rollback

1. Keep the last known-working image, manifest and source lock. Back up OpenWrt configuration and create a full Proxmox VM backup, including disk and VM configuration. Check backup storage and restore readiness. Backups may contain credentials; do not commit them or upload them to Actions logs.
2. Create an isolated test VM from the new release. Check boot, LuCI, firewall rules and Full Cone behavior as described in [Validation.md](Validation.md). Read OpenWrt release notes and review the SONiC changes between the pinned commits.
3. Plan a maintenance window and keep console access. Stop the old router VM before placing the replacement with equivalent IP/MAC/DHCP settings on the network. Never run both routers with conflicting addresses or DHCP services. Migrate settings selectively; major releases may not accept older configuration backups safely.
4. If validation fails, disconnect the new VM's NICs and stop it. Restore or start the old VM with its original disk/configuration and bridge/VLAN assignments. Verify LAN access, DNS and WAN connectivity. Confirm VM IDs before changing anything and avoid duplicate routers. A config-preserving sysupgrade alone is not a rollback plan.

Do not install stock kernel/kmod packages blindly on a custom image: its kernel ABI/hash may differ even with the same OpenWrt version. Rebuild with required packages or preserve packages from the matching custom build. Avoid attended upgrades that would replace this custom firmware with stock images.

Prefer replacement-VM upgrades using the steps above. x86 sysupgrade requires separate partition/layout checks and backups before use. Neither the installer nor the build workflow automatically upgrades an existing production VM.
