import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';
import { loadTs as loadModule, pageTextPrelude } from './support.mjs';

const I18N_DIR = 'src/i18n';
const JS_DIR = 'py_modules/decky_ig/assets/js';

const loadTs = (name) => loadModule(`${I18N_DIR}/${name}.ts`);

function pageTextFor(lang) {
  const dom = new JSDOM('<body></body>', { runScripts: 'outside-only' });
  dom.window.document.documentElement.lang = lang;
  const code = `${pageTextPrelude()}\n${readFileSync(`${JS_DIR}/locales.js`, 'utf8')}\n({ PAGE_TEXT, pageText: pageText() })`;
  return dom.window.eval(code);
}

const { STEAM_LANGUAGES, resolveLanguage, localeTag, DEFAULT_LANGUAGE } = await loadTs('languages');
const { fill, ttlLabel } = await loadTs('format');

test('there are 29 Steam languages', () => {
  assert.equal(STEAM_LANGUAGES.length, 29);
});

test('Steam language names resolve to themselves, with a fallback', () => {
  for (const { steam } of STEAM_LANGUAGES) assert.equal(resolveLanguage(steam), steam);
  assert.equal(resolveLanguage('French'), 'french');
  assert.equal(resolveLanguage(' latam '), 'latam');
  assert.equal(resolveLanguage('sc_schinese'), 'schinese');
  for (const unknown of ['klingon', '', undefined, null]) {
    assert.equal(resolveLanguage(unknown), DEFAULT_LANGUAGE);
  }
});

test('every language has a locale tag that Intl understands', () => {
  for (const { steam, tag } of STEAM_LANGUAGES) {
    assert.equal(localeTag(steam), tag);
    assert.equal(Intl.getCanonicalLocales(tag)[0], tag);
  }
});

test('the TTL label follows the language and switches to days', () => {
  assert.equal(ttlLabel(1, 'en'), '1 hour');
  assert.equal(ttlLabel(6, 'en'), '6 hours');
  assert.equal(ttlLabel(24, 'en'), '1 day');
  assert.equal(ttlLabel(168, 'en'), '7 days');
  assert.match(ttlLabel(72, 'fr'), /^3\s+jours$/);
  assert.notEqual(ttlLabel(72, 'ja'), ttlLabel(72, 'en'));
});

test('fill replaces known placeholders and leaves unknown ones', () => {
  assert.equal(fill('{a} of {b} {c}', { a: 1, b: 'x' }), '1 of x {c}');
});

test('the page texts of the fixture have the keys of the English file', () => {
  const { page } = JSON.parse(readFileSync('py_modules/decky_ig/assets/locales/english.json', 'utf8'));
  const { PAGE_TEXT } = pageTextFor('en');
  for (const texts of Object.values(PAGE_TEXT)) {
    assert.deepEqual(Object.keys(texts), Object.keys(page));
  }
  assert.deepEqual({ ...PAGE_TEXT.en }, page);
});

test('the page language picks the right badge text', () => {
  const expected = {
    fr: 'Hors stock', 'fr-FR': 'Hors stock', 'zh-TW': '缺貨', 'zh-Hant': '缺貨', zh: '缺货',
    'zh-CN': '缺货', 'pt-BR': 'Esgotado', 'pt-PT': 'Esgotado', 'es-MX': 'Agotado', nb: 'Utsolgt',
    ja: '在庫切れ', xx: 'Out of stock', '': 'Out of stock',
  };
  for (const [lang, text] of Object.entries(expected)) {
    assert.equal(pageTextFor(lang).pageText.outOfStock, text, lang);
  }
});
