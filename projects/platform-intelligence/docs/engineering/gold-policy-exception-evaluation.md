# Gold policy and exception evaluation

Exceptions are applied only when type, workspace, approval, and effective period match the approved contract.

- Unrelated exceptions are not applied.
- Expired or revoked exceptions are not applied.
- Unknown approval status is not silently treated as approved.
- Historical Kinfield exception records carry explicit `approval_status` values.

Approved exceptions remain visible in `fact_governance_exception` and `vw_governance_exceptions`.
