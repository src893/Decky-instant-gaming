const CURRENCY = /currency:\s*\{\s*label:\s*"([A-Z]{3})"/;
const SIGNED_IN = /logout|deconnexion|sign.?out/i;

async function readCurrency() {
  const reply = await fetch('/en/settings/', { credentials: 'include' });
  if (!reply.ok) return null;
  const html = await reply.text();
  const found = SIGNED_IN.test(html) ? CURRENCY.exec(html) : null;
  return found ? found[1] : null;
}

return readCurrency().catch(() => null);
