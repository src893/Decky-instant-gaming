import { PanelSection } from "@decky/ui";
import { TTL_HOURS } from "../domain/settings";
import type { SettingsHandle } from "../hooks/useSettings";
import type { Messages } from "../i18n/messages";
import { ChoiceDropdown } from "./ChoiceDropdown";
import { EnableToggle } from "./EnableToggle";

interface Props extends SettingsHandle {
  messages: Messages;
}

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
    </PanelSection>
  );
}
