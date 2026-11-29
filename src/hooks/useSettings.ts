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
    void backend.getSettings().then(setSettings);
  }, []);

  const update = useCallback(async (changes: Partial<Settings>) => {
    setSettings(await backend.updateSettings(changes));
  }, []);

  return { settings, update };
}
