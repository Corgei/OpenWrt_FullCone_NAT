'use strict';

const assert = require('assert');
const fs = require('fs');

String.prototype.format = function(value) { return this.replace('%s', value); };
global.window = { location: { host: 'router.test' } };

let modal;
let flashed;
const view = { extend: value => value };
const rpc = {
	declare({ method }) {
		if (method === 'flash')
			return (tag, confirm) => { flashed = [ tag, confirm ]; return Promise.resolve({ ok: true }); };
		return () => Promise.resolve({ ok: true });
	}
};
const poll = { add() {} };
const ui = {
	createHandlerFn: (_, handler) => handler,
	showModal: (title, children) => { modal = { title, children }; },
	hideModal() {},
	awaitReconnect() {}
};
const L = { hasViewPermission: () => true, url: (...parts) => parts.join('/') };
const E = (tag, attrs, children) => ({ tag, attrs: attrs || {}, children: children || [], textContent: '' });
const translate = text => text;
const source = fs.readFileSync('luci/root/www/luci-static/resources/view/system/ow-firmware.js', 'utf8');
const page = new Function('view', 'rpc', 'poll', 'ui', 'L', 'E', '_', source)(
	view, rpc, poll, ui, L, E, translate
);

async function main() {
	const status = {
		installed: 'installed-tag', installed_name: 'owrt-25.12.6-v1.7',
		latest: 'latest-tag', latest_name: 'owrt-25.12.7-v1.1',
		result: 'staged'
	};
	const root = page.render(status);
	const rows = root.children[2].children;
	assert.strictEqual(rows[0].children[1].children.textContent, status.installed_name);
	assert.strictEqual(rows[1].children[1].children.textContent, status.latest_name);
	assert.strictEqual(rows[1].children[1].children.title, status.latest);
	root.children[3].children[2].attrs.click();
	assert.match(modal.children[0].children, /owrt-25\.12\.7-v1\.1/);
	await modal.children[2].children[2].attrs.click();
	assert.deepStrictEqual(flashed, [ 'latest-tag', true ]);

	const old = page.render({ installed: 'old-tag', latest: 'new-tag', result: 'current' });
	assert.strictEqual(old.children[2].children[0].children[1].children.textContent, 'Title unavailable (old-tag)');
	assert.strictEqual(old.children[2].children[1].children[1].children.textContent, 'Title unavailable (new-tag)');
}

main().catch(error => { console.error(error); process.exitCode = 1; });
