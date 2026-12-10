# Reproduce an archived inventory report offline

Use the original Divine task-inventory ZIP and the saved GitHub Actions artifact
metadata for the same artifact. The rehearsal uses Python 3.11 or later and the
standard library. It makes no network requests.

```powershell
py -3 -m coordination_fabric.inventory_handoff create inventory.zip artifact.json handoff.zip
py -3 -m coordination_fabric.inventory_handoff verify handoff.zip
```

On Linux, substitute `python3` for `py -3`. Run the verification command from a
checkout of this tool. The original source files can remain on the originating
computer after the handoff ZIP has been created.

The handoff contains the original ZIP and metadata, the canonical six-repository
B10 JSON, and a manifest with the input order, schemas, observation timestamp,
artifact ID, byte counts, and SHA-256 digests. The two commands return identical
receipts for the same pack. The report's observation time comes from the frozen
inventory. Repeated builds from identical input bytes create identical ZIPs.

Verification checks all entries against the manifest, imports the saved bytes
into a fresh SQLite database, and compares the newly generated JSON with the
packaged report. It exits nonzero and identifies the affected item when the
handoff is missing a file, the digest disagrees, or the report cannot be
reproduced. A failed import removes its temporary database. Creation requires a
new output filename on a filesystem that supports hard links. The completed ZIP
is published atomically, so an interruption during preparation leaves the final
filename available for a retry.

Keep the expected handoff digest or the original artifact digest from a trusted
source when passing the handoff to another operator. Reproduction verifies internal
consistency. The separate digest provides the reference for source provenance.
