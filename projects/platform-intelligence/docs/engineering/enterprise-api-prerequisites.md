# Enterprise API prerequisites

Documentation access date: 29 December 2026.

This matrix lists what an enterprise administrator would need before each source could execute. It is not a claim that enterprise connectivity has been validated. The demonstration environment remains credential-free. DE-02 did not create an application registration, service principal, credential, or live tenant connection.

Catalog: `config/contracts/source-catalog-1.json`.

## Shared prerequisites

| Prerequisite | Applies to | Mandatory? |
| --- | --- | --- |
| Microsoft Entra application and unattended credential | All API sources | Yes for enterprise execution |
| Audience-specific tokens | Power BI `https://analysis.windows.net/powerbi/api`; Graph `https://graph.microsoft.com`; Fabric resource documented on each Fabric API page | Yes |
| No interactive or delegated user login | All enterprise sources | Yes. Decision 1 |
| Secrets outside source control | All enterprise sources | Yes |
| Live integration validation | All sources | Yes before production claims |

Power BI admin APIs that support service principal authentication document that the app must not have admin-consent-required Power BI permissions, and that **Service principals can access read-only admin APIs** must be enabled. A troubleshooting page that mentions application permissions and admin consent conflicts with the admin API reference pages. That conflict remains unresolved until live testing.

## Source matrix

| Source | Token audience | Application permissions | Tenant settings / roles | Resource access | Optional? |
| --- | --- | --- | --- | --- | --- |
| Power BI admin sources | Power BI | None of the admin-consent-required Power BI application permissions | Fabric administrator or allowed service principal; read-only admin API setting | Tenant admin scope | No for foundation admin sources |
| Scanner schema/expressions | Power BI | Same | Metadata scanning fully enabled | Same | Optional enrichment |
| Refresh history | Power BI | Dataset.Read.All or Dataset.ReadWrite.All as documented | None of the admin API settings | Dataset Write | Detail source |
| Get Gateways | Power BI | Dataset.Read.All or Dataset.ReadWrite.All as documented | None documented for service principal | Gateway admin | Restricted |
| Fabric admin workspaces, items Preview, tenant settings | Fabric | None documented as Graph-style application permissions | Fabric administrator or service principal | Tenant admin scope | Preview items optional |
| Fabric Core items | Fabric | Workspace.Read.All for delegated; service principal documented | None | Viewer workspace role | GA fallback |
| Graph users and license assignment | Graph | `User.Read.All` or documented higher | None | Directory read | No |
| Graph groups | Graph | Page lists `Group-NestingSupport.ReadWrite.All` as least privileged and `Group.Read.All` as higher | None | Directory read | No. Live permission confirmation required |
| Graph group members | Graph | `GroupMember.Read.All` or documented alternatives | None | Directory read | No |
| Graph service principals | Graph | `Application.Read.All` | None | Directory read | Enhancement |
| Graph subscribed SKUs | Graph | `LicenseAssignment.Read.All` | None | Directory read | No |
| Graph licenseDetails | Graph | Application: not supported | Delegated role required | User license read | Unsupported for unattended use |
| Capacity overview events | Not a REST inventory token | Eventstream / Real-Time hub configuration | Capacity admin visibility | Capacity | Optional telemetry |
| Capacity Metrics app | App install, not REST inventory | None | Capacity admin | App workspace | Optional export |
| Supplementary evidence | None | None | Organization process | File or system access | Depends on KPI |

## Mandatory versus optional

Mandatory for a useful unattended foundation: Entra app, audience tokens, Power BI admin API tenant setting, Graph user/group/SKU permissions, Fabric admin workspace access, and organization policy files.

Optional enhancements: Preview admin items, scanner schema/expressions, capacity telemetry, unused-artifact Preview API, sensitivity labels.

## Demonstration constraint

Kinfield remains fully local. No credential is required to run the current pipeline or the DE-02 catalog tests.
