import type { Language } from "../domain/settings";
import { en } from "./en";
import { fr } from "./fr";
import type { Messages } from "./messages";

const CATALOGS: Record<Language, Messages> = { en, fr };

export function messagesFor(language: Language): Messages {
  return CATALOGS[language];
}
