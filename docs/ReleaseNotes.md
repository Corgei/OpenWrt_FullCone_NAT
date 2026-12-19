OpenWrt stable x86/64 firmware with SONiC-style Full Cone NAT, Firewall4 and LuCI integration.

Compilation and packaging checks passed. Automated builds are published as prereleases pending runtime validation of the exact image, including VM boot, LuCI, DNS and Full Cone NAT.

Use sources.lock.json and build-manifest.json to identify exact sources and patches. Verify sha256sums before importing an image. Read documentation.tar.gz for installation, configuration, validation, updates and rollback.

The Community Scripts-style wizard is maintained at install/proxmox-openwrt-fullcone.sh in this repository. When run and confirmed by the user, it creates and configures a new VM and optionally starts it. The separate proxmox-import.sh release helper defaults to preview and creates a stopped VM without NICs only with --execute.

Full Cone NAT is disabled by default. Nothing in the build/release pipeline automatically installs firmware on production systems.

OW includes System → Firmware Updates for promoted GitHub releases. The stock LuCI Attended Sysupgrade app is excluded. Manual flashing remains available under Backup / Flash Firmware.
