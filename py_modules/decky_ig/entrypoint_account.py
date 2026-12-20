from decky_ig.application.account_service import AccountPayload
from decky_ig.application.facade import PluginFacade


class AccountEndpoints:
    """Account callables exposed to the frontend by the plugin class."""

    @property
    def facade(self) -> PluginFacade:
        raise NotImplementedError

    async def account_status(self) -> AccountPayload:
        return await self.facade.account.status()

    async def dismiss_account_notice(self) -> None:
        self.facade.account.dismiss_notice()

    async def follow_account(self) -> AccountPayload:
        return await self.facade.account.follow()

    async def connect_account(self) -> AccountPayload:
        return await self.facade.account.wait_for_sign_in()
