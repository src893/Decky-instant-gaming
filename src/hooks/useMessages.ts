import { useEffect, useState } from "react";
import { backend } from "../backend/api";
import { ENGLISH } from "../i18n/english";
import { messagesFor } from "../i18n";
import type { Catalog, Messages } from "../i18n/messages";
import { useSteamLanguage } from "./useSteamLanguage";

export function useMessages(): Messages {
  const language = useSteamLanguage();
  const [catalog, setCatalog] = useState<Catalog>(ENGLISH);

  useEffect(() => {
    backend
      .getMessages(language)
      .then((texts) => setCatalog({ ...ENGLISH, ...texts }))
      .catch(() => setCatalog(ENGLISH));
  }, [language]);

  return messagesFor(catalog, language);
}
