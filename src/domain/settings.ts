export interface Settings {
  enabled: boolean;
  ttl_hours: number;
}

export const TTL_HOURS: readonly number[] = [1, 6, 24, 72, 168];

export const DEFAULT_SETTINGS: Settings = {
  enabled: true,
  ttl_hours: 6,
};
