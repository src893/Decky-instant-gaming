import { useAccount } from "../hooks/useAccount";
import { useSettings } from "../hooks/useSettings";
import { useSteamLanguage } from "../hooks/useSteamLanguage";
import { messagesFor } from "../i18n";
import { AccountSection } from "./AccountSection";
import { MaintenanceSection } from "./MaintenanceSection";
import { ScanSection } from "./ScanSection";
import { SettingsSection } from "./SettingsSection";

export function QamPanel() {
  const handle = useSettings();
  const account = useAccount();
  const messages = messagesFor(useSteamLanguage());
  return (
    <>
      <SettingsSection {...handle} messages={messages} />
      <ScanSection messages={messages} />
      <AccountSection {...account} messages={messages} />
      <MaintenanceSection messages={messages} />
    </>
  );
}
