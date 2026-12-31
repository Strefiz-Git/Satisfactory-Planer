import fs from "node:fs";
import * as parser from "@etothepii/satisfactory-file-parser";

const base = JSON.parse(fs.readFileSync("base_vazio.json", "utf8"));
const warp = fs.existsSync("warp_drive.json") ? JSON.parse(fs.readFileSync("warp_drive.json", "utf8")) : null;
const fuel = fs.existsSync("fuel24.json") ? JSON.parse(fs.readFileSync("fuel24.json", "utf8")) : null;
const pools = [warp, fuel, base].filter((d) => Array.isArray(d?.objects));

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

function auditAndFixRefs(node, validNames, objMeta, path = []) {
  if (Array.isArray(node)) {
    return node.map((v, i) => auditAndFixRefs(v, validNames, objMeta, [...path, `[${i}]`]));
  }
  if (node && typeof node === "object") {
    if (node.type === "ObjectProperty") {
      const v = node.value;
      if (!v || typeof v !== "object" || typeof v.levelName !== "string" || typeof v.pathName !== "string") {
        console.log("BAD ObjectProperty:", objMeta, path.join("."), JSON.stringify(node));
        return { ...node, value: { levelName: "", pathName: "" } };
      }
      if (v.pathName.includes("Persistent_Level:") && !validNames.has(v.pathName)) {
        return { ...node, value: { levelName: "", pathName: "" } };
      }
    }
    if ("levelName" in node && "pathName" in node) {
      if (typeof node.levelName !== "string" || typeof node.pathName !== "string") {
        console.log("BAD RefStruct:", objMeta, path.join("."), JSON.stringify(node));
        return { levelName: "", pathName: "" };
      }
      if (node.pathName.includes("Persistent_Level:") && !validNames.has(node.pathName)) {
        return { levelName: "", pathName: "" };
      }
    }
    const out = {};
    for (const [k, val] of Object.entries(node)) {
      out[k] = auditAndFixRefs(val, validNames, objMeta, [...path, k]);
    }
    return out;
  }
  return node;
}

const planItems = [
  { label: "Smelter #3",     match: ["Build_SmelterMk1"],     x: 400,  y: 1800,  z: 0, clock: 0.80 },
  { label: "Smelter #4",     match: ["Build_SmelterMk1"],     x: 2400, y: 1800,  z: 0, clock: 0.80 },
  { label: "Constructor #8", match: ["Build_ConstructorMk1"], x: 400,  y: 4700,  z: 0, clock: 0.70 },
  { label: "Constructor #9", match: ["Build_ConstructorMk1"], x: 1500, y: 4700,  z: 0, clock: 0.70 },
  { label: "Constructor #10",match: ["Build_ConstructorMk1"], x: 3100, y: 4700,  z: 0, clock: 0.90 },
  { label: "Constructor #12",match: ["Build_ConstructorMk1"], x: 400,  y: 7000,  z: 0, clock: 0.90 },
  { label: "Assembler #13",  match: ["Build_AssemblerMk1"],   x: 1600, y: 8400,  z: 0, clock: 0.60 },
  { label: "Assembler #15",  match: ["Build_AssemblerMk1"],   x: 1600, y: 11300, z: 0, clock: 1.00 },
  ];

const objects = [];
let nextId = 2147450000;

for (const item of planItems) {
  const found = item.match.map(findClusterByType).find(Boolean);
  if (!found) continue;
  const m = found.root.instanceName.match(/^(.*_)(\d+)$/);
  const newRoot = `${m ? m[1] : found.root.instanceName + "_"}${nextId++}`;

  const cloned = found.cluster.map((obj) => {
    const copy = rewriteStrings(structuredClone(obj), found.root.instanceName, newRoot);
    if (copy.type === "SaveEntity") {
      copy.transform = {
        ...structuredClone(copy.transform ?? { rotation: { x: 0, y: 0, z: 0, w: 1 }, scale3d: { x: 1, y: 1, z: 1 } }),
        translation: { x: item.x, y: item.y, z: item.z },
      };
      if (copy.transform?.rotation) {
        copy.transform.rotation = multiplyQuat(yawQuat(item.yaw ?? 180), copy.transform.rotation);
      }
      if (typeof item.clock === "number" && copy.properties) {
        if (copy.properties.mPendingPotential) copy.properties.mPendingPotential.value = item.clock;
        if (copy.properties.mInventoryPotential) copy.properties.mInventoryPotential.value = item.clock;
      }
    }
    if (copy.properties) {
      delete copy.properties.mConnectedComponent;
      delete copy.properties.mWires;
      delete copy.properties.mInventoryStacks;
    }
    return copy;
  });
  objects.push(...cloned);
}

const validNames = new Set(objects.map((o) => o.instanceName));
const fixed = objects.map((o, i) =>
  auditAndFixRefs(o, validNames, `${i}:${o.typePath?.split(".").pop()}:${o.instanceName}`, ["root"])
);

function multiplyQuat(a, b) {
  return {
    x: a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
    y: a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
    z: a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
    w: a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
  };
}
function yawQuat(deg) {
  const rad = (deg * Math.PI) / 180;
  return { x: 0, y: 0, z: Math.sin(rad / 2), w: Math.cos(rad / 2) };
}
const outName = "gen_mf_machines_rot180";
const outBp = {
  ...structuredClone(base),
  name: outName,
  config: { ...structuredClone(base.config), description: `Plano Modular Frame 2/min (${fixed.length} objs).` },
  objects: fixed.map((o) => {
      if (o.type === "SaveEntity" && o.transform?.rotation) {
        const qYaw = yawQuat(180);
        return { ...o, transform: { ...o.transform, rotation: multiplyQuat(qYaw, o.transform.rotation) } };
      }
      return o;
    }),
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

const reParsed = await parser.Parser.ParseBlueprintFiles(
  outName,
  sbpBuf.buffer.slice(sbpBuf.byteOffset, sbpBuf.byteOffset + sbpBuf.byteLength),
  cfgBuf.buffer.slice(cfgBuf.byteOffset, cfgBuf.byteOffset + cfgBuf.byteLength)
);

console.log({ ok: true, objectsWritten: fixed.length, reParsedObjects: reParsed.objects?.length, sbpBytes: sbpBuf.length });
