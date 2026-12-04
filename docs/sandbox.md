# Portable page workspace

`make sandbox SANDBOX_PAGE=N` exports the selected canonical page XML with its
referenced assets and shared tools. The snapshot manifest records original paths
and revisions. Keep `.sandbox/manifest.json` unchanged.

Edit only the requested page and use page-specific names for new variants.
Shared runtime and existing shared assets remain read-only for return import.
No credentials or local `.env` files belong in the archive.

`make unzip SANDBOX_ZIP=path/to/returned.zip` checks archive paths, page scope,
asset references, baseline conflicts and print quality before publishing a
validated transaction. It backs up replaced material and never executes returned
code. A conflict preserves the current checkout instead of overwriting newer work.

See [sandbox agent instructions](sandbox-agent.md) and `scripts/sandbox.py` for
the implementation. Test round trips use temporary books.
