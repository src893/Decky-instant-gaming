import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';
import { pageTextPrelude } from './support.mjs';

const JS_DIR = 'py_modules/decky_ig/assets/js';
const FIXTURE = readFileSync('tests/js/fixtures/wishlist-row.html', 'utf8');
const LOGO = 'data:image/png;base64,AAAA';

const read = (name) => readFileSync(`${JS_DIR}/${name}.js`, 'utf8');

function script(action, payload = null) {
  const body = `${pageTextPrelude()}\n${read('locales')}\n${read('common')}\n${read(action)}`;
  return `((payload) => {\n${body}\n})(${JSON.stringify(payload)})`;
}

function open() {
  const dom = new JSDOM(`<body>${FIXTURE}</body>`, { runScripts: 'outside-only' });
  return dom.window;
}

function render(window, price, inStock = true) {
  const prices = price === undefined ? {} : { 1336490: { text: price, inStock } };
  return window.eval(script('render', { logo: LOGO, prices }));
}

const badgeOf = (window) => window.document.querySelectorAll('[data-dig-badge]');

test('extract reads the app id and the title', () => {
  const { rows, badged } = open().eval(script('extract'));
  assert.deepEqual(JSON.parse(JSON.stringify(rows)), [
    { appId: 1336490, title: 'Against the Storm' },
  ]);
  assert.deepEqual(JSON.parse(JSON.stringify(badged)), []);
});

test('extract reports the rows that already carry a badge', () => {
  const window = open();
  render(window, '12,34€');
  const { badged } = window.eval(script('extract'));
  assert.deepEqual(JSON.parse(JSON.stringify(badged)), [1336490]);
});

test('render replaces the discount box with the logo and keeps one price', () => {
  const window = open();
  render(window, '12,34€');
  const [badge] = badgeOf(window);
  assert.equal(badge.textContent, '12,34€');
  assert.equal(badge.querySelectorAll('img').length, 1);
  assert.equal(badge.querySelector('img').src, LOGO);
  assert.equal(badge.getAttribute('role'), null);
});

test('render places the badge right after the Steam price link', () => {
  const window = open();
  render(window, '12,34€');
  const [badge] = badgeOf(window);
  assert.equal(badge.previousElementSibling.tagName, 'A');
  assert.match(badge.previousElementSibling.textContent, /-80%/);
});

test('render is idempotent and refreshes a changed price', () => {
  const window = open();
  render(window, '12,34€');
  render(window, '12,34€');
  assert.equal(badgeOf(window).length, 1);
  render(window, '9,99€');
  assert.equal(badgeOf(window)[0].textContent, '9,99€');
});

test('render copes with a price box that has no discount parts', () => {
  const window = open();
  window.document.querySelector('.rsMD9WnTopA-').remove();
  window.document.querySelector('._9Rf9BwU0xAQ-').remove();
  render(window, '12,34€');
  const [badge] = badgeOf(window);
  assert.equal(badge.querySelectorAll('img').length, 1);
  assert.equal(badge.textContent, '12,34€');
});

test('dump reports the detected rows', () => {
  const report = open().eval(script('dump'));
  assert.equal(report.rows, 1);
  assert.equal(report.priceBoxes, 1);
});

test('dump lists overlaps and keeps inlined images out of the html', () => {
  const window = open();
  render(window, '12,34€');
  const report = JSON.parse(JSON.stringify(window.eval(script('dump'))));
  assert.equal(report.badges, 1);
  assert.deepEqual(report.overlaps, []);
  assert.ok(!report.priceHtml.includes('base64'));
});

test('render shows the review percentage in place of the label', () => {
  const window = open();
  render(window, '12,34€');
  const span = window.document.querySelector('span[title*="évaluations"]');
  assert.equal(span.textContent, '96 %');
  render(window, '12,34€');
  assert.equal(span.textContent, '96 %');
});

test('render keeps the height of the struck price above the IG price', () => {
  const window = open();
  render(window, '12,34€');
  const [badge] = badgeOf(window);
  const column = badge.lastElementChild;
  assert.equal(column.children.length, 2);
  assert.equal(column.firstElementChild.textContent, '');
  assert.equal(column.lastElementChild.textContent, '12,34€');
});

test('render leaves the review label alone without an IG price', () => {
  const window = open();
  render(window, undefined);
  const span = window.document.querySelector('span[title*="évaluations"]');
  assert.equal(span.textContent, 'extrêmement positives');
});

test('render shows a dimmed out-of-stock label instead of the price', () => {
  const window = open();
  window.document.documentElement.lang = 'fr';
  render(window, '0,00€', false);
  const [badge] = badgeOf(window);
  assert.equal(badge.textContent, 'Hors stock');
  assert.equal(badge.style.opacity, '0.55');
});

test('render shows a dimmed unavailable label for a game without offer', () => {
  const window = open();
  window.document.documentElement.lang = 'fr';
  const prices = { 1336490: { text: '', inStock: false, unavailable: true } };
  window.eval(script('render', { logo: LOGO, prices }));
  const [badge] = badgeOf(window);
  assert.equal(badge.textContent, 'Indisponible');
  assert.equal(badge.style.opacity, '0.55');
});

