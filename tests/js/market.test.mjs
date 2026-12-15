import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';

const source = readFileSync('py_modules/decky_ig/assets/js/market.js', 'utf8');

function run(reply) {
  const dom = new JSDOM('', { runScripts: 'outside-only' });
  const { window } = dom;
  window.fetch = async () => reply;
  return window.eval(`(() => {${source}})()`);
}

const page = (config) =>
  `<div id="application_config" data-config='${JSON.stringify(config)}'></div>`;

test('only the country and the language leave the page', async () => {
  const html = page({ COUNTRY: 'FR', LANGUAGE: 'french', WEBAPI_TOKEN: 'secret' });
  const found = await run({ ok: true, text: async () => html });
  assert.deepEqual(JSON.parse(JSON.stringify(found)), { country: 'FR', language: 'french' });
});

test('a failed request or a broken page gives null', async () => {
  assert.equal(await run({ ok: false }), null);
  assert.equal(await run({ ok: true, text: async () => '<p>x</p>' }), null);
  assert.equal(await run({ ok: true, text: async () => '<div id="application_config" data-config="{"></div>' }), null);
});
