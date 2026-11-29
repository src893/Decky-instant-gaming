export interface Messages {
  enable: string;
  enableHint: string;
  ttl: string;
  ttlOption: (hours: number) => string;
  language: string;
  maintenance: string;
  scan: string;
  scanDone: (total: number, matched: number) => string;
  clearCache: string;
  cacheCleared: string;
  resetLogs: string;
  logsReset: string;
  dumpLayout: string;
  layoutDumped: string;
  failed: string;
}
