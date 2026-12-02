from decimal import ROUND_DOWN, Decimal
from enum import Enum

import pydantic

from pixi_diff_to_markdown.markdown import (
    generate_markdown_table_header,
    generate_table_line,
)


class VulnerabilityStatus(Enum):
    RESOLVED = "resolved"
    REMAINING = "remaining"


class EpssScore(pydantic.BaseModel):
    # rank among all scored CVEs, 0.0-1.0
    percentile: float


class VulnerablePackage(pydantic.BaseModel):
    package: str
    version: str


class Vulnerability(pydantic.BaseModel):
    """A vulnerability of the lock file before `pixi audit fix --json` updated it."""

    id: str
    status: VulnerabilityStatus
    epss: EpssScore | None = None
    known_exploited: bool = False
    packages: list[VulnerablePackage] = []
    url: str | None = None


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _percentile(epss: EpssScore | None) -> str:
    if epss is None:
        return "Unknown"
    # truncate, so a percentile never looks higher than it is
    percent = Decimal(str(epss.percentile)) * 100
    return str(percent.quantize(Decimal("0.1"), rounding=ROUND_DOWN))


def generate_vulnerabilities(vulnerabilities: list[Vulnerability]) -> str:
    if not vulnerabilities:
        return ""
    lines = [
        "# Vulnerabilities",
        "",
        generate_markdown_table_header(
            ["Vulnerability", "Packages", "EPSS percentile", "Status"]
        ),
    ]
    for vulnerability in vulnerabilities:
        name = _cell(vulnerability.id)
        if vulnerability.url is not None and vulnerability.url.startswith("https://"):
            name = f"[{name}]({vulnerability.url})"
        if vulnerability.known_exploited:
            name += " (known exploited)"
        packages = ", ".join(
            _cell(f"{package.package} {package.version}")
            for package in vulnerability.packages
        )
        lines.append(
            generate_table_line(
                name,
                packages,
                _percentile(vulnerability.epss),
                vulnerability.status.value.capitalize(),
            )
        )
    return "\n".join(lines) + "\n\n"
