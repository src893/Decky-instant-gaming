import { Navigation } from "@decky/ui";
import { useCallback, useEffect, useState } from "react";
import { backend } from "../backend/api";
import { type AccountStatus, NO_ACCOUNT } from "../domain/account";
import { currentPoint, reopenQuickAccess, returnTo } from "../navigation/returnPoint";

const SETTINGS_URL = "https://www.instant-gaming.com/en/settings/";

export interface AccountHandle {
  status: AccountStatus;
  connect: () => Promise<void>;
  dismiss: () => Promise<void>;
}

export function useAccount(): AccountHandle {
  const [status, setStatus] = useState<AccountStatus>(NO_ACCOUNT);

  useEffect(() => {
    backend.accountStatus().then(setStatus).catch(() => undefined);
  }, []);

  const connect = useCallback(async () => {
    const before = status.currency;
    const origin = currentPoint();
    Navigation.CloseSideMenus();
    Navigation.NavigateToExternalWeb(SETTINGS_URL);
    try {
      const next = await (before ? backend.followAccount() : backend.connectAccount());
      setStatus(next);
      if (next.currency !== null && next.currency !== before) returnTo(origin);
    } finally {
      reopenQuickAccess();
    }
  }, [status.currency]);

  const dismiss = useCallback(async () => {
    setStatus((previous) => ({ ...previous, notice: false }));
    await backend.dismissAccountNotice().catch(() => undefined);
  }, []);

  return { status, connect, dismiss };
}
