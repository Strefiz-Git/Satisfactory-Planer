import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

async function loadBp(name) {
  const sbp = fs.readFileSync(`${name}.sbp`);
  const cfg = fs.readFileSync(`${name}.sbpcfg`);
  return parser.Parser.ParseBlueprintFiles(
    name,
    sbp.buffer.slice(sbp.byteOffset, sbp.byteOffset + sbp.byteLength),
    cfg.buffer.slice(cfg.byteOffset, cfg.byteOffset + cfg.byteLength)
  );
}

function extractCluster(bp, typeSubstr) {
  const root = bp.objects.find((o) => o.type === "SaveEntity" && o.typePath?.includes(typeSubstr));
  if (!root) throw new Error(`Seed sem SaveEntity para ${typeSubstr}`);
  const id = root.instanceName;
  const cluster = bp.objects.filter(
    (o) => o.instanceName === id || o.instanceName?.startsWith(id + ".") || o.parentEntityName === id
  );
  return { root, cluster };
}

function rewriteStrings(node, fromId, toId) {
  if (typeof node === "string") return node.includes(fromId) ? node.replaceAll(fromId, toId) : node;
  if (Array.isArray(node)) return node.map((v) => rewriteStrings(v, fromId, toId));
  if (node && typeof node === "object") {
    const out = {};
    for (const [k, v] of Object.entries(node)) out[k] = rewriteStrings(v, fromId, toId);
    return out;
  }
  return node;
}

function setCurrentRecipe(entity, recipePath) {
  if (!recipePath || !entity.properties) return;
  entity.properties.mCurrentRecipe = {
    type: "ObjectProperty",
    name: "mCurrentRecipe",
    propertyTagType: { name: "ObjectProperty", children: [] },
    value: { levelName: "", pathName: recipePath },
  };
}

function sanitizeRefs(node, validNames) {
  if (Array.isArray(node)) return node.map((v) => sanitizeRefs(v, validNames));
  if (node && typeof node === "object") {
    if (node.type === "ObjectProperty") {
      const v = node.value;
      if (!v || typeof v !== "object" || typeof v.levelName !== "string" || typeof v.pathName !== "string") {
        return { ...node, value: { levelName: "", pathName: "" } };
      }
      if (v.pathName.includes("Persistent_Level:") && !validNames.has(v.pathName)) {
        return { ...node, value: { levelName: "", pathName: "" } };
      }
    }
    const out = {};
    for (const [k, v] of Object.entries(node)) out[k] = sanitizeRefs(v, validNames);
    return out;
  }
  return node;
}

const RECIPES = {
  smelterIron: "/Game/FactoryGame/Recipes/Smelter/Recipe_IngotIron.Recipe_IngotIron_C",
  ironPlate:   "/Game/FactoryGame/Recipes/Constructor/Recipe_IronPlate.Recipe_IronPlate_C",
  ironRod:     "/Game/FactoryGame/Recipes/Constructor/Recipe_IronRod.Recipe_IronRod_C",
  screws:      "/Game/FactoryGame/Recipes/Constructor/Recipe_Screw.Recipe_Screw_C",
  rip:         "/Game/FactoryGame/Recipes/Assembler/Recipe_IronPlateReinforced.Recipe_IronPlateReinforced_C",
  modFrame:    "/Game/FactoryGame/Recipes/Assembler/Recipe_ModularFrame.Recipe_ModularFrame_C",
};

const base = JSON.parse(fs.readFileSync("base_vazio.json", "utf8").replace(/^\uFEFF/, ""));
const machinesBp = await loadBp("gen_mf_machines_rot0");
const splitterSeed = extractCluster(await loadBp("seed_splitter"), "Build_ConveyorAttachmentSplitter");
const mergerSeed   = extractCluster(await loadBp("seed_merger"), "Build_ConveyorAttachmentMerger");

const machineClusters = [];
const usedIds = new Set();
for (const obj of machinesBp.objects) {
  if (obj.type === "SaveEntity" && !usedIds.has(obj.instanceName)) {
    usedIds.add(obj.instanceName);
    const id = obj.instanceName;
    const cluster = machinesBp.objects.filter(
      (o) => o.instanceName === id || o.instanceName?.startsWith(id + ".") || o.parentEntityName === id
    );
    machineClusters.push({ root: obj, cluster });
  }
}

