from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import resolve_url


class HtmxAuthenticationMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if (
            request.headers.get("HX-Request") == "true"
            and not request.user.is_authenticated
            and response.status_code == 302
        ):
            login_url = resolve_url(settings.LOGIN_URL)
            location = response.get("Location", "")

            if location.startswith(login_url + "?"):
                return HttpResponse(
                    status=200,
                    headers={"HX-Redirect": login_url}
                )

        return response