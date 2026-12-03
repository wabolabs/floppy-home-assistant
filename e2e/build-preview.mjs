import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const root = dirname(fileURLToPath(import.meta.url));
const source = await readFile(join(root, "..", "floppy-upcoming-card.js"), "utf8");
const marker = "const css = LitElement.prototype.css;\n";
const index = source.indexOf(marker);
if (index === -1) throw new Error("card shim not found");
const card = `import { LitElement, html, css } from "lit";\n${source.slice(index + marker.length)}`;
const temp = join(root, ".card-preview.js");
await writeFile(temp, card);
await mkdir(join(root, "public"), { recursive: true });
await build({
  entryPoints: [temp],
  bundle: true,
  format: "esm",
  outfile: join(root, "public", "card.js"),
  logLevel: "silent",
});
