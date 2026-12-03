export interface ScanReport {
  total: number;
  matched: number;
}

const isCount = (value: unknown): value is number =>
  typeof value === "number" && Number.isInteger(value) && value >= 0;

/** Validates what the backend returned instead of trusting a cast. */
export function parseScanReport(result: unknown): ScanReport {
  const { total, matched } = (result ?? {}) as Record<string, unknown>;
  if (!isCount(total) || !isCount(matched) || matched > total) {
    throw new TypeError("invalid scan report");
  }
  return { total, matched };
}
