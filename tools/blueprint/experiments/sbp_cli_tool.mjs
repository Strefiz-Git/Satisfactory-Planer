import fs from "node:fs";
import path from "node:path";
import * as parser from "@etothepii/satisfactory-file-parser";

const CARDINAL_QUATS = {
  0:     { x: 0, y: 0, z: 0,           w: 1 },
  90:    { x: 0, y: 0, z: 0.70710678,  w: 0.70710678 },
  180:   { x: 0, y: 0, z: 1,           w: 0 },
  [-90]: { x: 0, y: 0, z: -0.70710678, w: 0.70710678 },
};

const RECIPE_PATHS = {
  Recipe_IngotIron_C:           "/Game/FactoryGame/Recipes/Smelter/Recipe_IngotIron.Recipe_IngotIron_C",
  Recipe_IronPlate_C:           "/Game/FactoryGame/Recipes/Constructor/Recipe_IronPlate.Recipe_IronPlate_C",
  Recipe_IronRod_C:             "/Game/FactoryGame/Recipes/Constructor/Recipe_IronRod.Recipe_IronRod_C",
  Recipe_Screw_C:               "/Game/FactoryGame/Recipes/Constructor/Recipe_Screw.Recipe_Screw_C",
  Recipe_IronPlateReinforced_C: "/Game/FactoryGame/Recipes/Assembler/Recipe_IronPlateReinforced.Recipe_IronPlateReinforced_C",
  Recipe_ModularFrame_C:        "/Game/FactoryGame/Recipes/Assembler/Recipe_ModularFrame.Recipe_ModularFrame_C",
};

const MACHINE_MATCH = {
  SmelterMk1:     "Build_SmelterMk1",
  ConstructorMk1: "Build_ConstructorMk1",
  AssemblerMk1:   "Build_AssemblerMk1",
};

function readJsonClean(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, ""));
}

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

function setCurrentRecipe(entity, recipeKeyOrPath) {
  const recipePath = RECIPE_PATHS[recipeKeyOrPath] ?? recipeKeyOrPath;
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

function validateLayout(layout) {
  const minClearance = layout.defaults?.min_clearance_cm ?? 400;
  const warnings = [];
  for (const att of layout.attachments || []) {
    if (!["splitter", "merger"].includes(att.kind)) {
      throw new Error(`Attachment kind inválido em ${att.id}: ${att.kind}`);
    }
    for (const m of layout.machines || []) {
      const d = Math.hypot(att.x - m.x, att.y - m.y);
      if (d < minClearance && Math.abs((att.z ?? 100) - (m.z ?? 0)) < 200) {
        warnings.push(`${att.id} perto de ${m.id} (dist=${Math.round(d)}cm, z=${att.z ?? 100})`);
      }
    }
  }
  return warnings;
}

const args = process.argv.slice(2);
const layoutPath = args[0] || "layout.json";
const outDirArg = args.includes("--out-dir") ? args[args.indexOf("--out-dir") + 1] : null;

const layout = readJsonClean(layoutPath);
const warnings = validateLayout(layout);
for (const w of warnings) console.warn("WARN:", w);

const base = readJsonClean("base_vazio.json");
const machinesBp = await loadBp("gen_mf_machines_rot0");
const splitterBp = await loadBp(layout.seeds?.splitter || "seed_splitter");
const mergerBp   = await loadBp(layout.seeds?.merger   || "seed_merger");

const machineSeeds = new Map();
const usedIds = new Set();
for (const obj of machinesBp.objects) {
  if (obj.type === "SaveEntity" && !usedIds.has(obj.instanceName)) {
    usedIds.add(obj.instanceName);
    const id = obj.instanceName;
    const cluster = machinesBp.objects.filter(
      (o) => o.instanceName === id || o.instanceName?.startsWith(id + ".") || o.parentEntityName === id
    );
    const key = Object.keys(MACHINE_MATCH).find((k) => obj.typePath?.includes(MACHINE_MATCH[k]));
    if (key && !machineSeeds.has(key)) machineSeeds.set(key, { root: obj, cluster });
  }
}

const splitterSeed = extractCluster(splitterBp, "Build_ConveyorAttachmentSplitter");
const mergerSeed   = extractCluster(mergerBp,   "Build_ConveyorAttachmentMerger");

const objects = [];
let nextId = 2147500000;

for (const m of layout.machines || []) {
  const seed = machineSeeds.get(m.type);
  if (!seed) throw new Error(`Sem seed para máquina ${m.type}`);
  const match = seed.root.instanceName.match(/^(.*_)(\d+)$/);
  const newRoot = `${match ? match[1] : seed.root.instanceName + "_"}${nextId++}`;
  for (const obj of seed.cluster) {
    const copy = rewriteStrings(structuredClone(obj), seed.root.instanceName, newRoot);
    if (copy.type === "SaveEntity") {
      copy.transform = {
        rotation: CARDINAL_QUATS[m.yaw ?? 0] ?? CARDINAL_QUATS[0],
        scale3d: copy.transform?.scale3d ?? { x: 1, y: 1, z: 1 },
        translation: { x: m.x, y: m.y, z: m.z ?? 0 },
      };
      if (copy.properties) {
        delete copy.properties.mInventoryPotential;
        if (typeof m.clock === "number" && copy.properties.mPendingPotential) {
          copy.properties.mPendingPotential.value = m.clock;
        }
        setCurrentRecipe(copy, m.recipe);
      }
    }
    objects.push(copy);
  }
}

for (const att of layout.attachments || []) {
  const seed = att.kind === "splitter" ? splitterSeed : mergerSeed;
  const match = seed.root.instanceName.match(/^(.*_)(\d+)$/);
  const newRoot = `${match ? match[1] : seed.root.instanceName + "_"}${nextId++}`;
  for (const obj of seed.cluster) {
    const copy = rewriteStrings(structuredClone(obj), seed.root.instanceName, newRoot);
    if (copy.type === "SaveEntity") {
      copy.transform = {
        rotation: CARDINAL_QUATS[att.yaw ?? 90] ?? CARDINAL_QUATS[90],
        scale3d: copy.transform?.scale3d ?? { x: 1, y: 1, z: 1 },
        translation: { x: att.x, y: att.y, z: att.z ?? layout.defaults?.attachment_z_cm ?? 100 },
      };
    }
    objects.push(copy);
  }
}

const validNames = new Set(objects.map((o) => o.instanceName));
const fixed = objects.map((o) => sanitizeRefs(o, validNames));

const outName = layout.blueprint_name || "gen_mf_layout_v2";
const outBp = {
  ...structuredClone(base),
  name: outName,
  config: { ...structuredClone(base.config), description: `CLI layout v2 (${fixed.length} objs)` },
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

if (outDirArg) {
  fs.mkdirSync(outDirArg, { recursive: true });
  fs.copyFileSync(`${outName}.sbp`, path.join(outDirArg, `${outName}.sbp`));
  fs.copyFileSync(`${outName}.sbpcfg`, path.join(outDirArg, `${outName}.sbpcfg`));
}

console.log(JSON.stringify({ ok: true, outName, objects: fixed.length, sbpBytes: sbpBuf.length, warnings }, null, 2));
