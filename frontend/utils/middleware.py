from asgiref.sync import async_to_sync, iscoroutinefunction, markcoroutinefunction
from utils.helpers import get_user_staff_details


class UserStaffDetailsMiddleware:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response):
        self.get_response = get_response
        self.async_mode = iscoroutinefunction(get_response)
        if self.async_mode:
            markcoroutinefunction(self)

    def __call__(self, request):
        if self.async_mode:
            return self.__acall__(request)

        if request.path != '/refresh/':
            request.user_staff_details = async_to_sync(get_user_staff_details)(
                request,
                fetch_user=False,
            )

        return self.get_response(request)

    async def __acall__(self, request):
        # Keep the original destination so refresh_token can return to it.
        if request.path != '/refresh/':
            request.user_staff_details = await get_user_staff_details(
                request,
                fetch_user=False,
            )

        return await self.get_response(request)
