function intersects(a, b) {
  return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
}

function isOutside(element, badge) {
  return !element.children.length && !badge.contains(element) && element.textContent.trim();
}

function overlapsOf(row, badge) {
  if (!badge) return [];
  const area = badge.getBoundingClientRect();
  return [...row.querySelectorAll('*')]
    .filter((element) => isOutside(element, badge))
    .filter((element) => intersects(element.getBoundingClientRect(), area))
    .map((element) => element.textContent.trim());
}

const MAX_HTML_LENGTH = 4000;

function compactHtml(element) {
  return element.outerHTML
    .replace(/src="data:[^"]*"/g, 'src="data:..."')
    .slice(0, MAX_HTML_LENGTH);
}

function stylesOf(badge) {
  const pick = (node) => {
    const style = getComputedStyle(node);
    const box = node.getBoundingClientRect();
    return {
      display: style.display,
      direction: style.flexDirection,
      align: style.alignItems,
      height: Math.round(box.height),
      top: Math.round(box.top),
    };
  };
  return { badge: pick(badge), parent: pick(badge.parentElement) };
}

const [first] = findRows();
const bare = allRows().find(
  (row) => !row.querySelector(SELECTORS.priceBox) && row.querySelector(`[${BADGE_ATTR}]`),
);
const bareBadge = bare?.querySelector(`[${BADGE_ATTR}]`);
const bareHost = bareBadge?.parentElement?.parentElement;
const badge = first?.row.querySelector(`[${BADGE_ATTR}]`);
const host = first?.priceBox.closest('a')?.parentElement?.parentElement;
return {
  url: location.href,
  rows: findRows().length,
  rowAnchors: rowElements().length,
  priceBoxes: document.querySelectorAll(SELECTORS.priceBox).length,
  badges: document.querySelectorAll(`[${BADGE_ATTR}]`).length,
  rowWidth: first ? Math.round(first.row.getBoundingClientRect().width) : 0,
  badgeWidth: badge ? Math.round(badge.getBoundingClientRect().width) : 0,
  overlaps: first ? overlapsOf(first.row, badge) : [],
  priceHtml: host ? compactHtml(host) : '',
  bareHostHtml: bareHost ? compactHtml(bareHost) : '',
  bareStyles: bareBadge ? stylesOf(bareBadge) : null,
};
