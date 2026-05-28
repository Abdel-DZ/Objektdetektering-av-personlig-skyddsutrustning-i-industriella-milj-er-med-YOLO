const ALERT_TYPES = ["ppe_missing", "zone_violation", "machine_proximity", "helmet_missing", "vest_missing"];
const SEVERITIES = ["info", "warning", "critical"];
const ZONES = ["Zone A", "Zone B", "Zone C", "Zone D"];
const MACHINES = ["Machine X", "Machine Y", "Press 01", "Conveyor 3"];

export function generateAlert(id) {
  const type = ALERT_TYPES[Math.floor(Math.random() * ALERT_TYPES.length)];
  const severity = SEVERITIES[Math.floor(Math.random() * SEVERITIES.length)];
  const zone = ZONES[Math.floor(Math.random() * ZONES.length)];
  const machine = MACHINES[Math.floor(Math.random() * MACHINES.length)];
  const personId = Math.floor(Math.random() * 10) + 1;
  const messages = {
    ppe_missing: `Person #${personId} saknar PPE i ${zone}`,
    zone_violation: `Obehörig i ${zone} nära ${machine}`,
    machine_proximity: `Person #${personId} för nära ${machine}`,
    helmet_missing: `Person #${personId} utan hjälm i ${zone}`,
    vest_missing: `Person #${personId} utan väst nära ${machine}`,
  };
  return {
    id,
    timestamp: new Date(Date.now() - Math.random() * 3600000).toISOString(),
    type,
    severity,
    description: messages[type],
    person_id: personId,
    zone,
    frame_id: Math.floor(Math.random() * 99999),
  };
}

export function generateDailyStats(daysBack) {
  return Array.from({ length: daysBack }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() - (daysBack - 1 - i));
    return {
      date: d.toISOString().split("T")[0],
      total_alerts: Math.floor(Math.random() * 80) + 10,
      ppe_compliance: +(0.6 + Math.random() * 0.38).toFixed(2),
      avg_risk_level: +(Math.random() * 3).toFixed(1),
    };
  });
}
