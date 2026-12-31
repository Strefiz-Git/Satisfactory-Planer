import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

const srcJson = JSON.parse(fs.readFileSync("base_vazio.json", "utf8"));
const sbpChunks = [];

const res = await parser.Parser.WriteBlueprintFiles(
  srcJson,
  (headerBytes) => {
    sbpChunks.push(Buffer.from(headerBytes));
  },
  (chunkBytes) => {
    sbpChunks.push(Buffer.from(chunkBytes));
  }
);

const outSbp = Buffer.concat(sbpChunks);
const outCfg = Buffer.from(res.configFileBinary);

fs.writeFileSync("roundtrip.sbp", outSbp);
fs.writeFileSync("roundtrip.sbpcfg", outCfg);

const reParsed = await parser.Parser.ParseBlueprintFiles(
  "roundtrip",
  outSbp.buffer.slice(outSbp.byteOffset, outSbp.byteOffset + outSbp.byteLength),
  outCfg.buffer.slice(outCfg.byteOffset, outCfg.byteOffset + outCfg.byteLength)
);

console.log({
  sbpBytes: outSbp.length,
  cfgBytes: outCfg.length,
  chunkSummary: res.mainFileChunkSummary,
  reParsedObjects: reParsed.objects?.length,
  reParsedConfigVersion: reParsed.config?.configVersion,
  reParsedSaveVersion: reParsed.header?.saveVersion
});
