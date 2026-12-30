# Silver directory identity implementation

`directory_principal` stores users, groups, and service principals. Native Graph identifiers are preferred. Display names and email addresses are not used as identity keys.

Workspace access identifiers such as `user1@kinfield.example` are resolved through Graph user principal names when that evidence is available. Unresolved references are retained in `unresolved_principal` and on the access row.

Direct membership uses `membership_kind=direct`. Source-reported transitive membership uses `membership_kind=transitive_source`. Local traversal is not substituted for source evidence.

Unauthorized membership observations are recorded as unauthorized completeness. They are not written as empty groups.
