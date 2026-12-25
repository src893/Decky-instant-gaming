import { Navigation, Router } from "@decky/ui";

const STORE_ROUTE = "steamweb";
const STORE_HOST = "store.steampowered.com";
const QAM_DELAY_MS = 600;

export interface ReturnPoint {
  route: string | null;
  storeUrl: string | null;
}

function isStoreUrl(value: string | undefined): value is string {
  if (!value) return false;
  try {
    const { protocol, hostname } = new URL(value);
    return protocol === "https:" && hostname === STORE_HOST;
  } catch {
    return false;
  }
}

export function currentPoint(): ReturnPoint {
  const window = Router.WindowStore?.GamepadUIMainWindowInstance;
  const url = window?.GetStoreBrowser?.()?.m_URL;
  return {
    route: window?.m_locationPathname ?? null,
    storeUrl: isStoreUrl(url) ? url : null,
  };
}

export function returnTo({ route, storeUrl }: ReturnPoint): void {
  if (storeUrl && route?.includes(STORE_ROUTE)) Navigation.NavigateToSteamWeb(storeUrl);
  else if (route) Navigation.Navigate(route);
  else Navigation.NavigateToLibraryTab();
}

export function reopenQuickAccess(): void {
  setTimeout(() => Navigation.OpenQuickAccessMenu(), QAM_DELAY_MS);
}
