import { DialogButton, PanelSectionRow } from "@decky/ui";
import type { Messages } from "../i18n/messages";

const BLUE = "#1a9fff";

interface Props {
  messages: Messages;
  onDismiss: () => void;
}

export function AccountNotice({ messages, onDismiss }: Props) {
  return (
    <PanelSectionRow>
      <div
        style={{
          border: `1px solid ${BLUE}`,
          borderRadius: 4,
          background: "rgba(26, 159, 255, 0.1)",
          padding: 8,
          fontSize: 12,
          display: "flex",
          flexDirection: "column",
          gap: 8,
        }}
      >
        <span>{messages.accountNotice}</span>
        <DialogButton onClick={onDismiss} style={{ height: 28, padding: "4px 10px", fontSize: 12 }}>
          {messages.dismissNotice}
        </DialogButton>
      </div>
    </PanelSectionRow>
  );
}
