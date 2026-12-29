# Updates and rollback

1. Keep the last known-working image, manifest and source lock. Back up OpenWrt configuration and create a full Proxmox VM backup, including disk and VM configuration. Check backup storage and restore readiness. Backups may contain credentials; do not commit them or upload them to Actions logs.
2. Create an isolated test VM from the new release. Check boot, LuCI, firewall rules and Full Cone behavior as described in [Validation.md](Validation.md). Read OpenWrt release notes and review the SONiC changes between the pinned commits.
3. Plan a maintenance window and keep console access. Stop the old router VM before placing the replacement with equivalent IP/MAC/DHCP settings on the network. Never run both routers with conflicting addresses or DHCP services. Migrate settings selectively; major releases may not accept older configuration backups safely.
4. If validation fails, disconnect the new VM's NICs and stop it. Restore or start the old VM with its original disk/configuration and bridge/VLAN assignments. Verify LAN access, DNS and WAN connectivity. Confirm VM IDs before changing anything and avoid duplicate routers. A config-preserving sysupgrade alone is not a rollback plan.

Do not install stock kernel/kmod packages blindly on a custom image: its kernel ABI/hash may differ even with the same OpenWrt version. Rebuild with required packages or preserve packages from the matching custom build. Avoid attended upgrades that would replace this custom firmware with stock images.

Prefer replacement-VM upgrades using the steps above. x86 sysupgrade requires separate partition/layout checks and backups before use. Neither the installer nor the build workflow automatically upgrades an existing production VM.

## Preserve SmartDNS failover across upgrades

The OW firmware includes SmartDNS and mwan3. The encrypted upstreams, routing policies and Notify script belong to the router configuration. A clean image alone cannot reproduce them.

Before a compatible sysupgrade, run `sysupgrade -l` on the source router. Verify all three paths in the list and in a fresh private backup stored off the router.

| Path | What to verify |
| --- | --- |
| `/etc/config/smartdns` | DoH and DoT upstreams, endpoint addresses and TLS host verification |
| `/etc/config/mwan3` | WAN policies, rule order and the restricted resolver's routing policy |
| `/etc/mwan3.user` | The Notify script that restarts SmartDNS after a WAN failure |

Select **Keep settings** for an in-place upgrade. For a fresh installation, review compatibility and migrate the settings with their matching interface names. Check that the restored Notify script is executable and passes `sh -n /etc/mwan3.user`. Compare the restored rules and active upstreams with the source router.

### Test both failover directions

On an isolated VM with working WAN paths and console access, take one WAN down at a time. Restore it and confirm both links are online before testing the other direction. Allow the 30-second restart cooldown to expire between independent tests.

1. Confirm the surviving WAN carries the expected policies with `mwan3 policies`. A policy restricted to the failed WAN must remain unreachable.
2. Check `logread -e ow-smartdns` for one restart after the five-second delay while the peer is online. Verify that the remaining resolver connections use the surviving WAN.
3. Query uncached names through SmartDNS and through the LAN resolver. A cached answer can hide a broken upstream connection.
4. Restore the WAN and verify tracking, load balancing, DNS and the absence of repeated restarts.

On 2026-12-29, interface shutdown tests on OW passed in both directions. This covered administrative link shutdown. Test loss of upstream connectivity with the interface still up separately.
