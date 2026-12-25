# Third-party notices

## ARITHION

SIRM-Core depends on the separately distributed [ARITHION](https://github.com/RFT-SIRM/ARITHION) package, pinned to version 0.2.1 at commit:

`57f6454d4caecd32f795beae703561c881d8bdf8`

The referenced ARITHION release declares the Apache License, Version 2.0. ARITHION is not relicensed under the SIRM-Core Business Source License. It is installed as an independent Python dependency and is not copied into the SIRM-Core source tree.

When redistributing ARITHION itself or a combined distribution that includes ARITHION files, comply with the Apache-2.0 license, including its license and NOTICE requirements where applicable.

## SIRM-Core

The original SIRM-Core source code, tests, examples, and project documentation in this repository are licensed under BUSL-1.1. See the root `LICENSE` file.

## Other dependencies

The SIRM-Core runtime declares no additional third-party Python runtime dependency beyond ARITHION. Pytest is used only as a development/test dependency. Transitive dependency licenses remain those of their respective packages and should be recorded in any future software bill of materials.
