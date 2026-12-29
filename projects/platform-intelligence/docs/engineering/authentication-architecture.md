# Authentication architecture

DE-03 implements interchangeable authentication providers. Extractors do not acquire tokens.

## Interface

A provider can acquire a token for an API family and audience, report expiration, cache tokens, invalidate a family cache, and renew a token. A clock abstraction supports deterministic tests.

## Simulated provider

The demonstration provider issues fictional tokens of the form `sim.{family}.{application}.{expiry}`. Those tokens are not usable against Microsoft services.

Supported scenarios include valid, expired, wrong audience, missing token, acquisition failure, missing Graph permission, disabled tenant setting, and insufficient resource access.

Simulated authorization is a contract check against fictional tenant state. It does not validate Microsoft's authorization implementation.

## Enterprise provider

Azure Identity was selected over a direct MSAL wrapper because `ClientSecretCredential` already implements the client-credentials flow and can later be replaced by certificate or workload-identity credentials without changing extraction logic.

DE-03 does not create an application registration, does not acquire real Microsoft tokens, and does not implement delegated authentication.

Configuration uses environment variables:

- `PLATFORM_INTELLIGENCE_TENANT_ID`
- `PLATFORM_INTELLIGENCE_CLIENT_ID`
- `PLATFORM_INTELLIGENCE_CLIENT_SECRET`

Example enterprise configuration contains placeholders only. Tests inject a mocked credential.

## Audiences

| Family | Audience |
| --- | --- |
| Power BI | `https://analysis.windows.net/powerbi/api` |
| Fabric | `https://api.fabric.microsoft.com` |
| Graph | `https://graph.microsoft.com` |

Tokens are cached per family. A Power BI token is rejected by Graph simulation.

## Renewal

The client renews once when a 401 response identifies an expired token. Other 401 responses are not treated as expiry. Enterprise renewal is bounded.

## Unresolved documentation

Power BI admin 401 and admin-consent documentation remains unresolved. The simulator does not present one conflicting statement as proven Microsoft behavior.
