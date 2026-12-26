const SELECTORS = {
  row: '[data-rfd-draggable-id^="WishlistItem-"]',
  appLink: 'a[href*="/app/"]',
  priceBox: 'a[href*="/app/"] > [role="link"]',
};
const ROW_ID = /^WishlistItem-(\d+)-/;
const APP_PATH = /\/app\/(\d+)/;
const BADGE_ATTR = 'data-dig-badge';
const FALLBACK_SIZE = 48;
const GAP = 16;
const LAYOUT_VERSION = 10;
const MAX_LOGO = 40;
const DIALOG_ATTR = 'data-dig-dialog';
const DIMMED = '0.55';
const SCROLL_STEP = 0.8;
const PERCENT = /(\d+)\s*%/;
const PRICE_TEXT = /\d[\d\s.,]*\s?€|€\s?\d/;

function appIdOf(row) {
  const dragged = ROW_ID.exec(row.getAttribute('data-rfd-draggable-id') ?? '');
  const href = row.querySelector(SELECTORS.appLink)?.getAttribute('href') ?? '';
  const match = dragged ?? APP_PATH.exec(href);
  return match ? Number(match[1]) : null;
}

function isTitleLink(link) {
  return link.textContent.trim() !== '' && !link.querySelector('[role="link"]');
}

function titleOf(row) {
  const link = [...row.querySelectorAll(SELECTORS.appLink)].find(isTitleLink);
  return link ? link.textContent.trim() : null;
}

function isOwnPrice(leaf) {
  return !leaf.children.length && !leaf.closest(`[${BADGE_ATTR}]`) && PRICE_TEXT.test(leaf.textContent);
}

function barePriceBox(row) {
  const leaves = [...row.querySelectorAll('*')].filter(isOwnPrice);
  return leaves.at(-1)?.parentElement ?? null;
}

function describeRow(row) {
  return { row, priceBox: row.querySelector(SELECTORS.priceBox) ?? barePriceBox(row) };
}

function rowAroundTitle(title) {
  let node = title.parentElement;
  while (node && node !== document.body) {
    if (node.querySelectorAll(SELECTORS.appLink).length > 1) return node;
    node = node.parentElement;
  }
  return null;
}

function rowAroundBadge(badge) {
  const dragged = badge.closest(SELECTORS.row);
  if (dragged) return dragged;
  let node = badge.parentElement;
  while (node && node !== document.body) {
    if ([...node.querySelectorAll(SELECTORS.appLink)].some(isTitleLink)) return node;
    node = node.parentElement;
  }
  return null;
}

function rowElements() {
  const dragged = [...document.querySelectorAll(SELECTORS.row)];
  if (dragged.length) return dragged;
  const titles = [...document.querySelectorAll(SELECTORS.appLink)].filter(isTitleLink);
  return [...new Set(titles.map(rowAroundTitle).filter(Boolean))];
}

function allRows() {
  return rowElements().filter((row) => appIdOf(row) !== null);
}

function findRows() {
  return rowElements()
    .map(describeRow)
    .filter(({ row, priceBox }) => priceBox && appIdOf(row) !== null);
}

function extractRows() {
  return allRows().map((row) => ({ appId: appIdOf(row), title: titleOf(row) }));
}

function badgedIds() {
  return [...document.querySelectorAll(`[${BADGE_ATTR}]`)]
    .map((badge) => rowAroundBadge(badge))
    .filter(Boolean)
    .map(appIdOf)
    .filter((appId) => appId !== null);
}

function requestRefresh(appId) {
  window.__digRefresh = [...(window.__digRefresh ?? []), appId];
}

function stockLabel() {
  return pageText().outOfStock;
}

const MAX_Z_INDEX = 2147483647;
const OVERLAY_CSS =
  `position:fixed;inset:0;z-index:${MAX_Z_INDEX};display:flex;align-items:center;` +
  'justify-content:center;background:rgba(0,0,0,.65);';
const PANEL_CSS =
  'min-width:320px;max-width:480px;padding:24px;border-radius:4px;background:#23262e;' +
  'color:#dcdedf;font-size:16px;box-shadow:0 8px 32px rgba(0,0,0,.6);';
const BUTTONS_CSS = 'display:flex;gap:12px;justify-content:flex-end;margin-top:24px;';

function dialogButton(label, primary, onClick) {
  const button = document.createElement('button');
  button.textContent = label;
  button.tabIndex = 0;
  const colors = primary ? 'background:#1a9fff;color:#fff;' : 'background:#3d4450;color:#dcdedf;';
  button.style.cssText = `${colors}border:0;border-radius:2px;padding:10px 20px;font-size:15px;cursor:pointer;`;
  button.addEventListener('click', onClick);
  return button;
}

function closeDialog() {
  document.querySelector(`[${DIALOG_ATTR}]`)?.remove();
}

function buildPanel(title, texts, onYes) {
  const panel = document.createElement('div');
  panel.style.cssText = PANEL_CSS;
  const question = document.createElement('div');
  question.textContent = `${texts.ask}\n${title ?? ''}`;
  question.style.whiteSpace = 'pre-line';
  const buttons = document.createElement('div');
  buttons.style.cssText = BUTTONS_CSS;
  const accept = () => {
    closeDialog();
    onYes();
  };
  buttons.append(dialogButton(texts.no, false, closeDialog), dialogButton(texts.yes, true, accept));
  panel.append(question, buttons);
  return panel;
}

function confirmRefresh(title, onYes) {
  closeDialog();
  const overlay = document.createElement('div');
  overlay.setAttribute(DIALOG_ATTR, '');
  overlay.style.cssText = OVERLAY_CSS;
  overlay.addEventListener('click', (event) => event.target === overlay && closeDialog());
  overlay.append(buildPanel(title, pageText(), onYes));
  document.body.append(overlay);
  overlay.querySelector('button')?.focus();
}

function scroller() {
  let node = rowElements()[0]?.parentElement;
  while (node && node !== document.body) {
    const scrollable = node.scrollHeight > node.clientHeight + 1;
    if (scrollable && /(auto|scroll)/.test(getComputedStyle(node).overflowY)) return node;
    node = node.parentElement;
  }
  return document.scrollingElement ?? document.documentElement;
}
