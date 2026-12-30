# Semantic model definition security

Semantic model definitions can contain DAX, Power Query, connection details, SQL, RLS expressions, and internal names.

## Logging

Ordinary logs and run summaries do not include definition bodies, encoded payloads, decoded payloads, raw expressions, or authorization tokens. The fictional sentinel `KINFIELD-MODEL-SENTINEL-4e1c` is retained in original evidence and excluded from ordinary logs and sanitized scenario output.

## Untrusted parts

Invalid Base64, unsupported payload types, duplicate paths, absolute paths, UNC paths, drive-qualified paths, and parent-directory traversal are recorded as limitations. Unsafe paths cannot write outside the designated inspection location.

## Runtime storage

Original definitions are stored under the gitignored runtime directory. Git exclusion is not an enterprise access-control mechanism. Local filesystem permissions remain an operational limitation.

## Safe inspection

Decoded inspection is labeled, stored separately, and linked to the original checksum. It is not represented as the unmodified source response.

## Expressions

Acquired DAX, Power Query, partition queries, and RLS expressions are not executed. The framework does not connect to referenced data sources.

## Remaining enterprise requirements

Live permission validation, tenant settings, encrypted sensitivity labels, and enterprise secret handling remain unvalidated.
