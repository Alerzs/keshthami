# Centralized sign-in for Keshtyar and Keshthami

Run a separate Django service at `auth.keshtyar.app` as the OpenID Connect (OIDC) provider. The provider verifies the SMS code and owns the central account. Keshtyar (`keshtyar.app`) and Keshthami (`keshthami.ir`) are separate OIDC clients. Each site creates its own browser session after it verifies the user's central identity. [OpenID Connect Authorization Code Flow](https://openid.net/specs/openid-connect-core-1_0.html#CodeFlowAuth) · [Django OAuth Toolkit OIDC guide](https://django-oauth-toolkit.readthedocs.io/en/stable/oidc.html)

## Browser sign-in flow

```mermaid
flowchart TD
    open["User opens a protected page on Keshtyar or Keshthami"] --> local{"Does this site have a valid session?"}
    local -->|Yes| page["Site opens the requested page"]
    local -->|No| redirect["Site redirects the browser to the central OIDC provider"]
    redirect --> central{"Does the provider have a valid session?"}
    central -->|No| otp["User enters the SMS code"]
    otp --> verify["Provider verifies and consumes the code"]
    verify --> account["Provider resolves the central account and starts a session"]
    central -->|Yes| code["Provider redirects to the site's callback with an authorization code"]
    account --> code
    code --> token["Site exchanges the code on the server and validates the ID token"]
    token --> linked{"Is the identity linked to an active local account?"}
    linked -->|No| link["Stop sign-in and direct the user to account linking"]
    linked -->|Yes| session["Site starts its own session for the local account"]
    session --> page
```

On the first sign-in, the provider validates and consumes the SMS one-time password (OTP). It looks up the user by verified mobile number and creates an account if registration is enabled. Django then starts the provider's browser session and resumes the pending OIDC request. The provider sends a separate, short-lived authorization code to the client's registered callback. The client's backend redeems that code and uses the verified ID token to identify the user. [OIDC code exchange and ID token validation](https://openid.net/specs/openid-connect-core-1_0.html#TokenEndpoint)

