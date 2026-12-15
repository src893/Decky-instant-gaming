const CONFIG = '#application_config';

function readConfig(html) {
  const node = new DOMParser().parseFromString(html, 'text/html').querySelector(CONFIG);
  try {
    return JSON.parse(node?.getAttribute('data-config') ?? 'null');
  } catch (error) {
    return null;
  }
}

async function fetchAccount() {
  const reply = await fetch('/account/', { credentials: 'include' });
  return reply.ok ? readConfig(await reply.text()) : null;
}

return fetchAccount()
  .then((config) => (config ? { country: config.COUNTRY, language: config.LANGUAGE } : null))
  .catch(() => null);
