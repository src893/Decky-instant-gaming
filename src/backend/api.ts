import { callable } from "@decky/api";
import type { Catalog } from "../i18n/messages";
import type { AccountStatus } from "../domain/account";
import type { ScanReport } from "../domain/scan";
import type { Settings } from "../domain/settings";

interface Backend {
  getMessages(language: string): Promise<Partial<Catalog>>;
  getSettings(): Promise<Settings>;
  updateSettings(changes: Partial<Settings>): Promise<Settings>;
  clearCache(): Promise<void>;
  resetLogs(): Promise<void>;
  scanWishlist(): Promise<ScanReport>;
  dumpPriceBlock(): Promise<number>;
  accountStatus(): Promise<AccountStatus>;
  dismissAccountNotice(): Promise<void>;
  connectAccount(): Promise<AccountStatus>;
  followAccount(): Promise<AccountStatus>;
}

export const backend: Backend = {
  getMessages: callable<[string], Partial<Catalog>>("get_messages"),
  getSettings: callable<[], Settings>("get_settings"),
  updateSettings: callable<[Partial<Settings>], Settings>("update_settings"),
  clearCache: callable<[], void>("clear_cache"),
  resetLogs: callable<[], void>("reset_logs"),
  scanWishlist: callable<[], ScanReport>("scan_wishlist"),
  dumpPriceBlock: callable<[], number>("dump_price_block"),
  accountStatus: callable<[], AccountStatus>("account_status"),
  dismissAccountNotice: callable<[], void>("dismiss_account_notice"),
  connectAccount: callable<[], AccountStatus>("connect_account"),
  followAccount: callable<[], AccountStatus>("follow_account"),
};
