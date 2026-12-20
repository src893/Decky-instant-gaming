export interface AccountStatus {
  currency: string | null;
  notice: boolean;
}

export const NO_ACCOUNT: AccountStatus = { currency: null, notice: false };
