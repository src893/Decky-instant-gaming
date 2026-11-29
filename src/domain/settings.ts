export type Language = "en" | "fr";

export interface Settings {
  enabled: boolean;
  ttl_hours: number;
  language: Language;
}

export const TTL_HOURS: readonly number[] = [1, 6, 24, 72, 168];
export const LANGUAGES: readonly Language[] = ["en", "fr"];

export const DEFAULT_SETTINGS: Settings = {
  enabled: true,
  ttl_hours: 6,
  language: "en",
};
