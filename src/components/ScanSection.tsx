import { PanelSection } from "@decky/ui";
import { backend } from "../backend/api";
import type { ScanReport } from "../domain/scan";
import type { Messages } from "../i18n/messages";
import { ActionButton } from "./ActionButton";

interface Props {
  messages: Messages;
}

export function ScanSection({ messages }: Props) {
  const done = (result: unknown) => {
    const { total, matched } = result as ScanReport;
    return messages.scanDone(total, matched);
  };
  return (
    <PanelSection>
      <ActionButton
        label={messages.scan}
        success={done}
        failure={messages.failed}
        run={backend.scanWishlist}
      />
    </PanelSection>
  );
}
