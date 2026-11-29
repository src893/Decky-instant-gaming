import { PanelSection } from "@decky/ui";
import { LANGUAGES, TTL_HOURS, type Settings } from "../domain/settings";
import type { SettingsHandle } from "../hooks/useSettings";
import type { Messages } from "../i18n/messages";
import { ChoiceDropdown } from "./ChoiceDropdown";
import { EnableToggle } from "./EnableToggle";

interface Props extends SettingsHandle {
  messages: Messages;
}

const LANGUAGE_NAMES: Record<Settings["language"], string> = {
  en: "English",
  fr: "Français",
};

export function SettingsSection({ settings, update, messages }: Props) {
  return (
    <PanelSection>
      <EnableToggle
        label={messages.enable}
        description={messages.enableHint}
        checked={settings.enabled}
        onChange={(enabled) => void update({ enabled })}
      />
      <ChoiceDropdown
        label={messages.ttl}
        value={settings.ttl_hours}
        choices={TTL_HOURS}
        describe={messages.ttlOption}
        onChange={(ttl_hours) => void update({ ttl_hours })}
      />
      <ChoiceDropdown
        label={messages.language}
        value={settings.language}
        choices={LANGUAGES}
        describe={(code) => LANGUAGE_NAMES[code]}
        onChange={(language) => void update({ language })}
      />
    </PanelSection>
  );
}
