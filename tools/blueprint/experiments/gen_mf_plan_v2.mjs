import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

const base = JSON.parse(fs.readFileSync("base_vazio.json", "utf8").replace(/^\uFEFF/, ""));
const warp = fs.existsSync("warp_drive.json") ? JSON.parse(fs.readFileSync("warp_drive.json", "utf8").replace(/^\uFEFF/, "")) : null;
const fuel = fs.existsSync("fuel24.json") ? JSON.parse(fs.readFileSync("fuel24.json", "utf8").replace(/^\uFEFF/, "")) : null;
const pools = [warp, fuel, base].filter((d) => Array.isArray(d?.objects));

// Ajusta estes paths conforme o output do passo 1 se algum nome diferir no teu dump
const RECIPES = {
  smelterIron: "/Game/FactoryGame/Recipes/Constructor/Recipe_IngotIron.Recipe_IngotIron_C",
  ironPlate:   "/Game/FactoryGame/Recipes/Constructor/Recipe_IronPlate.Recipe_IronPlate_C",
  ironRod:     "/Game/FactoryGame/Recipes/Constructor/Recipe_IronRod.Recipe_IronRod_C",
  screws:      "/Game/FactoryGame/Recipes/Constructor/Recipe_Screw.Recipe_Screw_C",
  rip:         "/Game/FactoryGame/Recipes/Assembler/Recipe_ReinforcedIronPlate.Recipe_ReinforcedIronPlate_C",
  modFrame:    "/Game/FactoryGame/Recipes/Assembler/Recipe_ModularFrame.Recipe_ModularFrame_C",
};

function findClusterByType(substr) {
  for (const bp of pools) {
    const root = bp.objects.find((o) => o.type === "SaveEntity" && o.typePath?.includes(substr));
    if (!root) continue;
    const id = root.instanceName;
    const cluster = bp.objects.filter(
      (o) => o.instanceName === id || o.instanceName?.startsWith(id + ".") || o.parentEntityName === id
    );
    return { root, cluster };
  }
  return null;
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

function setRecipe(entity, recipePath) {
  if (!recipePath || !entity.properties) return;
  const key = Object.keys(entity.properties).find((k) => /recipe/i.test(k)) ?? "mCurrentRecipe";
  entity.properties[key] = {
    type: "ObjectProperty",
    name: key,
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

const ATTACHMENT_Z_OFFSET = 0; // Testa 0, 50 ou 100 se continuarem a tocar na fundação

const planItems = [
  { label: "Smelter #3",      match: ["Build_SmelterMk1"],     x: 400,  y: 1800,  z: 0, clock: 0.80, recipe: RECIPES.smelterIron },
  { label: "Smelter #4",      match: ["Build_SmelterMk1"],     x: 2400, y: 1800,  z: 0, clock: 0.80, recipe: RECIPES.smelterIron },
  { label: "Constructor #8",  match: ["Build_ConstructorMk1"], x: 400,  y: 4700,  z: 0, clock: 0.70, recipe: RECIPES.ironRod },
  { label: "Constructor #9",  match: ["Build_ConstructorMk1"], x: 1500, y: 4700,  z: 0, clock: 0.70, recipe: RECIPES.ironPlate },
  { label: "Constructor #10", match: ["Build_ConstructorMk1"], x: 3100, y: 4700,  z: 0, clock: 0.90, recipe: RECIPES.ironPlate },
  { label: "Constructor #12", match: ["Build_ConstructorMk1"], x: 400,  y: 7000,  z: 0, clock: 0.90, recipe: RECIPES.screws },
  { label: "Assembler #13",   match: ["Build_AssemblerMk1"],   x: 1600, y: 8400,  z: 0, clock: 0.60, recipe: RECIPES.rip },
  { label: "Assembler #15",   match: ["Build_AssemblerMk1"],   x: 1600, y: 11300, z: 0, clock: 1.00, recipe: RECIPES.modFrame },
  { label: "Splitter #2",     match: ["Build_ConveyorAttachmentSplitter"], x: 500,  y: 1000,  z: ATTACHMENT_Z_OFFSET },
  { label: "Merger #5",       match: ["Build_ConveyorAttachmentMerger"],   x: 500,  y: 3100,  z: ATTACHMENT_Z_OFFSET },
  { label: "Splitter #6",     match: ["Build_ConveyorAttachmentSplitter"], x: 600,  y: 3900,  z: ATTACHMENT_Z_OFFSET },
  { label: "Splitter #7",     match: ["Build_ConveyorAttachmentSplitter"], x: 1700, y: 3900,  z: ATTACHMENT_Z_OFFSET },
  { label: "Merger #11",      match: ["Build_ConveyorAttachmentMerger"],   x: 600,  y: 6100,  z: ATTACHMENT_Z_OFFSET },
  { label: "Splitter #14",    match: ["Build_ConveyorAttachmentSplitter"], x: 1900, y: 10400, z: ATTACHMENT_Z_OFFSET },
];

const objects = [];
let nextId = 2147450100;

for (const item of planItems) {
  const found = item.match.map(findClusterByType).find(Boolean);
  if (!found) {
    console.warn("MISSING seed for:", item.label);
    continue;
  }
  const isAttachment = /Splitter|Merger/i.test(found.root.typePath || "");
  const m = found.root.instanceName.match(/^(.*_)(\d+)$/);
  const newRoot = `${m ? m[1] : found.root.instanceName + "_"}${nextId++}`;

  const cloned = found.cluster.map((obj) => {
    const copy = rewriteStrings(structuredClone(obj), found.root.instanceName, newRoot);
    if (copy.type === "SaveEntity") {
      copy.transform = {
        rotation: { x: 0, y: 0, z: 0, w: 1 },
        scale3d: copy.transform?.scale3d ?? { x: 1, y: 1, z: 1 },
        translation: { x: item.x, y: item.y, z: item.z },
      };
      if (!isAttachment) {
        if (typeof item.clock === "number" && copy.properties) {
          if (copy.properties.mPendingPotential) copy.properties.mPendingPotential.value = item.clock;
          delete copy.properties.mInventoryPotential; // evita o ObjectProperty numérico que rebenta no writer
        }
        setRecipe(copy, item.recipe);
      } else if (copy.properties) {
        const dirs = copy.properties.mSavedDirections?.values ?? [];
        if (found.root.typePath?.includes("Splitter") && !dirs.some((d) => String(d).includes("OUTPUT"))) {
          throw new Error(`Splitter sem FCD_OUTPUT em mSavedDirections: ${item.label}`);
        }
      }
    }
    if (copy.properties && !isAttachment) {
      delete copy.properties.mConnectedComponent;
      delete copy.properties.mWires;
      delete copy.properties.mInventoryStacks;
    }
    return copy;
  });

  if (isAttachment) {
    const outComps = cloned.filter((o) => o.type === "SaveComponent" && /Output/i.test(o.instanceName));
    if (found.root.typePath?.includes("Splitter") && outComps.length === 0) {
      throw new Error(`Splitter sem componentes Output: ${item.label}`);
    }
  }
  objects.push(...cloned);
}

const validNames = new Set(objects.map((o) => o.instanceName));
const fixed = objects.map((o) => sanitizeRefs(o, validNames));

const outName = "gen_mf_plan_v2";
const outBp = {
  ...structuredClone(base),
  name: outName,
  config: { ...structuredClone(base.config), description: `MF v2 (${fixed.length} objs)` },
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