const machineRecipes = [
  RECIPES.smelterIron,
  RECIPES.smelterIron,
  RECIPES.ironRod,
  RECIPES.ironPlate,
  RECIPES.ironPlate,
  RECIPES.screws,
  RECIPES.rip,
  RECIPES.modFrame,
];

const objects = [];
let nextId = 2147460000;

machineClusters.forEach((mc, idx) => {
  const m = mc.root.instanceName.match(/^(.*_)(\d+)$/);
  const newRoot = `${m ? m[1] : mc.root.instanceName + "_"}${nextId++}`;
  for (const obj of mc.cluster) {
    const copy = rewriteStrings(structuredClone(obj), mc.root.instanceName, newRoot);
    if (copy.type === "SaveEntity") {
      copy.transform = {
        rotation: { x: 0, y: 0, z: 0, w: 1 },
        scale3d: copy.transform?.scale3d ?? { x: 1, y: 1, z: 1 },
        translation: copy.transform?.translation ?? { x: 0, y: 0, z: 0 },
      };
      if (copy.properties) {
        delete copy.properties.mInventoryPotential;
        setCurrentRecipe(copy, machineRecipes[idx]);
      }
    }
    objects.push(copy);
  }
});

const ATTACHMENT_Z = 100; // Igual ao seed nativo; ajusta para 0 se quiseres ao nível da fundação
const attachments = [
  { kind: "splitter", x: 500,  y: 1000,  z: ATTACHMENT_Z },
  { kind: "merger",   x: 500,  y: 3100,  z: ATTACHMENT_Z },
  { kind: "splitter", x: 600,  y: 3900,  z: ATTACHMENT_Z },
  { kind: "splitter", x: 1700, y: 3900,  z: ATTACHMENT_Z },
  { kind: "merger",   x: 600,  y: 6100,  z: ATTACHMENT_Z },
  { kind: "splitter", x: 1900, y: 10400, z: ATTACHMENT_Z },
];

for (const att of attachments) {
  const seed = att.kind === "splitter" ? splitterSeed : mergerSeed;
  const m = seed.root.instanceName.match(/^(.*_)(\d+)$/);
  const newRoot = `${m ? m[1] : seed.root.instanceName + "_"}${nextId++}`;
  for (const obj of seed.cluster) {
    const copy = rewriteStrings(structuredClone(obj), seed.root.instanceName, newRoot);
    if (copy.type === "SaveEntity") {
      copy.transform = {
        rotation: seed.root.transform?.rotation ?? { x: 0, y: 0, z: 0, w: 1 },
        scale3d: seed.root.transform?.scale3d ?? { x: 1, y: 1, z: 1 },
        translation: { x: att.x, y: att.y, z: att.z },
      };
    }
    objects.push(copy);
  }
}

const validNames = new Set(objects.map((o) => o.instanceName));
const fixed = objects.map((o) => sanitizeRefs(o, validNames));

const outName = "gen_mf_plan_v3";
const outBp = {
  ...structuredClone(base),
  name: outName,
  config: { ...structuredClone(base.config), description: `MF v3 native seeds (${fixed.length} objs)` },
  objects: fixed,
};

const sbpParts = [];
const res = await parser.Parser.WriteBlueprintFiles(
  outBp,
  (h) => sbpParts.push(Buffer.from(h)),
  (c) => sbpParts.push(Buffer.from(c))
);
const sbpBuf = Buffer.concat(sbpParts);
const cfgBuf = Buffer.from(res.configFileBinary);

fs.writeFileSync(`${outName}.sbp`, sbpBuf);
fs.writeFileSync(`${outName}.sbpcfg`, cfgBuf);

const dst = "C:\\Users\\Strefiz\\AppData\\Local\\FactoryGame\\Saved\\SaveGames\\blueprints\\sTRE";
fs.copyFileSync(`${outName}.sbp`, `${dst}\\${outName}.sbp`);
fs.copyFileSync(`${outName}.sbpcfg`, `${dst}\\${outName}.sbpcfg`);

console.log({ ok: true, objectsWritten: fixed.length, sbpBytes: sbpBuf.length });
