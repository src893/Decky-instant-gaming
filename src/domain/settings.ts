export interface Settings {
  enabled: boolean;
  ttl_hours: number;
}

const HOURS_PER_DAY = 24;
const DAYS_PER_WEEK = 7;
const DAYS_IN_LONG_TTL = 3;
export const DEFAULT_TTL_HOURS = 6;

export const TTL_HOURS: readonly number[] = [
  1,
  DEFAULT_TTL_HOURS,
  HOURS_PER_DAY,
  DAYS_IN_LONG_TTL * HOURS_PER_DAY,
  DAYS_PER_WEEK * HOURS_PER_DAY,
];

export const DEFAULT_SETTINGS: Settings = {
  enabled: true,
  ttl_hours: DEFAULT_TTL_HOURS,
};
