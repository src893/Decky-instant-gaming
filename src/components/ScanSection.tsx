import { PanelSection } from "@decky/ui";
import { backend } from "../backend/api";
import { parseScanReport } from "../domain/scan";
import type { Messages } from "../i18n/messages";
import { ActionButton } from "./ActionButton";

interface Props {
  messages: Messages;
}

export function ScanSection({ messages }: Props) {
  const done = (result: unknown) => {
    const { total, matched } = parseScanReport(result);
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
