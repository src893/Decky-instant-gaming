import { useAccount } from "../hooks/useAccount";
import { useSettings } from "../hooks/useSettings";
import { useMessages } from "../hooks/useMessages";
import { AccountSection } from "./AccountSection";
import { MaintenanceSection } from "./MaintenanceSection";
import { ScanSection } from "./ScanSection";
import { SettingsSection } from "./SettingsSection";

export function QamPanel() {
  const handle = useSettings();
  const account = useAccount();
  const messages = useMessages();
  return (
    <>
      <SettingsSection {...handle} messages={messages} />
      <ScanSection messages={messages} />
      <AccountSection {...account} messages={messages} />
      <MaintenanceSection messages={messages} />
    </>
  );
}
