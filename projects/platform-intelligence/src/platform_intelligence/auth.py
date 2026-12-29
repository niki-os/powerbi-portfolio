"""Authentication providers for demonstration and enterprise execution."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol

from platform_intelligence.clock import Clock
from platform_intelligence.destinations import FAMILY_AUDIENCES


class AuthenticationError(Exception):
    """Token acquisition failed."""


@dataclass(frozen=True)
class AccessToken:
    token: str
    audience: str
    family: str
    expires_at: datetime
    token_type: str = "Bearer"
    fictional: bool = False

    def expired(self, now: datetime) -> bool:
        return now >= self.expires_at


class AuthenticationProvider(Protocol):
    provider_type: str

    def acquire(self, family: str, audience: str) -> AccessToken: ...

    def invalidate(self, family: str) -> None: ...

    def renew(self, family: str, audience: str) -> AccessToken: ...


class SimulatedAuthProvider:
    provider_type = "simulated"

    def __init__(
        self,
        clock: Clock | None = None,
        *,
        lifetime_seconds: int = 3600,
        scenario: str = "valid",
        permissions: set[str] | None = None,
        tenant_settings: dict[str, bool] | None = None,
        resource_access: set[str] | None = None,
        application_id: str = "fictional-app-kinfield-demo",
        tenant_id: str = "fictional-tenant-kinfield",
    ):
        self.clock = clock or Clock()
        self.lifetime_seconds = lifetime_seconds
        self.scenario = scenario
        self.permissions = permissions if permissions is not None else {
            "User.Read.All",
            "Group.Read.All",
            "GroupMember.Read.All",
            "Application.Read.All",
            "Directory.Read.All",
            "Organization.Read.All",
        }
        self.tenant_settings = tenant_settings if tenant_settings is not None else {
            "Service principals can access read-only admin APIs": True,
            "Service principals can use Fabric APIs": True,
        }
        self.resource_access = resource_access
        self.application_id = application_id
        self.tenant_id = tenant_id
        self._cache: dict[str, AccessToken] = {}
        self.acquisitions = 0

    def acquire(self, family: str, audience: str) -> AccessToken:
        if self.scenario == "acquisition_failure":
            raise AuthenticationError("Simulated token acquisition failed.")
        if self.scenario == "missing":
            raise AuthenticationError("Simulated authentication produced no token.")
        cached = self._cache.get(family)
        now = self.clock.now()
        if cached and not cached.expired(now) and self.scenario != "expired":
            return cached
        expected = FAMILY_AUDIENCES.get(family)
        if expected and audience.rstrip("/") != expected.rstrip("/"):
            raise AuthenticationError(f"Requested audience {audience} does not match family {family}.")
        expires = now + timedelta(seconds=self.lifetime_seconds)
        if self.scenario == "expired":
            expires = now - timedelta(seconds=1)
        token_audience = audience
        token_family = family
        if self.scenario == "wrong_audience":
            token_family = "graph" if family != "graph" else "powerbi"
            token_audience = "https://graph.microsoft.com" if family != "graph" else "https://analysis.windows.net/powerbi/api"
        token = AccessToken(
            token=f"sim.{token_family}.{self.application_id}.{int(expires.timestamp())}",
            audience=token_audience,
            family=family,
            expires_at=expires,
            fictional=True,
        )
        self._cache[family] = token
        self.acquisitions += 1
        return token

    def invalidate(self, family: str) -> None:
        self._cache.pop(family, None)

    def renew(self, family: str, audience: str) -> AccessToken:
        self.invalidate(family)
        previous = self.scenario
        if self.scenario == "expired":
            self.scenario = "valid"
        token = self.acquire(family, audience)
        self.scenario = previous if previous != "expired" else "valid"
        return token


class EnterpriseAuthProvider:
    """Client-credentials provider. Tests inject a credential object; live tokens are not acquired in DE-03."""

    provider_type = "enterprise_service_principal"

    def __init__(
        self,
        tenant_id: str,
        client_id: str,
        credential,
        clock: Clock | None = None,
        *,
        max_renewals: int = 1,
    ):
        if not tenant_id or not client_id:
            raise AuthenticationError("Enterprise authentication requires tenant and client identifiers.")
        if credential is None:
            raise AuthenticationError("Enterprise authentication requires a credential provider.")
        self.tenant_id = tenant_id
        self.client_id = client_id
        self.credential = credential
        self.clock = clock or Clock()
        self.max_renewals = max_renewals
        self._cache: dict[str, AccessToken] = {}
        self._renewals = 0

    @classmethod
    def from_environment(cls, clock: Clock | None = None) -> "EnterpriseAuthProvider":
        tenant_id = os.environ.get("PLATFORM_INTELLIGENCE_TENANT_ID", "")
        client_id = os.environ.get("PLATFORM_INTELLIGENCE_CLIENT_ID", "")
        secret = os.environ.get("PLATFORM_INTELLIGENCE_CLIENT_SECRET", "")
        if not tenant_id or not client_id or not secret:
            raise AuthenticationError("Enterprise mode requires tenant, client, and credential environment variables.")
        try:
            from azure.identity import ClientSecretCredential
        except ImportError as exc:
            raise AuthenticationError("azure-identity is required for enterprise authentication.") from exc
        credential = ClientSecretCredential(tenant_id=tenant_id, client_id=client_id, client_secret=secret)
        return cls(tenant_id, client_id, credential, clock)

    def acquire(self, family: str, audience: str) -> AccessToken:
        cached = self._cache.get(family)
        now = self.clock.now()
        if cached and cached.expires_at - timedelta(seconds=60) > now:
            return cached
        scope = audience.rstrip("/") + "/.default"
        try:
            result = self.credential.get_token(scope)
        except Exception as exc:
            raise AuthenticationError("Enterprise token acquisition failed.") from exc
        expires = datetime.fromtimestamp(result.expires_on, tz=timezone.utc)
        token = AccessToken(token=result.token, audience=audience, family=family, expires_at=expires, fictional=False)
        self._cache[family] = token
        return token

    def invalidate(self, family: str) -> None:
        self._cache.pop(family, None)

    def renew(self, family: str, audience: str) -> AccessToken:
        if self._renewals >= self.max_renewals:
            raise AuthenticationError("Authentication renewal limit reached.")
        self._renewals += 1
        self.invalidate(family)
        return self.acquire(family, audience)
