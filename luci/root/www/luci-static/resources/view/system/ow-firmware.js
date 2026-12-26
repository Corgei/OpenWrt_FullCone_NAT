'use strict';
'require view';
'require rpc';
'require poll';
'require ui';

const firmware = 'ow-firmware';
const getStatus = rpc.declare({ object: firmware, method: 'status' });
const checkFirmware = rpc.declare({ object: firmware, method: 'check' });
const flashFirmware = rpc.declare({
	object: firmware,
	method: 'flash',
	params: [ 'tag', 'confirm' ]
});

return view.extend({
	handleSave: null,
	handleSaveApply: null,
	handleReset: null,

	load() {
		return getStatus();
	},

	render(status) {
		const readOnly = !L.hasViewPermission();
		const text = {
			installed: E('span'),
			latest: E('span'),
			checked: E('span'),
			result: E('span', { 'role': 'status', 'aria-live': 'polite' })
		};
		const row = (title, item) => E('div', { 'class': 'tr' }, [
			E('div', { 'class': 'td left' }, title),
			E('div', { 'class': 'td left' }, item)
		]);
		let current = status;
		let checking = false;

		const update = (next) => {
			current = next;
			text.installed.textContent = next.installed_name || (next.installed
				? _('Title unavailable (%s)').format(next.installed) : _('Unknown'));
			text.latest.textContent = next.latest_name || (next.latest
				? _('Title unavailable (%s)').format(next.latest) : _('Not checked yet'));
			text.installed.title = next.installed || '';
			text.latest.title = next.latest || '';
			text.checked.textContent = next.last_check
				? new Date(Number(next.last_check) * 1000).toLocaleString() : '—';
			text.result.textContent = next.busy && next.result !== 'flashing'
				? _('Checking for updates…') : (next.message || _('Run a check to get started.'));
			checkButton.disabled = readOnly || next.busy || checking;
			flashButton.disabled = readOnly || next.busy || checking || next.result !== 'staged';
		};
		const refresh = () => getStatus().then(update);

		const checkButton = E('button', {
			'class': 'btn cbi-button-action',
			'click': ui.createHandlerFn(this, async () => {
				checking = true;
				update(current);
				try {
					const result = await checkFirmware();
					if (!result.ok)
						throw new Error(result.message);
					text.result.textContent = result.message;
					await new Promise(resolve => window.setTimeout(resolve, 1000));
					await refresh();
				}
				finally {
					checking = false;
					update(current);
				}
			})
		}, _('Check now'));

		const flashButton = E('button', {
			'class': 'btn cbi-button-important',
			'click': ui.createHandlerFn(this, () => {
				const tag = current.latest;
				const name = current.latest_name || tag;
				ui.showModal(_('Flash firmware?'), [
					E('p', {}, _('OW will install %s, keep the current settings, and reboot.').format(name)),
					E('p', {}, _('Take a Proxmox snapshot before continuing.')),
					E('div', { 'class': 'right' }, [
						E('button', { 'class': 'btn', 'click': ui.hideModal }, _('Cancel')), ' ',
						E('button', {
							'class': 'btn cbi-button-negative',
							'click': ui.createHandlerFn(this, async () => {
								const result = await flashFirmware(tag, true);
								if (!result.ok)
									throw new Error(result.message);
								ui.showModal(_('Firmware upgrade started'), [
									E('p', { 'class': 'spinning' }, result.message)
								]);
								ui.awaitReconnect(window.location.host);
							})
						}, _('Flash and reboot'))
					])
				]);
			})
		}, _('Review & flash'));

		update(current);
		poll.add(() => refresh().catch(() => {
			text.result.textContent = _('Could not refresh firmware status.');
			flashButton.disabled = true;
		}), 5);

		return E('div', {}, [
			E('h2', {}, _('Firmware Updates')),
			E('p', {}, _('OW checks the custom GitHub repository every Monday at 03:15 Vietnam time.')),
			E('div', { 'class': 'table cbi-section-table' }, [
				row(_('Installed build'), text.installed),
				row(_('Latest promoted release'), text.latest),
				row(_('Last check'), text.checked),
				row(_('Status'), text.result)
			]),
			E('p', {}, [ checkButton, ' ', flashButton ]),
			E('p', {}, [
				E('a', { 'href': L.url('admin/system/flash') }, _('Backup / Flash Firmware')), ' · ',
				E('a', { 'href': 'https://github.com/Corgei/OpenWrt_FullCone_NAT/releases/latest' }, _('GitHub release'))
			])
		]);
	}
});