test('render uses English for the out-of-stock label by default', () => {
  const window = open();
  render(window, '0,00€', false);
  assert.equal(badgeOf(window)[0].textContent, 'Out of stock');
});

test('render swaps the badge when a game goes back in stock', () => {
  const window = open();
  render(window, '0,00€', false);
  render(window, '9,99€');
  assert.equal(badgeOf(window).length, 1);
  assert.equal(badgeOf(window)[0].textContent, '9,99€');
});

test('scan step reports the rendered rows and the end of the list', () => {
  const window = open();
  const report = JSON.parse(JSON.stringify(window.eval(script('scan_step'))));
  assert.equal(report.atEnd, true);
  assert.deepEqual(report.rows, [{ appId: 1336490, title: 'Against the Storm' }]);
});

const take = (window) =>
  JSON.parse(JSON.stringify(window.eval(script('take_refresh'))));
const dialogOf = (window) => window.document.querySelector('[data-dig-dialog]');
const pressButton = (window, index) =>
  dialogOf(window).querySelectorAll('button')[index].click();

test('clicking the logo asks for confirmation without refreshing yet', () => {
  const window = open();
  render(window, '12,34€');
  badgeOf(window)[0].querySelector('img').click();
  assert.match(dialogOf(window).textContent, /Against the Storm/);
  assert.deepEqual(take(window), []);
});

test('confirming the dialog queues a refresh request for that game', () => {
  const window = open();
  render(window, '12,34€');
  badgeOf(window)[0].querySelector('img').click();
  pressButton(window, 1);
  assert.equal(dialogOf(window), null);
  assert.deepEqual(take(window), [1336490]);
  assert.deepEqual(take(window), []);
});

test('cancelling the dialog queues nothing', () => {
  const window = open();
  render(window, '12,34€');
  badgeOf(window)[0].querySelector('img').click();
  pressButton(window, 0);
  assert.equal(dialogOf(window), null);
  assert.deepEqual(take(window), []);
});

const BARE_ROW =
  '<div data-rfd-draggable-id="WishlistItem-1245620-1"><a href="https://store.steampowered.com/app/1245620/Elden_Ring">Elden Ring</a>' +
  '<div class="host"><div class="price">59,99€</div></div></div>';

function openBare() {
  return new JSDOM(`<body>${BARE_ROW}</body>`, { runScripts: 'outside-only' }).window;
}

test('extract also reads rows that have no discount box', () => {
  const { rows } = openBare().eval(script('extract'));
  assert.equal(JSON.parse(JSON.stringify(rows))[0].appId, 1245620);
});

test('render adds the badge on a full-price row without a discount box', () => {
  const window = openBare();
  window.eval(script('render', { logo: LOGO, prices: { 1245620: { text: '39,99€', inStock: true } } }));
  const [badge] = window.document.querySelectorAll('[data-dig-badge]');
  assert.equal(badge.textContent, '39,99€');
  assert.equal(badge.querySelectorAll('img').length, 1);
});

test('render lays the badge out in a row even when the price column is vertical', () => {
  const window = openBare();
  window.eval(script('render', { logo: LOGO, prices: { 1245620: { text: '39,99€', inStock: true } } }));
  const [badge] = window.document.querySelectorAll('[data-dig-badge]');
  assert.equal(badge.style.display, 'flex');
  assert.equal(badge.style.flexDirection, 'row');
  assert.equal(badge.style.alignItems, 'center');
});

test('render never draws a logo taller than the cap', () => {
  const window = openBare();
  window.document.querySelectorAll('*').forEach((node) => {
    node.getBoundingClientRect = () => ({ height: 120, width: 80, top: 0, left: 0, right: 80, bottom: 120 });
  });
  window.eval(script('render', { logo: LOGO, prices: { 1245620: { text: '39,99€', inStock: true } } }));
  const image = window.document.querySelector('[data-dig-badge] img');
  assert.equal(image.style.height, '40px');
});

const PLAIN = FIXTURE.replace(/ data-rfd-[a-z-]+="[^"]*"/g, '');

function openPlain() {
  return new JSDOM(`<body>${PLAIN}</body>`, { runScripts: 'outside-only' }).window;
}

test('the fixture without drag attributes really has none', () => {
  assert.equal(PLAIN.includes('data-rfd'), false);
});

test('extract finds rows even when the list is not in drag-and-drop order', () => {
  const { rows } = openPlain().eval(script('extract'));
  assert.deepEqual(JSON.parse(JSON.stringify(rows)), [
    { appId: 1336490, title: 'Against the Storm' },
  ]);
});

test('render mounts the badge on a row without drag attributes', () => {
  const window = openPlain();
  const count = window.eval(script('render', { logo: LOGO, prices: { 1336490: { text: '12,34€', inStock: true } } }));
  assert.equal(count, 1);
  assert.equal(badgeOf(window).length, 1);
});

test('extract reports a badged row without drag attributes', () => {
  const window = openPlain();
  window.eval(script('render', { logo: LOGO, prices: { 1336490: { text: '12,34€', inStock: true } } }));
  const { badged } = window.eval(script('extract'));
  assert.deepEqual(JSON.parse(JSON.stringify(badged)), [1336490]);
});

test('a row is not counted twice for its image, title and price links', () => {
  const { rows } = openPlain().eval(script('extract'));
  assert.equal(rows.length, 1);
});
