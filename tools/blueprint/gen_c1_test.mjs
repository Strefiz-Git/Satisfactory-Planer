import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

const src = JSON.parse(fs.readFileSync("warp_drive.json", "utf8"));
const base = JSON.parse(fs.readFileSync("base_vazio.json", "utf8"));

const seedEntity = src.objects.find(
  (o) => o.type === "SaveEntity" && o.typePath?.includes("Build_ConstructorMk1")
);
if (!seedEntity) throw new Error("Não encontrei Build_ConstructorMk1 em warp_drive.json");

const oldRoot = seedEntity.instanceName;
const cluster = src.objects.filter(
  (o) =>
    o.instanceName === oldRoot ||
    o.instanceName.startsWith(oldRoot + ".") ||
    o.parentEntityName === oldRoot
);

const oldIdMatch = oldRoot.match(/^(.*_)(\d+)$/);
const rootPrefix = oldIdMatch ? oldIdMatch[1] : oldRoot + "_";
const baseId = 2147410000;

function rewriteStrings(node, map) {
  if (typeof node === "string") {
    let out = node;
    for (const [from, to] of map) {
      if (out.includes(from)) out = out.replaceAll(from, to);
    }
    return out;
  }
  if (Array.isArray(node)) return node.map((v) => rewriteStrings(v, map));
  if (node && typeof node === "object") {
    const out = {};
    for (const [k, v] of Object.entries(node)) {
      out[k] = rewriteStrings(v, map);
    }
    return out;
  }
  return node;
}

function cloneConstructor(index, offset) {
  const newRoot = `${rootPrefix}${baseId + index}`;
  const map = new Map([[oldRoot, newRoot]]);

  const cloned = cluster.map((obj) => {
    const copy = rewriteStrings(structuredClone(obj), map);

    if (copy.type === "SaveEntity") {
      copy.transform = {
        ...structuredClone(copy.transform ?? seedEntity.transform ?? base.objects[0].transform),
        translation: {
          x: offset.x,
          y: offset.y,
          z: offset.z,
        },
      };
    }

    // Evita apontar para belts/cabos inexistentes do warp_drive
    if (copy.properties) {
      delete copy.properties.mConnectedComponent;
      delete copy.properties.mWires;
      if (copy.properties.mInventoryStacks) {
        delete copy.properties.mInventoryStacks;
      }
    }
    return copy;
  });

  return cloned;
}

const objects = [
  ...cloneConstructor(1, { x: -300, y: 0, z: 0 }),
  ...cloneConstructor(2, { x:  300, y: 0, z: 0 }),
];

const outBp = {
  ...structuredClone(base),
  name: "gen_c1_test",
  config: {
    ...structuredClone(base.config),
    description: "Teste: 2 ConstructorMk1 clonados com 9 objetos cada (sem ligações externas).",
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

fs.writeFileSync("gen_c1_test.sbp", sbpBuf);
fs.writeFileSync("gen_c1_test.sbpcfg", cfgBuf);

const reParsed = await parser.Parser.ParseBlueprintFiles(
  "gen_c1_test",
  sbpBuf.buffer.slice(sbpBuf.byteOffset, sbpBuf.byteOffset + sbpBuf.byteLength),
  cfgBuf.buffer.slice(cfgBuf.byteOffset, cfgBuf.byteOffset + cfgBuf.byteLength)
);

console.log({
  sbpBytes: sbpBuf.length,
  cfgBytes: cfgBuf.length,
  parsedObjects: reParsed.objects?.length,
  entities: reParsed.objects?.filter((o) => o.type === "SaveEntity").map((o) => ({
    name: o.instanceName,
    translation: o.transform?.translation,
    recipe: o.properties?.mCurrentRecipe?.value?.pathName,
    potential: o.properties?.mPendingPotential?.value,
  })),
});

