import { catalogFor } from "./catalog";
import { fill, ttlLabel } from "./format";
import { localeTag, type SteamLanguage } from "./languages";
import type { Messages } from "./messages";

export function messagesFor(language: SteamLanguage): Messages {
  const { scanDone, ...texts } = catalogFor(language);
  const tag = localeTag(language);
  return {
    ...texts,
    ttlOption: (hours) => ttlLabel(hours, tag),
    scanDone: (total, matched) => fill(scanDone, { total, matched }),
  };
}
