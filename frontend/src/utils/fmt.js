export function fmt(ts) {
  return new Date(ts).toLocaleString("sv-SE", { hour12: false });
}
