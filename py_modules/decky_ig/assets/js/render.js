function logoSize(priceBox) {
  const height = Math.round(priceBox.getBoundingClientRect().height) || FALLBACK_SIZE;
  return Math.min(height, MAX_LOGO);
}

function buildLogo(size, onClick) {
  const image = document.createElement('img');
  image.alt = '';
  image.src = payload.logo;
  image.style.cssText = `width:${size}px;height:${size}px;flex:none;object-fit:contain;cursor:pointer;`;
  image.addEventListener('click', onClick);
  return image;
}

function blank(child) {
  const height = child.getBoundingClientRect().height;
  child.textContent = '';
  if (height) child.style.height = `${height}px`;
}

function trimColumn(column, text) {
  const price = column.lastElementChild || column;
  [...column.children].filter((child) => child !== price).forEach(blank);
  price.textContent = text;
}

function swapLead(badge, lead, size, onClick) {
  const logo = payload.logo ? buildLogo(size, onClick) : null;
  if (lead && logo) lead.replaceWith(logo);
  else if (lead) lead.remove();
  else if (logo) badge.prepend(logo);
}

function buildBadge(priceBox, text, inStock, onClick) {
  const badge = priceBox.cloneNode(true);
  const lead = badge.children.length > 1 ? badge.firstElementChild : null;
  trimColumn(badge.lastElementChild ?? badge, text);
  swapLead(badge, lead, logoSize(priceBox), onClick);
  badge.removeAttribute('role');
  badge.setAttribute('aria-label', `Instant Gaming ${text}`);
  badge.setAttribute(BADGE_ATTR, badgeKey(text));
  badge.style.cssText += `display:flex;flex-direction:row;align-items:center;margin-left:${GAP}px;align-self:center;`;
  if (!inStock) badge.style.opacity = DIMMED;
  return badge;
}

function placeBadge(priceBox, badge) {
  const anchor = priceBox.closest('a') ?? priceBox;
  anchor.parentElement.style.cssText +=
    'display:flex;align-items:center;justify-content:flex-end;';
  anchor.after(badge);
}

function showPercent(row) {
  const span = [...row.querySelectorAll('span[title]')].find(
    (item) => !item.children.length && PERCENT.test(item.title),
  );
  if (!span) return;
  const text = `${PERCENT.exec(span.title)[1]}\u00a0%`;
  if (span.textContent !== text) span.textContent = text;
}

function labelOf(entry) {
  if (entry.unavailable) return pageText().unavailable;
  return entry.inStock ? entry.text : stockLabel();
}

function badgeKey(text) {
  return `${LAYOUT_VERSION}:${text}`;
}

function mount({ row, priceBox }) {
  const entry = payload.prices[appIdOf(row)];
  const current = row.querySelector(`[${BADGE_ATTR}]`);
  if (!entry) return current?.remove();
  const text = labelOf(entry);
  showPercent(row);
  if (current?.getAttribute(BADGE_ATTR) === badgeKey(text)) return;
  current?.remove();
  const onClick = () => confirmRefresh(titleOf(row), () => requestRefresh(appIdOf(row)));
  placeBadge(priceBox, buildBadge(priceBox, text, entry.inStock, onClick));
}

findRows().forEach(mount);
return findRows().length;
