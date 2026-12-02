import io
import json
from unittest import mock

from typer.testing import CliRunner

from pixi_diff_to_markdown.cli import app

runner = CliRunner()

AUDIT_FIX_DIFF = {
    "version": 1,
    "environment": {
        "default": {
            "linux-64": [
                {
                    "name": "openssl",
                    "before": {
                        "conda": "https://conda.anaconda.org/conda-forge/linux-64/openssl-3.1.0-h0_0.conda"
                    },
                    "after": {
                        "conda": "https://conda.anaconda.org/conda-forge/linux-64/openssl-3.1.1-h0_0.conda"
                    },
                    "type": "conda",
                    "explicit": True,
                }
            ]
        }
    },
    "vulnerabilities": [
        {
            "id": "CVE-2024-3094",
            "status": "resolved",
            "epss": {
                "cve": "CVE-2024-3094",
                "epss": 0.8,
                "percentile": 0.99999,
                "date": "2026-12-01",
            },
            "known_exploited": True,
            "packages": [
                {"package": "openssl", "version": "3.1.0", "ecosystem": "conda-forge"}
            ],
            "url": "https://basilisk.prefix.dev/advisories/BSLK-1",
        },
        {
            "id": "GHSA-9wx4-h78v-vm56",
            "status": "remaining",
            "known_exploited": False,
            "packages": [
                {"package": "requests", "version": "2.31.0", "ecosystem": "PyPI"},
                {"package": "a|b", "version": "1.0", "ecosystem": "PyPI"},
            ],
            "url": "javascript:alert(1)",
        },
    ],
}


def run(diff: dict) -> str:
    with mock.patch("pixi_diff_to_markdown.cli.stdin", io.StringIO(json.dumps(diff))):
        result = runner.invoke(app, ["--merge-dependencies", "no"])
    assert result.exit_code == 0, result.output
    return result.output


def test_vulnerabilities_come_before_the_dependencies():
    output = run(AUDIT_FIX_DIFF)
    vulnerabilities, dependencies = output.split("# default", 1)
    assert vulnerabilities == (
        "# Vulnerabilities\n"
        "\n"
        "|Vulnerability|Packages|EPSS percentile|Status|\n"
        "|-|-|-|-|\n"
        "|[CVE-2024-3094](https://basilisk.prefix.dev/advisories/BSLK-1) (known exploited)|openssl 3.1.0|99.9|Resolved|\n"
        "|GHSA-9wx4-h78v-vm56|requests 2.31.0, a\\|b 1.0|Unknown|Remaining|\n"
        "\n"
    )
    assert "|3.1.0|3.1.1|Patch Upgrade|" in dependencies


def test_update_diffs_are_unchanged():
    diff = {
        key: value for key, value in AUDIT_FIX_DIFF.items() if key != "vulnerabilities"
    }
    assert run(diff).startswith("# default")
