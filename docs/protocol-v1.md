# SIRM-Core task protocol v1

Status: IMPLEMENTED for the operation set below.

All endpoints consume UTF-8 JSON. Duplicate object keys, JSON floating-point values, non-standard numeric constants, unknown fields, noncanonical rational values, and oversized requests are rejected.

## Resource limits

| Resource | Limit |
|---|---:|
| HTTP body | 2 MiB plus a small JSON envelope allowance |
| Canonical compute task | 2 MiB |
| Rational numerator/denominator | 4,096 decimal digits each |
| Scalar expression depth | 64 |
| Scalar expression nodes | 2,048 |
| Matrix rows or columns | 32 |
| Matrix entries | 256 |
| Proof-object v2 | 2 MiB (ARITHION limit) |

## Exact rational encoding

Every rational is encoded as:

```json
{"numerator":"-7","denominator":"12"}
```

The strings must be canonical decimal integers. The denominator must be positive and the fraction reduced. For example, `2/4`, `+1/2`, `01/2`, a JSON number, or a float is rejected.

## GET /v1/capabilities

Returns the versioned capability inventory implemented by the running build.
The response includes the pinned engine metadata, operation identifiers,
supported scalar fields, input/output contract summaries, evidence class,
verification path, and active resource limits.

The inventory contains implemented capabilities only. Planned or reserved
operations are not advertised as available.

## Structured errors

Error responses retain the existing `error` field for compatibility and add
an `error_detail` object for programmatic clients:

```json
{
  "status": "REJECTED",
  "error": "JSON floating-point numbers are not accepted",
  "error_detail": {
    "code": "FLOATING_POINT_FORBIDDEN",
    "message": "JSON floating-point numbers are not accepted",
    "path": null,
    "phase": "json_parsing",
    "retryable": false
  }
}
```

`error_detail.code` is stable for machine handling. `path` identifies the
offending request field when known. `phase` identifies the validation or
execution stage. `retryable` indicates whether an unchanged request may be
retried; contract and capability errors are not retryable.

A syntactically valid request for a recognized operation that is not
implemented by the current build returns `status: UNSUPPORTED` and
`error_detail.code: CAPABILITY_UNAVAILABLE`. It does not execute and never
receives an evidence label. Malformed input, invalid types, unknown expression
syntax, and resource-limit violations return `REJECTED`.

## POST /v1/compute

### Scalar expression over Q

```json
{
  "kind": "scalar-expression",
  "field": "Q",
  "expression": {
    "op": "add",
    "left": {"op": "q", "numerator": "1", "denominator": "3"},
    "right": {"op": "q", "numerator": "2", "denominator": "5"}
  }
}
```

Supported AST nodes:

- `q`: exact rational constant, fields `op,numerator,denominator`.
- `add`, `sub`, `mul`: binary nodes with `left,right`.
- `neg`: unary node with `value`.

### Scalar expression over Q(i)

The scalar field is `Q(i)`. Constants use `gq` with exact rational `real` and `imag` components:

```json
{
  "kind": "scalar-expression",
  "field": "Q(i)",
  "expression": {
    "op": "gq",
    "real": {"numerator": "1", "denominator": "2"},
    "imag": {"numerator": "3", "denominator": "4"}
  }
}
```

A rational `q` constant is also accepted in a Q(i) expression and is embedded with zero imaginary part.

### Matrix operations

The task kind is `matrix`. Field is `Q` or `Q(i)`; operation is `add`, `multiply`, or `trace`.

- Matrix entries over Q use the rational encoding above.
- Matrix entries over Q(i) use exactly `{"real": rational, "imag": rational}`.
- `trace` has only `left`; `add` and `multiply` require `left` and `right`.
- Shape compatibility is enforced by the ARITHION type checker.

Example:

```json
{
  "kind": "matrix",
  "operation": "multiply",
  "field": "Q",
  "left": [
    [{"numerator":"1","denominator":"1"},{"numerator":"2","denominator":"1"}],
    [{"numerator":"3","denominator":"1"},{"numerator":"4","denominator":"1"}]
  ],
  "right": [
    [{"numerator":"2","denominator":"1"},{"numerator":"0","denominator":"1"}],
    [{"numerator":"1","denominator":"1"},{"numerator":"2","denominator":"1"}]
  ]
}
```

## POST /v1/verify/proof-object-v2

The request body contains exactly one field. Its value is the canonical ARITHION proof-object v2 JSON document encoded as a string:

```json
{"proof_object":"<canonical proof-object v2 JSON text>"}
```

The server sends the same UTF-8 bytes to both ARITHION verification paths. The response includes the kernel ID, SHA-256 digest, variable count, assumption count, and both acceptance results.

## Persistent audit behavior

When the HTTP service starts, it opens a SQLite audit ledger. The default location is selected by `SIRM_AUDIT_DB`, `XDG_STATE_HOME`, or `~/.local/state/sirm-core/audit.sqlite3`; `--audit-db` selects an explicit path.

Each POST request reaching the dispatcher is recorded before the HTTP response is returned. This includes successful exact computations, proof-verification outcomes, unsupported operations, contract rejections, malformed JSON, unknown POST endpoints, and oversized bodies. The audit record contains the request digest, response and digest, operation, outcome, evidence label where applicable, engine metadata, execution trace, UTC timestamp, and hash-chain fields.

Request bodies are omitted by default. `--store-payloads` explicitly enables capture of parsed request JSON; use it only with an appropriate data classification and retention policy. The audit database is not exposed over HTTP. Its file and any backups must remain access-controlled.

A configured audit write is mandatory for result release. If the ledger cannot persist an entry, the service returns HTTP 503 with `error_detail.code: AUDIT_PERSISTENCE_FAILED`; it does not return the computed result. The health response reports non-sensitive ledger status without disclosing the database path.

The append-only SQLite ledger uses a SHA-256 hash chain. Verify it with:

```bash
sirm-core audit verify --db /path/to/audit.sqlite3
```

Export a verified ledger to a new JSON Lines file with:

```bash
sirm-core audit export --db /path/to/audit.sqlite3 --output /path/to/audit.jsonl
```

Automatic per-record deletion is disabled. Retention and secure disposal are operator-managed. Verified SQLite online backup is available through `sirm-core audit backup --db PATH --output PATH`; it creates an additional snapshot and sidecar SHA-256 manifest without truncating the active ledger. Verify it with `sirm-core audit verify-backup --db PATH` before moving or restoring it. Restoration preserves the original sequence and chain tip. The manifest is an unkeyed checksum, not a signature. Scheduled rotation, external checkpoints, and disaster-recovery automation remain unimplemented. The hash chain is tamper-evident, not tamper-proof, and is not a digital signature or an independent timestamp. See [audit ledger policy](audit-ledger.md).

## Response and trace

A successful computation returns:

- `status: EXACT_COMPUTATION`;
- normalized exact values, with rational components represented as decimal strings;
- ARITHION version and pinned commit;
- request SHA-256;
- elapsed time;
- ordered trace events supplied by the server.

Proof verification returns either `KERNEL_CHECKED` or `CONDITIONALLY_KERNEL_CHECKED`. A computation result is never relabelled as a theorem merely because exact arithmetic was used.

A rejected or unsupported computation returns HTTP 422 with the run trace. Parse and contract errors return HTTP 400 or 413 as appropriate. Audit persistence failures return HTTP 503. All JSON error responses include `error_detail`; the previous `error` field is retained for compatibility. Unknown endpoints return 404.
