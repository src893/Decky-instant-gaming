import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';
import ts from 'typescript';

const I18N_DIR = 'src/i18n';
const JS_DIR = 'py_modules/decky_ig/assets/js';
const CATALOG_KEYS = Object.keys(JSON.parse(readFileSync(`${I18N_DIR}/locales/english.json`, 'utf8')));

async function loadTs(name) {
  const source = readFileSync(`${I18N_DIR}/${name}.ts`, 'utf8');
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
  });
  return import(`data:text/javascript;base64,${Buffer.from(outputText).toString('base64')}`);
}

const catalog = (steam) => JSON.parse(readFileSync(`${I18N_DIR}/locales/${steam}.json`, 'utf8'));

function pageTextFor(lang) {
  const dom = new JSDOM('<body></body>', { runScripts: 'outside-only' });
  dom.window.document.documentElement.lang = lang;
  const code = `${readFileSync(`${JS_DIR}/locales.js`, 'utf8')}\n({ PAGE_TEXT, pageText: pageText() })`;
  return dom.window.eval(code);
}

const { STEAM_LANGUAGES, resolveLanguage, localeTag, DEFAULT_LANGUAGE } = await loadTs('languages');
const { fill, ttlLabel } = await loadTs('format');

test('every Steam language has exactly one catalog file', () => {
  const files = readdirSync(`${I18N_DIR}/locales`).map((name) => name.replace('.json', ''));
  assert.deepEqual(files.sort(), STEAM_LANGUAGES.map((language) => language.steam).sort());
  assert.equal(STEAM_LANGUAGES.length, 29);
});

test('every catalog defines the same keys with non-empty text', () => {
  for (const { steam } of STEAM_LANGUAGES) {
    const messages = catalog(steam);
    assert.deepEqual(Object.keys(messages), CATALOG_KEYS, steam);
    for (const [key, text] of Object.entries(messages)) {
      assert.ok(typeof text === 'string' && text.trim().length > 0, `${steam}.${key}`);
    }
  }
});

test('the scan summary keeps both placeholders in every language', () => {
  for (const { steam } of STEAM_LANGUAGES) {
    const { scanDone } = catalog(steam);
    assert.ok(scanDone.includes('{matched}') && scanDone.includes('{total}'), steam);
  }
});

test('no catalog uses a placeholder other than the scan summary', () => {
  for (const { steam } of STEAM_LANGUAGES) {
    const { scanDone, ...others } = catalog(steam);
    assert.ok(Object.values(others).every((text) => !/[{}]/.test(text)), steam);
    assert.deepEqual(scanDone.match(/\{\w+\}/g).sort(), ['{matched}', '{total}']);
  }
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

test('the badge and dialog texts cover every language of the QAM', () => {
  const { PAGE_TEXT } = pageTextFor('en');
  const tags = new Set(STEAM_LANGUAGES.map(({ tag }) => tag.toLowerCase().replace(/^nb$/, 'no').replace(/^pt-pt$/, 'pt')));
  assert.deepEqual([...Object.keys(PAGE_TEXT)].sort(), [...tags].sort());
  for (const texts of Object.values(PAGE_TEXT)) {
    assert.deepEqual(Object.keys(texts), ['outOfStock', 'ask', 'yes', 'no']);
    assert.ok(Object.values(texts).every((text) => text.trim().length > 0));
  }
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
