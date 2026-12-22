const PAGE_TEXT = {
  en: { unavailable: 'Unavailable', outOfStock: 'Out of stock', ask: 'Refresh the Instant Gaming price?', yes: 'Refresh', no: 'Cancel' },
  fr: { unavailable: 'Indisponible', outOfStock: 'Hors stock', ask: 'Actualiser le prix Instant Gaming ?', yes: 'Actualiser', no: 'Annuler' },
  de: { unavailable: 'Nicht verfügbar', outOfStock: 'Nicht auf Lager', ask: 'Instant-Gaming-Preis aktualisieren?', yes: 'Aktualisieren', no: 'Abbrechen' },
  it: { unavailable: 'Non disponibile', outOfStock: 'Esaurito', ask: 'Aggiornare il prezzo di Instant Gaming?', yes: 'Aggiorna', no: 'Annulla' },
  ko: { unavailable: '이용 불가', outOfStock: '품절', ask: 'Instant Gaming 가격을 새로 고칠까요?', yes: '새로 고침', no: '취소' },
  es: { unavailable: 'No disponible', outOfStock: 'Agotado', ask: '¿Actualizar el precio de Instant Gaming?', yes: 'Actualizar', no: 'Cancelar' },
  'es-419': { unavailable: 'No disponible', outOfStock: 'Agotado', ask: '¿Actualizar el precio de Instant Gaming?', yes: 'Actualizar', no: 'Cancelar' },
  'zh-cn': { unavailable: '不可用', outOfStock: '缺货', ask: '刷新 Instant Gaming 价格？', yes: '刷新', no: '取消' },
  'zh-tw': { unavailable: '無法購買', outOfStock: '缺貨', ask: '要更新 Instant Gaming 價格嗎？', yes: '更新', no: '取消' },
  ru: { unavailable: 'Недоступно', outOfStock: 'Нет в наличии', ask: 'Обновить цену Instant Gaming?', yes: 'Обновить', no: 'Отмена' },
  th: { unavailable: 'ไม่พร้อมจำหน่าย', outOfStock: 'สินค้าหมด', ask: 'รีเฟรชราคา Instant Gaming หรือไม่?', yes: 'รีเฟรช', no: 'ยกเลิก' },
  ja: { unavailable: '利用不可', outOfStock: '在庫切れ', ask: 'Instant Gaming の価格を更新しますか？', yes: '更新', no: 'キャンセル' },
  pt: { unavailable: 'Indisponível', outOfStock: 'Esgotado', ask: 'Atualizar o preço do Instant Gaming?', yes: 'Atualizar', no: 'Cancelar' },
  'pt-br': { unavailable: 'Indisponível', outOfStock: 'Esgotado', ask: 'Atualizar o preço da Instant Gaming?', yes: 'Atualizar', no: 'Cancelar' },
  pl: { unavailable: 'Niedostępne', outOfStock: 'Brak w magazynie', ask: 'Odświeżyć cenę z Instant Gaming?', yes: 'Odśwież', no: 'Anuluj' },
  da: { unavailable: 'Ikke tilgængelig', outOfStock: 'Udsolgt', ask: 'Opdater prisen fra Instant Gaming?', yes: 'Opdater', no: 'Annuller' },
  nl: { unavailable: 'Niet beschikbaar', outOfStock: 'Uitverkocht', ask: 'Instant Gaming-prijs vernieuwen?', yes: 'Vernieuwen', no: 'Annuleren' },
  fi: { unavailable: 'Ei saatavilla', outOfStock: 'Loppuunmyyty', ask: 'Päivitetäänkö Instant Gaming -hinta?', yes: 'Päivitä', no: 'Peruuta' },
  no: { unavailable: 'Ikke tilgjengelig', outOfStock: 'Utsolgt', ask: 'Oppdatere prisen fra Instant Gaming?', yes: 'Oppdater', no: 'Avbryt' },
  sv: { unavailable: 'Ej tillgänglig', outOfStock: 'Slutsåld', ask: 'Uppdatera priset från Instant Gaming?', yes: 'Uppdatera', no: 'Avbryt' },
  hu: { unavailable: 'Nem elérhető', outOfStock: 'Elfogyott', ask: 'Frissíted az Instant Gaming árát?', yes: 'Frissítés', no: 'Mégse' },
  cs: { unavailable: 'Nedostupné', outOfStock: 'Vyprodáno', ask: 'Aktualizovat cenu na Instant Gaming?', yes: 'Aktualizovat', no: 'Zrušit' },
  ro: { unavailable: 'Indisponibil', outOfStock: 'Stoc epuizat', ask: 'Actualizezi prețul Instant Gaming?', yes: 'Actualizează', no: 'Anulează' },
  tr: { unavailable: 'Mevcut değil', outOfStock: 'Stokta yok', ask: 'Instant Gaming fiyatı yenilensin mi?', yes: 'Yenile', no: 'İptal' },
  bg: { unavailable: 'Недостъпно', outOfStock: 'Изчерпан', ask: 'Да се обнови ли цената от Instant Gaming?', yes: 'Обнови', no: 'Отказ' },
  el: { unavailable: 'Μη διαθέσιμο', outOfStock: 'Εξαντλήθηκε', ask: 'Ανανέωση της τιμής Instant Gaming;', yes: 'Ανανέωση', no: 'Ακύρωση' },
  ar: { unavailable: 'غير متوفر', outOfStock: 'غير متوفر', ask: 'هل تريد تحديث سعر Instant Gaming؟', yes: 'تحديث', no: 'إلغاء' },
  uk: { unavailable: 'Недоступно', outOfStock: 'Немає в наявності', ask: 'Оновити ціну Instant Gaming?', yes: 'Оновити', no: 'Скасувати' },
  vi: { unavailable: 'Không có sẵn', outOfStock: 'Hết hàng', ask: 'Làm mới giá Instant Gaming?', yes: 'Làm mới', no: 'Hủy' },
};

const LANGUAGE_ALIASES = {
  zh: 'zh-cn',
  'zh-hans': 'zh-cn',
  'zh-sg': 'zh-cn',
  'zh-hant': 'zh-tw',
  'zh-hk': 'zh-tw',
  'zh-mo': 'zh-tw',
  nb: 'no',
  nn: 'no',
  'es-mx': 'es-419',
  'es-ar': 'es-419',
  'es-cl': 'es-419',
  'es-co': 'es-419',
  'es-pe': 'es-419',
  'es-ve': 'es-419',
  'es-us': 'es-419',
};

function pageText() {
  const lang = (document.documentElement.lang || navigator.language || 'en').toLowerCase();
  const primary = lang.split('-')[0];
  const candidates = [lang, LANGUAGE_ALIASES[lang], primary, LANGUAGE_ALIASES[primary]];
  return PAGE_TEXT[candidates.find((key) => key && PAGE_TEXT[key])] ?? PAGE_TEXT.en;
}
