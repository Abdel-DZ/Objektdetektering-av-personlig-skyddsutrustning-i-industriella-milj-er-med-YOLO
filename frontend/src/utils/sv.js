// src/utils/sv.js

// ------------------------------------------------------------
// SWEDISH WORDS FOR THE UI
// The backend stores alarms with English keys and texts ("ppe_missing",
// "Person 5 missing: helmet, vest since 23:43"). They are translated
// here when shown, so old and new rows look the same.
// ------------------------------------------------------------

export const SEVERITY_SV = {
  info: "Info",
  warning: "Varning",
  danger: "Fara",
  critical: "Kritisk",
};

export const TYPE_SV = {
  ppe_missing: "Skyddsutrustning saknas",
  ppe_violation: "Skyddsutrustning saknas",
  compliance_restored: "Skyddsutrustning på",
  static_risk_zone: "Riskzon",
  machine_risk_zone: "Maskinens riskzon",
  person_near_machine: "Nära maskin",
};

export const ITEM_SV = {
  helmet: "hjälm",
  vest: "väst",
  safety_vest: "väst",
  gloves: "handskar",
  goggles: "skyddsglasögon",
  mask: "munskydd",
  face_mask: "munskydd",
  safety_shoes: "skyddsskor",
  ear_protection: "hörselskydd",
};

export const severitySv = (s) => SEVERITY_SV[s] || s;
export const typeSv = (t) => TYPE_SV[t] || t;
export const itemSv = (i) => ITEM_SV[i] || i;

const items = (list) =>
  list
    .split(",")
    .map((s) => itemSv(s.trim()))
    .join(", ");

// [English pattern, Swedish text]
const RULES = [
  [/^Person (?:ID:)?(\S+) missing: (.+?) since (\d\d:\d\d)$/,
    (m) => `Person ${m[1]} saknar ${items(m[2])} sedan ${m[3]}`],
  [/^Person (?:ID:)?(\S+) missing: (.+)$/,
    (m) => `Person ${m[1]} saknar ${items(m[2])}`],
  [/^Person (\S+) — All PPE compliant \(was without (.+) (\d\d:\d\d)-(\d\d:\d\d|now)\)$/,
    (m) => `Person ${m[1]} — all skyddsutrustning på (saknade ${items(m[2])} ${m[3]}–${m[4] === "now" ? "nu" : m[4]})`],
  [/^Person (\S+) — All PPE compliant$/,
    (m) => `Person ${m[1]} — all skyddsutrustning på`],
  [/^Missing (.+)$/, (m) => `Saknar ${items(m[1])}`],
  [/^Safety rule violation$/, () => "Brott mot säkerhetsregel"],
  [/^Person in (.+) zone$/, (m) => `Person i zon ${m[1]}`],
  [/^Safety alert: (.+)$/, (m) => `Säkerhetslarm: ${typeSv(m[1])}`],
  [/^Person inside a static risk zone\.?$/, () => "Person i en riskzon"],
  [/^Person inside machine danger zone \(([\d.]+) m\)\.?$/,
    (m) => `Person i maskinens riskzon (${m[1].replace(".", ",")} m)`],
  [/^Person (\S+) is ([\d.]+) m from a machine\.?$/,
    (m) => `Person ${m[1]} är ${m[2].replace(".", ",")} m från en maskin`],
];

export function describeSv(text) {
  if (!text) return text;
  for (const [re, fn] of RULES) {
    const m = String(text).match(re);
    if (m) return fn(m);
  }
  return text;
}

export const PROFILE_SV = {
  default: "Standard",
  factory: "Fabrik",
  construction: "Bygg",
  laboratory: "Laboratorium",
  global: "globalt",
};
export const profileSv = (p) => PROFILE_SV[p] || p;

// "helmet" -> "Hjälm"
export const itemTitle = (i) => {
  const s = itemSv(i).replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
};
