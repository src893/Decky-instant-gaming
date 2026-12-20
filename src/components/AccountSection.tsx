import { ButtonItem, Field, PanelSection, PanelSectionRow } from "@decky/ui";
import type { AccountHandle } from "../hooks/useAccount";
import type { Messages } from "../i18n/messages";
import { AccountNotice } from "./AccountNotice";

interface Props extends AccountHandle {
  messages: Messages;
}

export function AccountSection({ status, connect, dismiss, messages }: Props) {
  return (
    <PanelSection title={messages.account}>
      {status.notice && <AccountNotice messages={messages} onDismiss={() => void dismiss()} />}
      {status.currency && (
        <PanelSectionRow>
          <Field label={messages.accountCurrency}>{status.currency}</Field>
        </PanelSectionRow>
      )}
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={() => void connect()}>
          {status.currency ? messages.openAccountSettings : messages.connectInstantGaming}
        </ButtonItem>
      </PanelSectionRow>
    </PanelSection>
  );
}
