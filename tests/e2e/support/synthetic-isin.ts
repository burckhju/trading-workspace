import { randomUUID } from "node:crypto";

export function syntheticIsin() {
  const prefix = `DE${(BigInt(`0x${randomUUID().replaceAll("-", "")}`) % 1000000000n).toString().padStart(9, "0")}`;
  for (let check = 0; check < 10; check++) {
    const candidate = prefix + check;
    const digits = [...candidate]
      .map((c) => (/[A-Z]/.test(c) ? String(c.charCodeAt(0) - 55) : c))
      .join("");
    const sum = [...digits].reverse().reduce((s, c, i) => {
      const n = Number(c) * (i % 2 ? 2 : 1);
      return s + (n > 9 ? n - 9 : n);
    }, 0);
    if (sum % 10 === 0) return candidate;
  }
  throw new Error("ISIN fixture checksum");
}
