// The Mac and phone pages each carry a copy of md()/inline() (single files, no build step). Keep them identical,
// apart from where attachments load from (media() on the Mac, ghMedia(relPath()) on the phone).
import { test } from "node:test";
import assert from "node:assert";
import { readFileSync } from "node:fs";

const grab = (file, name) => {
  const src = readFileSync(new URL(file, import.meta.url), "utf8"), i = src.indexOf(`\nfunction ${name}(`);
  assert.ok(i >= 0, `${name} in ${file}`);
  return src.slice(i, src.indexOf("\n}\n", i) + 3);
};
const norm = s => s.replace(/ghMedia\(relPath\(([^)]*)\)\)/g, "MEDIA($1)").replace(/media\(resolve\(doc\?\.path \|\| "", ([^)]*)\)\)/g, "MEDIA($1)")
  .replace(/ghMedia\(/g, "media(").replace(/\s*\/\/[^\n"'`]*$/gm, "");

for (const name of ["md", "inline"]) {
  test(`${name}() is the same on Mac and phone`, () => {
    assert.strictEqual(norm(grab("../mobile/index.html", name)), norm(grab("../app/index.html", name)));
  });
}
