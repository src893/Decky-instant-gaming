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
