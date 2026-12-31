import fs from "node:fs";
import path from "node:path";
import * as parser from "@etothepii/satisfactory-file-parser";

function usage() {
  console.error(`Uso:
  node sbp_cli.mjs parse-pair <nome> <in.sbp> <in.sbpcfg> <out.json>
  node sbp_cli.mjs roundtrip  <nome> <in.sbp> <in.sbpcfg> <out.sbp> <out.sbpcfg> [--report <out.json>]
  node sbp_cli.mjs info       <nome> <in.sbp> <in.sbpcfg>

Notas:
  - <nome> é o nome lógico do blueprint (ex.: base_vazio).
  - roundtrip lê e volta a escrever sem alterar o objeto parseado.
  - Os buffers são passados como ArrayBuffer (requisito do parser).`);
}

function toArrayBuffer(buf) {
  return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
}

function readPair(sbpPath, cfgPath) {
  return {
    sbp: fs.readFileSync(sbpPath),
    cfg: fs.readFileSync(cfgPath),
  };
}

async function parsePair(name, sbpPath, cfgPath) {
  const { sbp, cfg } = readPair(sbpPath, cfgPath);
  const parsed = await parser.Parser.ParseBlueprintFiles(name, toArrayBuffer(sbp), toArrayBuffer(cfg));
  return { parsed, sbp, cfg };
}

async function writePair(parsed, outSbpPath, outCfgPath) {
  const chunks = [];
  const res = await parser.Parser.WriteBlueprintFiles(
    parsed,
    (headerBytes) => chunks.push(Buffer.from(headerBytes)),
    (chunkBytes) => chunks.push(Buffer.from(chunkBytes)),
  );
  const outSbp = Buffer.concat(chunks);
  const outCfg = Buffer.from(res.configFileBinary);
  fs.mkdirSync(path.dirname(outSbpPath), { recursive: true });
  fs.mkdirSync(path.dirname(outCfgPath), { recursive: true });
  fs.writeFileSync(outSbpPath, outSbp);
  fs.writeFileSync(outCfgPath, outCfg);
  return { outSbp, outCfg, summary: res.mainFileChunkSummary };
}

function summaryOf(parsed) {
  const objects = parsed.objects || [];
  const types = {};
  for (const o of objects) types[o.typePath || o.type || "?"] = (types[o.typePath || o.type || "?"] || 0) + 1;
  return {
    name: parsed.name,
    saveVersion: parsed.header?.saveVersion,
    buildVersion: parsed.header?.buildVersion,
    dimension: parsed.header?.designerDimension,
    configVersion: parsed.config?.configVersion,
    iconID: parsed.config?.iconID,
    recipeReferences: parsed.header?.recipeReferences?.length ?? 0,
    objects: objects.length,
    types,
  };
}

const [cmd, ...rest] = process.argv.slice(2);

if (cmd === "parse-pair") {
  const [name, sbpPath, cfgPath, outJsonPath] = rest;
  if (!name || !sbpPath || !cfgPath || !outJsonPath) { usage(); process.exit(1); }
  const { parsed } = await parsePair(name, sbpPath, cfgPath);
  const json = parser.Parser.JSONStringifyModified
    ? parser.Parser.JSONStringifyModified(parsed)
    : JSON.stringify(parsed, null, 2);
  fs.mkdirSync(path.dirname(outJsonPath), { recursive: true });
  fs.writeFileSync(outJsonPath, json);
  console.log(JSON.stringify({ ok: true, out: outJsonPath, ...summaryOf(parsed) }));
} else if (cmd === "roundtrip") {
  const [name, inSbp, inCfg, outSbp, outCfg, flag, reportPath] = rest;
  if (!name || !inSbp || !inCfg || !outSbp || !outCfg) { usage(); process.exit(1); }
  if (flag && flag !== "--report") { usage(); process.exit(1); }
  const { parsed, sbp, cfg } = await parsePair(name, inSbp, inCfg);
  const written = await writePair(parsed, outSbp, outCfg);
  const re = await parser.Parser.ParseBlueprintFiles(name, toArrayBuffer(written.outSbp), toArrayBuffer(written.outCfg));
  const report = {
    ok: true,
    source: { sbpBytes: sbp.length, cfgBytes: cfg.length },
    written: { sbpBytes: written.outSbp.length, cfgBytes: written.outCfg.length },
    sameBytes: { sbp: sbp.equals(written.outSbp), cfg: cfg.equals(written.outCfg) },
    reParsed: summaryOf(re),
    out: { sbp: outSbp, cfg: outCfg },
  };
  if (flag === "--report" && reportPath) {
    fs.mkdirSync(path.dirname(reportPath), { recursive: true });
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
  }
  console.log(JSON.stringify(report, null, 2));
} else if (cmd === "info") {
  const [name, sbpPath, cfgPath] = rest;
  if (!name || !sbpPath || !cfgPath) { usage(); process.exit(1); }
  const { parsed, sbp, cfg } = await parsePair(name, sbpPath, cfgPath);
  console.log(JSON.stringify({ ok: true, source: { sbpBytes: sbp.length, cfgBytes: cfg.length }, ...summaryOf(parsed) }, null, 2));
} else {
  usage();
  process.exit(1);
}
