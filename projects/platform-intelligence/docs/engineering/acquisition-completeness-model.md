# Acquisition completeness model

Completeness is recorded per task and summarized per run.

| Status | Meaning |
| --- | --- |
| `complete` | Required evidence for the declared scope was committed. |
| `complete_empty` | The API returned a successful empty collection and paging finished. |
| `partial` | Some evidence was committed, but the declared scope is incomplete. |
| `failed` | The task failed and no complete evidence was committed. |
| `blocked` | A required parent did not provide a usable inventory. |
| `unavailable` | The endpoint or evidence window is unavailable. This is not an empty success. |
| `unauthorized` | Authorization or resource visibility prevented acquisition. This is not an empty success. |
| `unsupported` | The source is not supported for unattended acquisition. |
| `disabled` | An optional source is disabled for this profile. |
| `not_due` | The scheduling policy did not select the source. |
| `duplicate` | The logical acquisition scope was already committed. |

Missing permissions are not recorded as no permissions. Missing membership evidence is not recorded as no members. Missing refresh history is not recorded as no refreshes. Restricted inventory is not recorded as complete tenant inventory. Disabled Preview sources are not recorded as successful empty collections.

Where expected counts are unknown, the engine does not invent completeness percentages. Completeness metadata is available for DE-05, DE-06, and DE-07.
