# Silver access implementation

Workspace role assignments and artifact permission assignments remain separate tables.

Workspace roles preserve source values such as `Admin`, `Member`, `Contributor`, `Viewer`, and `None`. Unknown roles are not remapped.

Artifact permissions come from Scanner report and dataset users, admin inventory users, and `supplementary.item_permissions`. Scanner and workspace-role evidence are not combined into effective access.

Missing or unauthorized access evidence is not interpreted as an absence of administrators.
