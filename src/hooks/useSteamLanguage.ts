import { useEffect, useState } from "react";
import { DEFAULT_LANGUAGE, resolveLanguage, type SteamLanguage } from "../i18n/languages";

async function detectSteamLanguage(): Promise<string | undefined> {
  try {
    return await SteamClient.Settings.GetCurrentLanguage();
  } catch {
    return window.LocalizationManager?.m_rgLocalesToUse?.[0];
  }
}

export function useSteamLanguage(): SteamLanguage {
  const [language, setLanguage] = useState<SteamLanguage>(DEFAULT_LANGUAGE);

  useEffect(() => {
    void detectSteamLanguage().then((name) => setLanguage(resolveLanguage(name)));
  }, []);

  return language;
}
