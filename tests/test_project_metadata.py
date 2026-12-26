# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import json
from pathlib import Path
import tomllib


ROOT = Path(__file__).resolve().parents[1]


def test_python_package_declares_sirm_and_busl_license():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert metadata["project"]["name"] == "sirm-core"
    assert metadata["project"]["license"] == "BUSL-1.1"
    assert metadata["project"]["version"] == "0.2.0"
    assert any("57f6454d4caecd32f795beae703561c881d8bdf8" in item
               for item in metadata["project"]["dependencies"])


def test_zenodo_metadata_has_author_orcid_and_license():
    metadata = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    assert metadata["license"] == "BUSL-1.1"
    assert metadata["upload_type"] == "software"
    assert metadata["creators"] == [
        {"name": "Zaprudnov, Evgeny", "orcid": "0009-0007-8052-390X"}
    ]


def test_citation_metadata_has_personal_orcid():
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert f'date-released: 2026-12-26' in citation
    assert "https://orcid.org/0009-0007-8052-390X" in citation
    assert 'license: "BUSL-1.1"' in citation
    assert 'title: "SIRM-Core: Synthetic Intelligence Reasoning Model Core"' in citation


def test_license_parameters_match_project_metadata():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Licensor: Evgeny Zaprudnov" in license_text
    assert "Additional Use Grant: None" in license_text
    assert "Change Date: 2030-12-25" in license_text
    assert "GPL-2.0-or-later" in license_text
    assert "Business Source License 1.1" in license_text


def test_python_files_have_license_headers():
    source_files = list((ROOT / "src").rglob("*.py"))
    assert source_files
    for path in source_files:
        text = path.read_text(encoding="utf-8")
        assert "SPDX-License-Identifier: BUSL-1.1" in text, path
        assert "Change Date: 2030-12-25" in text, path

def test_release_versions_are_synchronized_across_package_and_archives():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = metadata["project"]["version"]
    zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    package_init = (ROOT / "src/sirm_core/__init__.py").read_text(encoding="utf-8")

    assert zenodo["version"] == version
    assert f'version: "{version}"' in citation
    assert f'__version__ = "{version}"' in package_init
    assert metadata["project"]["dependencies"] == [
        "arithion-core @ git+https://github.com/RFT-SIRM/ARITHION.git@57f6454d4caecd32f795beae703561c881d8bdf8"
    ]
    release_tools = metadata["project"]["optional-dependencies"]["release"]
    assert any(item.startswith("build>=") for item in release_tools)
    assert any(item.startswith("twine>=") for item in release_tools)
    assert any(item.startswith("pip-audit>=") for item in release_tools)
    supported_versions = {
        item for item in metadata["project"]["classifiers"]
        if item.startswith("Programming Language :: Python :: 3.")
    }
    assert supported_versions == {
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
    }
