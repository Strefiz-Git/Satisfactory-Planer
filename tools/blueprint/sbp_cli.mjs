import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

const [cmd, a, b, c, d] = process.argv.slice(2);

function toArrayBuffer(buf) {
  return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
}

if (cmd === "parse-pair") {
  const name = a;
  const sbpPath = b;
  const sbpcfgPath = c;
  const outJsonPath = d;
  if (!name || !sbpPath || !sbpcfgPath || !outJsonPath) {
    console.error("Uso: node sbp_cli.mjs parse-pair <Nome> <base.sbp> <base.sbpcfg> <out.json>");
    process.exit(1);
  }
  const sbpAb = toArrayBuffer(fs.readFileSync(sbpPath));
  const cfgAb = toArrayBuffer(fs.readFileSync(sbpcfgPath));
  const parsed = await parser.Parser.ParseBlueprintFiles(name, sbpAb, cfgAb);
  const serialized = parser.Parser.JSONStringifyModified
    ? parser.Parser.JSONStringifyModified(parsed)
    : JSON.stringify(parsed, null, 2);
  fs.writeFileSync(outJsonPath, serialized);
  console.log("OK ->", outJsonPath);
} else if (cmd === "parse-cfg") {
  if (!a || !b) {
    console.error("Uso: node sbp_cli.mjs parse-cfg <base.sbpcfg> <out.json>");
    process.exit(1);
  }
  const cfgAb = toArrayBuffer(fs.readFileSync(a));
  const reader = new parser.ContextReader(cfgAb);
  const parsed = await parser.BlueprintConfig.Parse(reader);
  fs.writeFileSync(b, JSON.stringify(parsed, null, 2));
  console.log("OK ->", b);
} else {
  console.error("Comandos: parse-pair | parse-cfg");
  process.exit(1);
}
