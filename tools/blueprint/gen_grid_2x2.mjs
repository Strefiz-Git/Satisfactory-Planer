import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

const src = JSON.parse(fs.readFileSync("base_vazio.json", "utf8"));
const baseObj = src.objects[0];

const offsets = [
  { x: -400, y: -400 },
  { x:  400, y: -400 },
  { x: -400, y:  400 },
  { x:  400, y:  400 },
];

const baseIdMatch = baseObj.instanceName.match(/^(.*_)(\d+)$/);
const prefix = baseIdMatch ? baseIdMatch[1] : baseObj.instanceName + "_";
const startId = baseIdMatch ? Number(baseIdMatch[2]) : 2147405056;

const objects = offsets.map((off, i) => {
  const clone = structuredClone(baseObj);
  clone.instanceName = `${prefix}${startId + i + 1}`;
  clone.transform = {
    ...structuredClone(baseObj.transform),
    translation: {
      x: (baseObj.transform?.translation?.x ?? 0) + off.x,
      y: (baseObj.transform?.translation?.y ?? 0) + off.y,
      z: baseObj.transform?.translation?.z ?? 100,
    },
  };
  return clone;
});

const outBp = {
  ...structuredClone(src),
  name: "gen_grid_2x2",
  config: {
    ...structuredClone(src.config),
    description: "Gerado via WriteBlueprintFiles: grelha 2x2 de fundações 8x2.",
  },
  objects,
};

const sbpParts = [];
const res = await parser.Parser.WriteBlueprintFiles(
  outBp,
  (headerBytes) => sbpParts.push(Buffer.from(headerBytes)),
  (chunkBytes) => sbpParts.push(Buffer.from(chunkBytes))
);

const sbpBuf = Buffer.concat(sbpParts);
const cfgBuf = Buffer.from(res.configFileBinary);

fs.writeFileSync("gen_grid_2x2.sbp", sbpBuf);
fs.writeFileSync("gen_grid_2x2.sbpcfg", cfgBuf);

const reParsed = await parser.Parser.ParseBlueprintFiles(
  "gen_grid_2x2",
  sbpBuf.buffer.slice(sbpBuf.byteOffset, sbpBuf.byteOffset + sbpBuf.byteLength),
  cfgBuf.buffer.slice(cfgBuf.byteOffset, cfgBuf.byteOffset + cfgBuf.byteLength)
);

console.log({
  sbpBytes: sbpBuf.length,
  cfgBytes: cfgBuf.length,
  chunks: res.mainFileChunkSummary,
  parsedName: reParsed.name,
  parsedObjects: reParsed.objects?.length,
  instances: reParsed.objects?.map((o) => o.instanceName),
  translations: reParsed.objects?.map((o) => o.transform?.translation),
});
