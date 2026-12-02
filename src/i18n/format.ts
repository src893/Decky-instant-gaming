const HOURS_PER_DAY = 24;

export function fill(
  template: string,
  values: Readonly<Record<string, string | number>>,
): string {
  return template.replace(/\{(\w+)\}/g, (match, key: string) =>
    key in values ? String(values[key]) : match,
  );
}

export function ttlLabel(hours: number, tag: string): string {
  const wholeDays = hours >= HOURS_PER_DAY && hours % HOURS_PER_DAY === 0;
  const unit = wholeDays ? "day" : "hour";
  const amount = wholeDays ? hours / HOURS_PER_DAY : hours;
  try {
    return new Intl.NumberFormat(tag, { style: "unit", unit, unitDisplay: "long" }).format(amount);
  } catch {
    return `${amount} ${unit}${amount === 1 ? "" : "s"}`;
  }
}
