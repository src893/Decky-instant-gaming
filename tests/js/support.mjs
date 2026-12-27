import { readFileSync } from 'node:fs';
import ts from 'typescript';

/** Imports a TypeScript module that has no imports of its own, without a build. */
export async function loadTs(path) {
  const source = readFileSync(path, 'utf8');
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
  });
  return import(`data:text/javascript;base64,${Buffer.from(outputText).toString('base64')}`);
}

/** The `const PAGE_TEXT = ...` line the backend puts in front of every injected script. */
export function pageTextPrelude() {
  const texts = JSON.parse(readFileSync('tests/js/fixtures/page-text.json', 'utf8'));
  return `const PAGE_TEXT = ${JSON.stringify(texts)};`;
}
