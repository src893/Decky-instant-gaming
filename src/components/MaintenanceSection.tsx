import { PanelSection } from "@decky/ui";
import { backend } from "../backend/api";
import type { Messages } from "../i18n/messages";
import { ActionButton } from "./ActionButton";

interface Props {
  messages: Messages;
}

export function MaintenanceSection({ messages }: Props) {
  const failure = messages.failed;
  return (
    <PanelSection title={messages.maintenance}>
      <ActionButton
        label={messages.clearCache}
        success={messages.cacheCleared}
        failure={failure}
        run={backend.clearCache}
      />
      <ActionButton
        label={messages.resetLogs}
        success={messages.logsReset}
        failure={failure}
        run={backend.resetLogs}
      />
      <ActionButton
        label={messages.dumpLayout}
        success={messages.layoutDumped}
        failure={failure}
        run={backend.dumpPriceBlock}
      />
    </PanelSection>
  );
}
