// Only the app ids leave the page: the token userdata carries stays here.
async function fetchWishlist() {
  const reply = await fetch('/dynamicstore/userdata/', { credentials: 'include' });
  if (!reply.ok) return null;
  const ids = (await reply.json()).rgWishlist;
  return Array.isArray(ids) ? ids.filter(Number.isInteger) : null;
}

return fetchWishlist().catch(() => null);
