import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';

const source = readFileSync('py_modules/decky_ig/assets/js/account.js', 'utf8');

function run(reply) {
  const { window } = new JSDOM('', { runScripts: 'outside-only' });
  window.fetch = async () => reply;
  return window.eval(`(() => {${source}})()`);
}

const page = (body) => ({ ok: true, text: async () => body });
const SETTINGS = 'currency: {\n label: "GBP",\n rate: 1 } <a href="/logout">';

test('only the currency code leaves a signed-in page', async () => {
  assert.equal(await run(page(SETTINGS)), 'GBP');
});

test('a page without the signed-in marker gives null', async () => {
  assert.equal(await run(page('currency: { label: "EUR" }')), null);
});

test('a failed request or a page without currency gives null', async () => {
  assert.equal(await run({ ok: false }), null);
  assert.equal(await run(page('logout')), null);
  assert.equal(await run({ ok: true, text: async () => { throw new Error('x'); } }), null);
});
