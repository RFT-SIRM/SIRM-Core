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

## Response and trace

A successful computation returns:

- `status: EXACT_COMPUTATION`;
- normalized exact values, with rational components represented as decimal strings;
- ARITHION version and pinned commit;
- request SHA-256;
- elapsed time;
- ordered trace events supplied by the server.

Proof verification returns either `KERNEL_CHECKED` or `CONDITIONALLY_KERNEL_CHECKED`. A computation result is never relabelled as a theorem merely because exact arithmetic was used.

A rejected request returns HTTP 400, 413, or 422 as appropriate, together with a rejection message and available trace. Unknown endpoints return 404.
