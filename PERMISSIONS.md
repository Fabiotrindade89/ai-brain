# Permissions

Default: read only the files expressly authorized for the current task. Writes require an explicit scope. Never assume a historical authorization remains valid.

Require specific approval for external publishing, financial commitments, deletion, global configuration changes, access to new projects and irreversible actions.

If an unauthorized change occurs: stop, preserve evidence, report affected components and await authorization before repair or rollback. Do not conceal or silently reverse the incident.

Use actual technical access controls. A directory owned by one user does not isolate processes running under that same identity. Never put secrets into shared Markdown or commit them to Git.
