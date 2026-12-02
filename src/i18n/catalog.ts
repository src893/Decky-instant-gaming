import type { SteamLanguage } from "./languages";
import type { Catalog } from "./messages";
import english from "./locales/english.json";
import german from "./locales/german.json";
import french from "./locales/french.json";
import italian from "./locales/italian.json";
import koreana from "./locales/koreana.json";
import spanish from "./locales/spanish.json";
import schinese from "./locales/schinese.json";
import tchinese from "./locales/tchinese.json";
import russian from "./locales/russian.json";
import thai from "./locales/thai.json";
import japanese from "./locales/japanese.json";
import portuguese from "./locales/portuguese.json";
import polish from "./locales/polish.json";
import danish from "./locales/danish.json";
import dutch from "./locales/dutch.json";
import finnish from "./locales/finnish.json";
import norwegian from "./locales/norwegian.json";
import swedish from "./locales/swedish.json";
import hungarian from "./locales/hungarian.json";
import czech from "./locales/czech.json";
import romanian from "./locales/romanian.json";
import turkish from "./locales/turkish.json";
import brazilian from "./locales/brazilian.json";
import bulgarian from "./locales/bulgarian.json";
import greek from "./locales/greek.json";
import arabic from "./locales/arabic.json";
import ukrainian from "./locales/ukrainian.json";
import latam from "./locales/latam.json";
import vietnamese from "./locales/vietnamese.json";

const CATALOGS: Readonly<Record<SteamLanguage, Catalog>> = {
  english,
  german,
  french,
  italian,
  koreana,
  spanish,
  schinese,
  tchinese,
  russian,
  thai,
  japanese,
  portuguese,
  polish,
  danish,
  dutch,
  finnish,
  norwegian,
  swedish,
  hungarian,
  czech,
  romanian,
  turkish,
  brazilian,
  bulgarian,
  greek,
  arabic,
  ukrainian,
  latam,
  vietnamese,
};

export function catalogFor(language: SteamLanguage): Catalog {
  return CATALOGS[language];
}
