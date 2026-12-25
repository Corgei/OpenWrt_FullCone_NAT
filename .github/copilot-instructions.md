# Project guidance

- Treat OW production as distinct from other OpenWrt devices. Verify the target and current state before relying on historical observations or applying device-specific settings.
- Use read-only diagnostics on production routers and Proxmox until the user explicitly approves the specific change. A build or release promotion does not authorize flashing.
- Preserve the existing dual-WAN policy unless the user requests a change. Test candidate firmware on an isolated VM, with recovery and backups prepared, before production changes.
- Keep credentials, private keys, router configuration and raw backups out of the repository, CI logs and chat. Use only sanitized evidence in project documentation.
- Treat previous audits and package inventories as dated snapshots; verify the live system and exact release before making decisions. Follow `docs/Validation.md` and `docs/Updates.md` for testing and rollback.
