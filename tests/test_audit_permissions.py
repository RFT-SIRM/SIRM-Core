# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import os
import stat

import pytest

from sirm_core.audit import AuditStore


@pytest.mark.skipif(os.name != "posix", reason="POSIX permission semantics")
def test_new_audit_paths_are_owner_only(tmp_path):
    database = tmp_path / "private" / "nested" / "audit.sqlite3"
    store = AuditStore(database)

    assert stat.S_IMODE(database.stat().st_mode) == 0o600
    assert stat.S_IMODE(database.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(database.parent.parent.stat().st_mode) == 0o700

    output = tmp_path / "exports" / "audit.jsonl"
    assert store.export_jsonl(output) == 0
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    assert stat.S_IMODE(output.parent.stat().st_mode) == 0o700
