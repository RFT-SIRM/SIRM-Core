# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""SIRM-Core: execution and evidence-control core for the SIRM architecture."""

__version__ = "0.2.0rc1"

from sirm_core.runtime import SIRMRuntime

__all__ = ["SIRMRuntime", "__version__"]
