import { fill, ttlLabel } from "./format";
import { localeTag, type SteamLanguage } from "./languages";
import type { Catalog, Messages } from "./messages";

export function messagesFor(catalog: Catalog, language: SteamLanguage): Messages {
  const { scanDone, ...texts } = catalog;
  const tag = localeTag(language);
  return {
    ...texts,
    ttlOption: (hours) => ttlLabel(hours, tag),
    scanDone: (total, matched) => fill(scanDone, { total, matched }),
  };
}
