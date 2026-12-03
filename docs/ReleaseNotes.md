OpenWrt stable x86/64 firmware with SONiC-style Full Cone NAT, Firewall4 and LuCI integration.

Compilation and packaging checks passed. **Actual VM boot, LuCI runtime and external Full Cone NAT behavior have not been verified.** Automated builds are therefore published as prereleases.

Use sources.lock.json and build-manifest.json to identify exact sources and patches. Verify sha256sums before importing an image. Read documentation.tar.gz for installation, configuration, validation, updates and rollback.

The Community Scripts-style wizard is maintained at install/proxmox-openwrt-fullcone.sh in this repository. When run and confirmed by the user, it creates and configures a new VM and optionally starts it. The separate proxmox-import.sh release helper defaults to preview and creates a stopped VM without NICs only with --execute.

Full Cone NAT is disabled by default. Nothing in the build/release pipeline automatically installs firmware on production systems.