When the same browser later opens a protected Keshthami page, Keshthami redirects it through the provider. The provider recognizes its existing session and issues a new authorization code for Keshthami. The provider and each site set their own host-only session cookies, so this works across `keshtyar.app` and `keshthami.ir`. [Django session cookie settings](https://docs.djangoproject.com/en/5.2/ref/settings/#session-cookie-domain)

## Data ownership

| Component | Data it owns |
| --- | --- |
| Central provider | Central user ID, unique normalized mobile number, phone verification timestamp, and account status. It also manages its Django sessions, expiring OTP challenges, and OIDC grants. |
| Keshtyar | Its browser session, user preferences, and any local account records it needs. |
| Keshthami | Local user accounts, financial identity verification, credit applications, documents, payments, and installments. It maps a central identity to the local user who already owns those records. |

Use a stable, opaque central user ID, such as a UUID, and keep it when the mobile number changes. Django OAuth Toolkit uses the provider user's primary key as `sub` by default. Clients key the identity by `(iss, sub)`, the issuer and subject from the validated ID token. For example, a central subject can map to local Keshthami user `42`, which keeps that user's existing applications and verification history associated with the same account. [Django OAuth Toolkit subject claim](https://django-oauth-toolkit.readthedocs.io/en/stable/oidc.html) · [OIDC claim stability](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability)

For existing users, establish the mapping through an account-linking flow that proves access to both accounts. Start with an authenticated local session, complete the OIDC flow for the central account, and then store the verified issuer and subject against the local user. In the pilot, pre-link a test account. The sample callback below accepts an active, already linked account.

## Configure the Django provider

In the separate provider project, install `django-oauth-toolkit`, enable OIDC, and apply migrations. Use a standard Django session setup and supply the RSA signing key through the deployment's secret store. The example mounts the provider at `/o/`. [Provider configuration](https://django-oauth-toolkit.readthedocs.io/en/stable/oidc.html)

```python
# Provider settings.py
from os import environ

INSTALLED_APPS += ["oauth2_provider"]
LOGIN_URL = "/login/"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

OAUTH2_PROVIDER = {
    "OIDC_ENABLED": True,
    "OIDC_ISS_ENDPOINT": "https://auth.keshtyar.app/o",
    "OIDC_RSA_PRIVATE_KEY": environ["OIDC_RSA_PRIVATE_KEY"],
    "PKCE_REQUIRED": True,
    "SCOPES": {"openid": "Sign in with your central account"},
}
```

```python
# Provider urls.py, alongside the /login/ route
from django.urls import include, path

urlpatterns += [
    path("o/", include("oauth2_provider.urls", namespace="oauth2_provider")),
]
```

Register two confidential applications with the Authorization Code grant and `RS256` ID token signing. Give each application its own client ID and secret, enable PKCE with `S256` in both clients, and register its exact HTTPS callback URL. For these first-party clients, `skip_authorization=True` lets the provider resume the sign-in without a consent screen. [Client setup](https://django-oauth-toolkit.readthedocs.io/en/stable/oidc.html) · [Trusted first-party clients](https://django-oauth-toolkit.readthedocs.io/en/stable/advanced_topics.html#skip-authorization-completely-for-trusted-applications)

| Client | Example registered callback |
| --- | --- |
| Keshtyar | `https://keshtyar.app/sso/callback/` |
| Keshthami | `https://keshthami.ir/sso/callback/` |

Implement `/login/` as a Django form with CSRF protection. Carry the pending provider authorization URL through the form, verify and consume the OTP, and resolve the active central user. After success, call `django.contrib.auth.login()` and redirect to the pending URL after checking it is a safe HTTPS URL on the provider's own host. Keshthami's existing OTP endpoint is a reference for validation and account lookup. Its `token_pair(user)` response is specific to the current SimpleJWT login. [Keshthami OTP handler](../backend/auth_user/views.py) · [Django session login](https://docs.djangoproject.com/en/5.2/topics/auth/default/#how-to-log-a-user-in)

## Connect a Django client

The following snippets demonstrate the Keshthami side of the flow with Authlib. Install `Authlib` and its `requests` dependency in the Django client, and load `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, and `OIDC_CALLBACK_URL` into Django settings from the deployment configuration. Point the site's `/sso/` routes at Django in the reverse proxy. The current Keshthami frontend Nginx configuration explicitly proxies `/api/`, so the sample `/sso/` routes need their own proxy routing. [Authlib Django integration](https://docs.authlib.org/en/stable/oauth2/client/web/django.html) · [Current Nginx configuration](../frontend/nginx.conf)

```python
# sso/models.py
from django.conf import settings
from django.db import models


class SSOIdentity(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    issuer = models.URLField(max_length=255)
    subject = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["issuer", "subject"],
                name="unique_sso_issuer_subject",
            ),
        ]
```

```python
# sso/views.py
from authlib.integrations.base_client import OAuthError
from authlib.integrations.django_client import OAuth
from django.conf import settings
from django.contrib.auth import login
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import redirect
from joserfc.errors import JoseError

from .models import SSOIdentity

oauth = OAuth()
oauth.register(
    "central",
    client_id=settings.OIDC_CLIENT_ID,
    client_secret=settings.OIDC_CLIENT_SECRET,
    server_metadata_url=(
        "https://auth.keshtyar.app/o/.well-known/openid-configuration"
    ),
    client_kwargs={"scope": "openid", "code_challenge_method": "S256"},
)


def sso_start(request):
    return oauth.central.authorize_redirect(request, settings.OIDC_CALLBACK_URL)


def sso_callback(request):
    try:
        token = oauth.central.authorize_access_token(request)
    except (OAuthError, JoseError):
        return HttpResponseBadRequest("Could not complete central sign-in.")

    claims = token.get("userinfo")  # Authlib's validated ID token claims.
    if not claims:
        return HttpResponseBadRequest("Missing central identity.")

    identity = SSOIdentity.objects.select_related("user").filter(
        issuer=claims["iss"],
        subject=claims["sub"],
        user__is_active=True,
    ).first()
    if identity is None:
        return HttpResponseForbidden("Link an active Keshthami account first.")

    login(request, identity.user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("account")
```

```python
# Client urls.py, alongside an authenticated page named account
from django.urls import path

from sso.views import sso_callback, sso_start

urlpatterns += [
    path("sso/start/", sso_start, name="sso-start"),
    path("sso/callback/", sso_callback, name="sso-callback"),
]
```

Add the `sso` app to `INSTALLED_APPS` and create and apply its migration. The sample uses a fixed `account` destination. When adding links to individual applications, keep the intended local path in the client's session and validate it before redirecting. Authlib stores the authorization request state for the browser round trip and validates the ID token before exposing its claims. [Authlib OIDC client](https://docs.authlib.org/en/stable/oauth2/client/web/django.html#django-openid-connect-client)

## Pilot and finance integration

Test first with a protected account page at each site and one user linked to both clients. In a clean browser, sign in through Keshtyar, enter the SMS code, and follow a link to the protected Keshthami page. Verify that Keshthami opens the linked local account without asking for the OTP again. Repeat in a fresh browser to verify that the provider prompts for the OTP when it has no session. Try an unlinked or inactive local account and confirm that it receives no local session.

For the first finance feature, show the user's credit application status in Keshtyar and link to the full details in Keshthami. Keshtyar's backend calls the Keshthami API under that user's identity. Plan a separate API authentication step for this call. The browser callback above creates a Django session, while the current Keshthami REST API authenticates with SimpleJWT. An API integration must validate an access credential intended for Keshthami, resolve it to the local account, and apply the existing ownership and `IsVerified` checks. SMS verification establishes control of a phone number. Financial verification and case access are decided in Keshthami. [REST API authentication settings](../backend/config/settings.py) · [Finance access checks](../backend/finance/views.py) · [Financial verification](../backend/verification/views.py)
