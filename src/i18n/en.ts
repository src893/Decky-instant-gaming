import type { Messages } from "./messages";

export const en: Messages = {
  enable: "Show Instant Gaming prices",
  enableHint: "Adds the price next to the Steam price in your wishlist",
  ttl: "Price refresh delay",
  ttlOption: (hours) =>
    hours >= 72 ? `${hours / 24} days` : hours === 1 ? "1 hour" : `${hours} hours`,
  language: "Language",
  maintenance: "Maintenance",
  scan: "Scan the whole wishlist",
  scanDone: (total, matched) => `${matched} of ${total} games have an Instant Gaming price`,
  clearCache: "Clear price cache",
  cacheCleared: "Price cache cleared",
  resetLogs: "Reset plugin logs",
  logsReset: "Plugin logs reset",
  dumpLayout: "Log wishlist layout",
  layoutDumped: "Layout written to the plugin log",
  failed: "Action failed, check the plugin log",
};
