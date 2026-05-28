import { generateAlert } from "./generators";

export const ALL_ALERTS = Array.from({ length: 120 }, (_, i) => {
  const a = generateAlert(i + 1);
  const d = new Date();
  d.setDate(d.getDate() - Math.floor(Math.random() * 30));
  d.setHours(Math.floor(Math.random() * 24), Math.floor(Math.random() * 60));
  a.timestamp = d.toISOString();
  return a;
});
