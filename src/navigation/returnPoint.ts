import { Navigation, Router } from "@decky/ui";

const STORE_ROUTE = "steamweb";
const STORE_HOST = "https://store.steampowered.com";
const QAM_DELAY_MS = 600;

export interface ReturnPoint {
  route: string | null;
  storeUrl: string | null;
}

export function currentPoint(): ReturnPoint {
  const window = Router.WindowStore?.GamepadUIMainWindowInstance;
  const url = window?.GetStoreBrowser?.()?.m_URL;
  return {
    route: window?.m_locationPathname ?? null,
    storeUrl: url?.startsWith(STORE_HOST) ? url : null,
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
