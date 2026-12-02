export const STEAM_LANGUAGES = [
  { steam: "english", tag: "en" },
  { steam: "german", tag: "de" },
  { steam: "french", tag: "fr" },
  { steam: "italian", tag: "it" },
  { steam: "koreana", tag: "ko" },
  { steam: "spanish", tag: "es" },
  { steam: "schinese", tag: "zh-CN" },
  { steam: "tchinese", tag: "zh-TW" },
  { steam: "russian", tag: "ru" },
  { steam: "thai", tag: "th" },
  { steam: "japanese", tag: "ja" },
  { steam: "portuguese", tag: "pt-PT" },
  { steam: "polish", tag: "pl" },
  { steam: "danish", tag: "da" },
  { steam: "dutch", tag: "nl" },
  { steam: "finnish", tag: "fi" },
  { steam: "norwegian", tag: "nb" },
  { steam: "swedish", tag: "sv" },
  { steam: "hungarian", tag: "hu" },
  { steam: "czech", tag: "cs" },
  { steam: "romanian", tag: "ro" },
  { steam: "turkish", tag: "tr" },
  { steam: "brazilian", tag: "pt-BR" },
  { steam: "bulgarian", tag: "bg" },
  { steam: "greek", tag: "el" },
  { steam: "arabic", tag: "ar" },
  { steam: "ukrainian", tag: "uk" },
  { steam: "latam", tag: "es-419" },
  { steam: "vietnamese", tag: "vi" },
] as const;

export type SteamLanguage = (typeof STEAM_LANGUAGES)[number]["steam"];

export const DEFAULT_LANGUAGE: SteamLanguage = "english";

const ALIASES: Readonly<Record<string, SteamLanguage>> = {
  sc_schinese: "schinese",
};

export function resolveLanguage(name: string | null | undefined): SteamLanguage {
  const key = (name ?? "").trim().toLowerCase();
  const wanted = ALIASES[key] ?? key;
  const found = STEAM_LANGUAGES.find((language) => language.steam === wanted);
  return found ? found.steam : DEFAULT_LANGUAGE;
}

export function localeTag(language: SteamLanguage): string {
  const found = STEAM_LANGUAGES.find((candidate) => candidate.steam === language);
  return found ? found.tag : "en";
}
