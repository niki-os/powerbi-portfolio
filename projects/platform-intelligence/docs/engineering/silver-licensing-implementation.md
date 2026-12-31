# Silver licensing implementation

Supported unattended licensing uses `graph.user_license_assignments` and `graph.subscribed_skus`. `assignedLicenses` and `licenseAssignmentStates` are both consumed. Direct and group assignment origins remain distinguishable. Multiple origins for one principal and SKU do not create additional canonical licensed users.

The unsupported unattended `graph.license_details` contract remains an explicit limitation. Legacy license-detail evidence is retained for historical Gold compatibility until DE-07.

Assignment does not imply purchase cost, product usage, or employment status.
