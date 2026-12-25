import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';

const source = readFileSync('py_modules/decky_ig/assets/js/wishlist.js', 'utf8');

function run(reply) {
  const { window } = new JSDOM('', { runScripts: 'outside-only' });
  window.fetch = async () => reply;
  return window.eval(`(() => {${source}})()`);
}

test('only the wishlist app ids leave the page', async () => {
  const data = { rgWishlist: [10, 20, 'x', 1.5], rgOwnedApps: [1], webapi_token: 'secret' };
  const found = await run({ ok: true, json: async () => data });
  assert.deepEqual(JSON.parse(JSON.stringify(found)), [10, 20]);
});

test('a failed request or an unexpected answer gives null', async () => {
  assert.equal(await run({ ok: false }), null);
  assert.equal(await run({ ok: true, json: async () => ({}) }), null);
  assert.equal(await run({ ok: true, json: async () => { throw new Error('x'); } }), null);
});
