import type { Messages } from "./messages";

export const fr: Messages = {
  enable: "Afficher les prix Instant Gaming",
  enableHint: "Ajoute le prix à côté du prix Steam dans votre liste de souhaits",
  ttl: "Délai d'actualisation des prix",
  ttlOption: (hours) =>
    hours >= 72 ? `${hours / 24} jours` : hours === 1 ? "1 heure" : `${hours} heures`,
  language: "Langue",
  maintenance: "Maintenance",
  scan: "Scanner toute la wishlist",
  scanDone: (total, matched) => `${matched} jeux sur ${total} ont un prix Instant Gaming`,
  clearCache: "Vider le cache des prix",
  cacheCleared: "Cache des prix vidé",
  resetLogs: "Réinitialiser les logs du plugin",
  logsReset: "Logs du plugin réinitialisés",
  dumpLayout: "Journaliser la structure de la wishlist",
  layoutDumped: "Structure écrite dans le log du plugin",
  failed: "Échec de l'action, consultez le log du plugin",
};
