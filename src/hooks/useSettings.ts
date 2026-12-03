import { useCallback, useEffect, useState } from "react";
import { backend } from "../backend/api";
import { DEFAULT_SETTINGS, type Settings } from "../domain/settings";

export interface SettingsHandle {
  settings: Settings;
  update: (changes: Partial<Settings>) => Promise<void>;
}

export function useSettings(): SettingsHandle {
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);

  useEffect(() => {
    let mounted = true;
    backend
      .getSettings()
      .then((loaded) => mounted && setSettings(loaded))
      .catch(() => undefined);
    return () => {
      mounted = false;
    };
  }, []);

  const update = useCallback(async (changes: Partial<Settings>) => {
    try {
      setSettings(await backend.updateSettings(changes));
    } catch {
      setSettings(await backend.getSettings().catch(() => DEFAULT_SETTINGS));
    }
  }, []);

  return { settings, update };
}
