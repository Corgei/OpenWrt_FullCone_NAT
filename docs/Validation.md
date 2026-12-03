# Validation before production use

## Automated checks

The **Validate** workflow checks Python compilation, shell syntax, ShellCheck and refusal of floating feeds, missing patches and dropped Firewall4 configuration. It also tests the included setup wizard using mocked Proxmox/guest commands: Default/Advanced settings, cancellation, invalid cached checksums, optional final start and guest-configuration ordering before NIC attachment. A public release download test verifies image SHA256 and gzip without calling Proxmox.

The **Firmware** workflow verifies source/feed commits, patch SHA256 values, the kernel allowlist and required defconfig options. It runs a real build and checks prepared-source markers, package manifests, compiled VirtIO settings and image assets. Staging a patch file alone is not evidence that it applied successfully.

## Test in an isolated VM

- Verify BIOS boot, EFI boot separately if used, console access, VirtIO disk/NIC support and LuCI login. Set a root password and keep console access and the old VM available for rollback.
- Check the setup wizard's resulting guest network configuration and MAC-to-interface mapping. Review bridge/VLAN assignments, LAN IP and DHCP before connecting NICs to an existing network. Console injection and timing have not been validated on a live Proxmox host.
- In **Network > Firewall**, enable the global Fullcone NAT gate and Fullcone NAT on the **intended WAN zone** with masquerading enabled. Start with UDP only in `fullcone_proto` under Advanced Settings. Do not enable it on the LAN zone or use an assumed UCI zone index. Review `uci show firewall` before applying changes.
- Run `fw4 check`, inspect `fw4 print` and `nft list ruleset`, and confirm fullcone expressions match the intended protocols/zones without service errors. Disable the gate and verify normal rules return. LuCI settings should survive reload and reboot.
- Send from one LAN UDP socket to two independent external endpoints and verify the same external IP:port is reused (endpoint-independent mapping, EIM). While that mapping is alive, send from a third endpoint the LAN socket has not contacted and confirm the LAN socket receives it (endpoint-independent filtering, EIF). Test mapping timeouts, multiple clients, concurrent flows and behavior with the gate disabled. A single STUN "Open NAT" result does not establish all properties.
- Disable flow offloading for the initial test, then test it separately if needed. Verify required VPN, port-forwarding and connection-load behavior.

Full Cone inside the VM does not remove restrictive upstream modem NAT or CGNAT. Check each NAT layer separately. Mark a build as runtime tested only after recording its version, topology, sanitized packet evidence and observed results.
