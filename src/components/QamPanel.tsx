import { useSettings } from "../hooks/useSettings";
import { messagesFor } from "../i18n";
import { MaintenanceSection } from "./MaintenanceSection";
import { ScanSection } from "./ScanSection";
import { SettingsSection } from "./SettingsSection";

export function QamPanel() {
  const handle = useSettings();
  const messages = messagesFor(handle.settings.language);
  return (
    <>
      <SettingsSection {...handle} messages={messages} />
      <ScanSection messages={messages} />
      <MaintenanceSection messages={messages} />
    </>
  );
}
