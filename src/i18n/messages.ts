export interface Catalog {
  enable: string;
  enableHint: string;
  ttl: string;
  maintenance: string;
  scan: string;
  scanDone: string;
  clearCache: string;
  cacheCleared: string;
  resetLogs: string;
  logsReset: string;
  dumpLayout: string;
  layoutDumped: string;
  failed: string;
  account: string;
  connectInstantGaming: string;
  accountCurrency: string;
  openAccountSettings: string;
  accountNotice: string;
  dismissNotice: string;
}

export interface Messages extends Omit<Catalog, "scanDone"> {
  ttlOption: (hours: number) => string;
  scanDone: (total: number, matched: number) => string;
}
