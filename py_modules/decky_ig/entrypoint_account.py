from decky_ig.application.account_service import AccountPayload
from decky_ig.application.facade import PluginFacade
from decky_ig.domain.locale import Texts


class AccountEndpoints:
    """Account and text callables exposed to the frontend by the plugin class."""

    @property
    def facade(self) -> PluginFacade:
        raise NotImplementedError

    async def account_status(self) -> AccountPayload:
        return await self.facade.account.status()

    async def dismiss_account_notice(self) -> None:
        self.facade.account.dismiss_notice()

    async def follow_account(self) -> AccountPayload:
        return await self.facade.account.follow()

    async def get_messages(self, language: str | None = None) -> Texts:
        return self.facade.get_messages(language)

    async def connect_account(self) -> AccountPayload:
        return await self.facade.account.wait_for_sign_in()
