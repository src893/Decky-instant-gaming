import { callable } from "@decky/api";
import type { ScanReport } from "../domain/scan";
import type { Settings } from "../domain/settings";

export interface Backend {
  getSettings(): Promise<Settings>;
  updateSettings(changes: Partial<Settings>): Promise<Settings>;
  clearCache(): Promise<void>;
  resetLogs(): Promise<void>;
  scanWishlist(): Promise<ScanReport>;
  dumpPriceBlock(): Promise<number>;
}

export const backend: Backend = {
  getSettings: callable<[], Settings>("get_settings"),
  updateSettings: callable<[Partial<Settings>], Settings>("update_settings"),
  clearCache: callable<[], void>("clear_cache"),
  resetLogs: callable<[], void>("reset_logs"),
  scanWishlist: callable<[], ScanReport>("scan_wishlist"),
  dumpPriceBlock: callable<[], number>("dump_price_block"),
};
