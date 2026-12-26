const LANGUAGE_ALIASES = {
  zh: 'zh-cn',
  'zh-hans': 'zh-cn',
  'zh-sg': 'zh-cn',
  'zh-hant': 'zh-tw',
  'zh-hk': 'zh-tw',
  'zh-mo': 'zh-tw',
  nb: 'no',
  nn: 'no',
  'es-mx': 'es-419',
  'es-ar': 'es-419',
  'es-cl': 'es-419',
  'es-co': 'es-419',
  'es-pe': 'es-419',
  'es-ve': 'es-419',
  'es-us': 'es-419',
};

function pageText() {
  const lang = (document.documentElement.lang || navigator.language || 'en').toLowerCase();
  const primary = lang.split('-')[0];
  const candidates = [lang, LANGUAGE_ALIASES[lang], primary, LANGUAGE_ALIASES[primary]];
  return PAGE_TEXT[candidates.find((key) => key && PAGE_TEXT[key])] ?? PAGE_TEXT.en;
}
