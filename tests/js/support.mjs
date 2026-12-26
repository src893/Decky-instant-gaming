import { readFileSync, readdirSync } from 'node:fs';
import ts from 'typescript';

/** Imports a TypeScript module that has no imports of its own, without a build. */
export async function loadTs(path) {
  const source = readFileSync(path, 'utf8');
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
  });
  return import(`data:text/javascript;base64,${Buffer.from(outputText).toString('base64')}`);
}

const LOCALES_DIR = 'py_modules/decky_ig/assets/locales';
// Mirrors LANGUAGE_TAGS of the backend (domain/locale.py); a Python test keeps that one complete.
const PAGE_TAGS = {
  english: 'en', german: 'de', french: 'fr', italian: 'it', koreana: 'ko', spanish: 'es',
  schinese: 'zh-cn', tchinese: 'zh-tw', russian: 'ru', thai: 'th', japanese: 'ja',
  portuguese: 'pt', polish: 'pl', danish: 'da', dutch: 'nl', finnish: 'fi', norwegian: 'no',
  swedish: 'sv', hungarian: 'hu', czech: 'cs', romanian: 'ro', turkish: 'tr',
  brazilian: 'pt-br', bulgarian: 'bg', greek: 'el', arabic: 'ar', ukrainian: 'uk',
  latam: 'es-419', vietnamese: 'vi',
};

/** The `const PAGE_TEXT = ...` line the backend puts in front of every injected script. */
export function pageTextPrelude() {
  const texts = {};
  for (const file of readdirSync(LOCALES_DIR)) {
    const { page } = JSON.parse(readFileSync(`${LOCALES_DIR}/${file}`, 'utf8'));
    texts[PAGE_TAGS[file.replace('.json', '')]] = page;
  }
  return `const PAGE_TEXT = ${JSON.stringify(texts)};`;
}
