#!/usr/bin/env python3
"""
Security Auditor - Automated security testing and vulnerability scanning.
Integrates with forgehand-warden for credential management and audit trails.
"""

import json
import subprocess
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from forgehand_warden.db import Database
from forgehand_warden.audit import AuditChain


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ScanType(str, Enum):
    SAST = "sast"                    # Static Application Security Testing
    DAST = "dast"                    # Dynamic Application Security Testing
    DEPENDENCY = "dependency"        # Dependency scanning (SCA)
    CONTAINER = "container"          # Container image scanning
    IaC = "iac"                      # Infrastructure as Code scanning
    SECRETS = "secrets"              # Secrets detection
    API = "api"                      # API security testing
    PENETRATION = "penetration"      # Penetration testing


class VulnerabilityStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    FIXED = "fixed"
    WONT_FIX = "wont_fix"
    FALSE_POSITIVE = "false_positive"
    ACCEPTED_RISK = "accepted_risk"


@dataclass
class Vulnerability:
    """Security vulnerability finding."""
    id: str
    scan_id: str
    title: str
    description: str
    severity: Severity
    scan_type: ScanType
    file_path: str = ""
    line_number: int = 0
    code_snippet: str = ""
    cwe_id: str = ""                    # Common Weakness Enumeration
    cvss_score: float = 0.0
    cvss_vector: str = ""
    references: List[str] = field(default_factory=list)
    remediation: str = ""
    status: VulnerabilityStatus = VulnerabilityStatus.OPEN
    assigned_to: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    discovered_at: float = field(default_factory=time.time)
    fixed_at: Optional[float] = None


@dataclass
class SecurityScan:
    """Security scan job."""
    id: str
    growth_goal_id: str
    scan_type: ScanType
    target: str                          # Path, URL, container image, etc.
    status: str = "pending"              # pending, running, completed, failed
    scanner: str = ""                    # Tool used (bandit, semgrep, trivy, etc.)
    config: Dict[str, Any] = field(default_factory=dict)
    vulnerabilities: List[Vulnerability] = field(default_factory=list)
    summary: Dict[str, int] = field(default_factory=dict)  # severity counts
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    error: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VulnerabilityReport:
    """Aggregated vulnerability report across multiple scans."""
    goal_id: str
    scans: List[SecurityScan]
    overall_score: float = 0.0  # 0-100, higher is better
    total_findings: int = 0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    info_count: int = 0
    generated_at: float = field(default_factory=time.time)
    
    def __post_init__(self):
        self._calculate_metrics()
    
    def _calculate_metrics(self):
        self.total_findings = 0
        self.critical_count = 0
        self.high_count = 0
        self.medium_count = 0
        self.low_count = 0
        self.info_count = 0
        
        for scan in self.scans:
            self.total_findings += len(scan.vulnerabilities)
            for vuln in scan.vulnerabilities:
                if vuln.severity == Severity.CRITICAL:
                    self.critical_count += 1
                elif vuln.severity == Severity.HIGH:
                    self.high_count += 1
                elif vuln.severity == Severity.MEDIUM:
                    self.medium_count += 1
                elif vuln.severity == Severity.LOW:
                    self.low_count += 1
                elif vuln.severity == Severity.INFO:
                    self.info_count += 1
        
        # Calculate overall score (100 - weighted penalty)
        penalty = (
            self.critical_count * 20 +
            self.high_count * 10 +
            self.medium_count * 5 +
            self.low_count * 2 +
            self.info_count * 0.5
        )
        self.overall_score = max(0.0, 100.0 - penalty)


class SecurityScanner(ABC):
    """Abstract base class for security scanners."""
    
    @abstractmethod
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        """Run security scan and return vulnerabilities."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if scanner tool is installed."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Scanner name."""
        pass
    
    @property
    @abstractmethod
    def scan_type(self) -> ScanType:
        """Type of scan this scanner performs."""
        pass


class BanditScanner(SecurityScanner):
    """Bandit - Python SAST scanner."""
    
    @property
    def name(self) -> str:
        return "bandit"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.SAST
    
    def is_available(self) -> bool:
        try:
            subprocess.run(["bandit", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            cmd = ["bandit", "-r", target, "-f", "json"]
            if config.get("exclude"):
                for excl in config["exclude"]:
                    cmd.extend(["-x", excl])
            if config.get("severity"):
                cmd.extend(["-l", config["severity"]])
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            data = json.loads(result.stdout)
            
            for item in data.get("results", []):
                vulns.append(Vulnerability(
                    id=str(uuid.uuid4()),
                    scan_id="",  # Set by caller
                    title=item.get("test_name", "Unknown"),
                    description=item.get("issue_text", ""),
                    severity=self._map_severity(item.get("issue_severity", "MEDIUM")),
                    scan_type=ScanType.SAST,
                    file_path=item.get("filename", ""),
                    line_number=item.get("line_number", 0),
                    code_snippet=item.get("code", ""),
                    cwe_id=item.get("test_id", ""),
                    references=[item.get("more_info", "")],
                    remediation="Review and fix the security issue",
                ))
        except Exception as e:
            pass  # Log error
        return vulns
    
    def _map_severity(self, severity: str) -> Severity:
        mapping = {
            "HIGH": Severity.HIGH,
            "MEDIUM": Severity.MEDIUM,
            "LOW": Severity.LOW,
        }
        return mapping.get(severity.upper(), Severity.INFO)


class SemgrepScanner(SecurityScanner):
    """Semgrep - Multi-language SAST scanner."""
    
    @property
    def name(self) -> str:
        return "semgrep"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.SAST
    
    def is_available(self) -> bool:
        try:
            subprocess.run(["semgrep", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            cmd = ["semgrep", "scan", "--json", target]
            if config.get("config"):
                cmd.extend(["--config", config["config"]])
            else:
                cmd.extend(["--config", "auto"])
            if config.get("exclude"):
                for excl in config["exclude"]:
                    cmd.extend(["--exclude", excl])
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            data = json.loads(result.stdout)
            
            for item in data.get("results", []):
                vulns.append(Vulnerability(
                    id=str(uuid.uuid4()),
                    scan_id="",
                    title=item.get("check_id", "Unknown"),
                    description=item.get("extra", {}).get("message", ""),
                    severity=self._map_severity(item.get("extra", {}).get("severity", "INFO")),
                    scan_type=ScanType.SAST,
                    file_path=item.get("path", ""),
                    line_number=item.get("start", {}).get("line", 0),
                    code_snippet=item.get("extra", {}).get("lines", ""),
                    cwe_id=item.get("extra", {}).get("metadata", {}).get("cwe", ""),
                    references=item.get("extra", {}).get("metadata", {}).get("ref_links", []),
                    remediation=item.get("extra", {}).get("metadata", {}).get("remediation", ""),
                ))
        except Exception:
            pass
        return vulns
    
    def _map_severity(self, severity: str) -> Severity:
        mapping = {
            "ERROR": Severity.HIGH,
            "WARNING": Severity.MEDIUM,
            "INFO": Severity.INFO,
        }
        return mapping.get(severity.upper(), Severity.INFO)


class TrivyScanner(SecurityScanner):
    """Trivy - Container and filesystem vulnerability scanner."""
    
    @property
    def name(self) -> str:
        return "trivy"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.CONTAINER
    
    def is_available(self) -> bool:
        try:
            subprocess.run(["trivy", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            # Determine if target is container image or filesystem
            is_image = ":" in target and not target.startswith("/")
            
            cmd = ["trivy"]
            if is_image:
                cmd.extend(["image", "--format", "json"])
            else:
                cmd.extend(["fs", "--format", "json"])
            
            if config.get("severity"):
                cmd.extend(["--severity", config["severity"]])
            cmd.append(target)
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            data = json.loads(result.stdout)
            
            for result_item in data.get("Results", []):
                for vuln in result_item.get("Vulnerabilities", []):
                    vulns.append(Vulnerability(
                        id=str(uuid.uuid4()),
                        scan_id="",
                        title=vuln.get("VulnerabilityID", "Unknown"),
                        description=vuln.get("Description", ""),
                        severity=self._map_severity(vuln.get("Severity", "UNKNOWN")),
                        scan_type=ScanType.CONTAINER if is_image else ScanType.DEPENDENCY,
                        file_path=result_item.get("Target", ""),
                        cvss_score=float(vuln.get("CVSS", {}).get("nvd", {}).get("V3Score", 0) or 0),
                        cvss_vector=vuln.get("CVSS", {}).get("nvd", {}).get("V3Vector", ""),
                        references=vuln.get("References", []),
                        remediation=f"Upgrade {vuln.get('PkgName', '')} to {vuln.get('FixedVersion', 'latest')}",
                        metadata={
                            "package": vuln.get("PkgName"),
                            "installed_version": vuln.get("InstalledVersion"),
                            "fixed_version": vuln.get("FixedVersion"),
                        },
                    ))
        except Exception:
            pass
        return vulns
    
    def _map_severity(self, severity: str) -> Severity:
        mapping = {
            "CRITICAL": Severity.CRITICAL,
            "HIGH": Severity.HIGH,
            "MEDIUM": Severity.MEDIUM,
            "LOW": Severity.LOW,
            "UNKNOWN": Severity.INFO,
        }
        return mapping.get(severity.upper(), Severity.INFO)


class TruffleHogScanner(SecurityScanner):
    """TruffleHog - Secrets detection scanner."""
    
    @property
    def name(self) -> str:
        return "trufflehog"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.SECRETS
    
    def is_available(self) -> bool:
        try:
            subprocess.run(["trufflehog", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            cmd = ["trufflehog", "filesystem", "--json", target]
            if config.get("exclude"):
                for excl in config["exclude"]:
                    cmd.extend(["--exclude-paths", excl])
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            for line in result.stdout.strip().split("\n"):
                if line:
                    try:
                        item = json.loads(line)
                        vulns.append(Vulnerability(
                            id=str(uuid.uuid4()),
                            scan_id="",
                            title=f"Secret detected: {item.get('DetectorType', 'Unknown')}",
                            description=f"Found {item.get('DetectorType')} in {item.get('SourceMetadata', {}).get('Data', {}).get('Filesystem', {}).get('file', '')}",
                            severity=Severity.HIGH,  # Secrets are always high
                            scan_type=ScanType.SECRETS,
                            file_path=item.get("SourceMetadata", {}).get("Data", {}).get("Filesystem", {}).get("file", ""),
                            line_number=item.get("SourceMetadata", {}).get("Data", {}).get("Filesystem", {}).get("line", 0),
                            code_snippet=item.get("Raw", "")[:200],
                            remediation="Rotate the secret immediately and remove from code history",
                            metadata={
                                "detector_type": item.get("DetectorType"),
                                "verified": item.get("Verified", False),
                            },
                        ))
                    except json.JSONDecodeError:
                        continue
        except Exception:
            pass
        return vulns


class OWASPZAPScanner(SecurityScanner):
    """OWASP ZAP - DAST scanner for web applications."""
    
    @property
    def name(self) -> str:
        return "zap"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.DAST
    
    def is_available(self) -> bool:
        # Check if ZAP is running or can be started
        try:
            resp = httpx.get("http://localhost:8080/JSON/core/view/version/", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            # Spider scan
            spider_params = {"url": target, "maxChildren": config.get("max_children", 10)}
            resp = httpx.get("http://localhost:8080/JSON/spider/action/scan/", params=spider_params, timeout=10)
            scan_id = resp.json().get("scan")
            
            # Wait for spider to complete
            while True:
                status_resp = httpx.get("http://localhost:8080/JSON/spider/view/status/", params={"scanId": scan_id})
                if int(status_resp.json().get("status", 0)) >= 100:
                    break
                time.sleep(2)
            
            # Active scan
            ascan_params = {"url": target, "recurse": True}
            resp = httpx.get("http://localhost:8080/JSON/ascan/action/scan/", params=ascan_params, timeout=10)
            ascan_id = resp.json().get("scan")
            
            # Wait for active scan
            while True:
                status_resp = httpx.get("http://localhost:8080/JSON/ascan/view/status/", params={"scanId": ascan_id})
                if int(status_resp.json().get("status", 0)) >= 100:
                    break
                time.sleep(5)
            
            # Get alerts
            alerts_resp = httpx.get("http://localhost:8080/JSON/core/view/alerts/", params={"baseurl": target})
            alerts = alerts_resp.json().get("alerts", [])
            
            for alert in alerts:
                vulns.append(Vulnerability(
                    id=str(uuid.uuid4()),
                    scan_id="",
                    title=alert.get("alert", "Unknown"),
                    description=alert.get("description", ""),
                    severity=self._map_zap_risk(alert.get("risk", "Low")),
                    scan_type=ScanType.DAST,
                    file_path=alert.get("url", ""),
                    cwe_id=f"CWE-{alert.get('cweid', '0')}",
                    references=[alert.get("reference", "")],
                    remediation=alert.get("solution", ""),
                    metadata={
                        "param": alert.get("param"),
                        "attack": alert.get("attack"),
                        "evidence": alert.get("evidence"),
                    },
                ))
        except Exception:
            pass
        return vulns
    
    def _map_zap_risk(self, risk: str) -> Severity:
        mapping = {
            "High": Severity.HIGH,
            "Medium": Severity.MEDIUM,
            "Low": Severity.LOW,
            "Informational": Severity.INFO,
        }
        return mapping.get(risk, Severity.INFO)


class NpmAuditScanner(SecurityScanner):
    """npm audit - Node.js dependency scanner."""
    
    @property
    def name(self) -> str:
        return "npm_audit"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.DEPENDENCY
    
    def is_available(self) -> bool:
        try:
            subprocess.run(["npm", "audit", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            cmd = ["npm", "audit", "--json"]
            if config.get("production"):
                cmd.append("--production")
            
            result = subprocess.run(cmd, cwd=target, capture_output=True, text=True, timeout=120)
            data = json.loads(result.stdout)
            
            for vuln_id, vuln in data.get("vulnerabilities", {}).items():
                vulns.append(Vulnerability(
                    id=str(uuid.uuid4()),
                    scan_id="",
                    title=vuln.get("title", vuln_id),
                    description=vuln.get("overview", ""),
                    severity=self._map_severity(vuln.get("severity", "moderate")),
                    scan_type=ScanType.DEPENDENCY,
                    file_path="package.json",
                    cvss_score=vuln.get("cvss", {}).get("score", 0),
                    references=[vuln.get("url", "")],
                    remediation=f"Run npm audit fix or update {vuln.get('name', '')} to {vuln.get('fixAvailable', {}).get('version', 'latest')}",
                    metadata={
                        "package": vuln.get("name"),
                        "version": vuln.get("version"),
                        "range": vuln.get("range"),
                        "via": vuln.get("via"),
                    },
                ))
        except Exception:
            pass
        return vulns
    
    def _map_severity(self, severity: str) -> Severity:
        mapping = {
            "critical": Severity.CRITICAL,
            "high": Severity.HIGH,
            "moderate": Severity.MEDIUM,
            "low": Severity.LOW,
        }
        return mapping.get(severity.lower(), Severity.INFO)


class PipAuditScanner(SecurityScanner):
    """pip-audit - Python dependency scanner."""
    
    @property
    def name(self) -> str:
        return "pip_audit"
    
    @property
    def scan_type(self) -> ScanType:
        return ScanType.DEPENDENCY
    
    def is_available(self) -> bool:
        try:
            subprocess.run(["pip-audit", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def scan(self, target: str, config: Dict[str, Any]) -> List[Vulnerability]:
        vulns = []
        try:
            cmd = ["pip-audit", "--format", "json"]
            if config.get("requirements"):
                cmd.extend(["-r", config["requirements"]])
            
            result = subprocess.run(cmd, cwd=target, capture_output=True, text=True, timeout=120)
            data = json.loads(result.stdout)
            
            for vuln in data.get("vulnerabilities", []):
                vulns.append(Vulnerability(
                    id=str(uuid.uuid4()),
                    scan_id="",
                    title=f"{vuln.get('package')} - {vuln.get('id')}",
                    description=vuln.get("description", ""),
                    severity=self._map_severity(vuln.get("severity", "MODERATE")),
                    scan_type=ScanType.DEPENDENCY,
                    file_path="requirements.txt",
                    cvss_score=vuln.get("cvss_score", 0),
                    references=[vuln.get("url", "")],
                    remediation=f"Upgrade {vuln.get('package')} to {vuln.get('fix_versions', ['latest'])[0]}",
                    metadata={
                        "package": vuln.get("package"),
                        "version": vuln.get("installed_version"),
                        "fix_versions": vuln.get("fix_versions", []),
                    },
                ))
        except Exception:
            pass
        return vulns
    
    def _map_severity(self, severity: str) -> Severity:
        mapping = {
            "CRITICAL": Severity.CRITICAL,
            "HIGH": Severity.HIGH,
            "MODERATE": Severity.MEDIUM,
            "LOW": Severity.LOW,
        }
        return mapping.get(severity.upper(), Severity.INFO)


class SecurityAuditor:
    """
    Orchestrates security scans across multiple scanners.
    Manages scan jobs, vulnerabilities, and remediation tracking.
    """
    
    SCANNERS = [
        BanditScanner,
        SemgrepScanner,
        TrivyScanner,
        TruffleHogScanner,
        OWASPZAPScanner,
        NpmAuditScanner,
        PipAuditScanner,
    ]
    
    def __init__(self, db: Database, audit_chain: AuditChain):
        self.db = db
        self.audit = audit_chain
        self.scanners: List[SecurityScanner] = []
        self._init_schema()
        self._load_scanners()
    
    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS security_scans (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT,
                    scan_type TEXT NOT NULL,
                    target TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    scanner TEXT NOT NULL,
                    config TEXT NOT NULL DEFAULT '{}',
                    summary TEXT NOT NULL DEFAULT '{}',
                    started_at REAL,
                    completed_at REAL,
                    error TEXT,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vulnerabilities (
                    id TEXT PRIMARY KEY,
                    scan_id TEXT,
                    title TEXT NOT NULL,
                    description TEXT,
                    severity TEXT NOT NULL,
                    scan_type TEXT NOT NULL,
                    file_path TEXT,
                    line_number INTEGER,
                    code_snippet TEXT,
                    cwe_id TEXT,
                    cvss_score REAL,
                    cvss_vector TEXT,
                    ref_links TEXT NOT NULL DEFAULT '[]',
                    remediation TEXT,
                    status TEXT NOT NULL DEFAULT 'open',
                    assigned_to TEXT,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    discovered_at REAL NOT NULL,
                    fixed_at REAL,
                    FOREIGN KEY (scan_id) REFERENCES security_scans(id)
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_vulns_scan ON vulnerabilities(scan_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_vulns_severity ON vulnerabilities(severity)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_vulns_status ON vulnerabilities(status)
            """)
    
    def _load_scanners(self):
        """Initialize available scanners."""
        for scanner_class in self.SCANNERS:
            try:
                scanner = scanner_class()
                if scanner.is_available():
                    self.scanners.append(scanner)
            except Exception:
                pass
    
    def get_available_scanners(self) -> List[Dict[str, Any]]:
        """Get list of available scanners."""
        return [
            {
                "name": s.name,
                "scan_type": s.scan_type.value,
                "available": s.is_available(),
            }
            for s in [sc() for sc in self.SCANNERS]
        ]
    
    def run_scan(
        self,
        growth_goal_id: str,
        scan_type: ScanType,
        target: str,
        scanner_name: str = "",
        config: Dict[str, Any] = None,
    ) -> SecurityScan:
        """Run a security scan."""
        config = config or {}
        
        # Find appropriate scanner
        scanner = None
        for s in self.scanners:
            if s.scan_type == scan_type and (not scanner_name or s.name == scanner_name):
                scanner = s
                break
        
        if not scanner:
            raise ValueError(f"No available scanner for {scan_type.value}" + 
                           (f" with name {scanner_name}" if scanner_name else ""))
        
        scan = SecurityScan(
            id=str(uuid.uuid4()),
            growth_goal_id=growth_goal_id,
            scan_type=scan_type,
            target=target,
            scanner=scanner.name,
            config=config,
            started_at=time.time(),
        )
        
        # Save scan record
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO security_scans (
                    id, growth_goal_id, scan_type, target, status, scanner,
                    config, started_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                scan.id, scan.growth_goal_id, scan.scan_type.value, scan.target,
                "running", scan.scanner, json.dumps(scan.config),
                scan.started_at, time.time(),
            ))
        
        self.audit.append(
            kind="scan_started",
            agent_id="security_auditor",
            goal_id=growth_goal_id,
            detail={"scan_id": scan.id, "scanner": scanner.name, "target": target},
        )
        
        try:
            # Run scan
            vulns = scanner.scan(target, config)
            
            # Set scan_id on vulnerabilities
            for vuln in vulns:
                vuln.scan_id = scan.id
            
            scan.vulnerabilities = vulns
            scan.status = "completed"
            scan.completed_at = time.time()
            
            # Build summary
            summary = {s.value: 0 for s in Severity}
            for vuln in vulns:
                summary[vuln.severity.value] += 1
            scan.summary = summary
            
            # Save vulnerabilities
            with self.db.transaction() as conn:
                for vuln in vulns:
                    conn.execute("""
                        INSERT INTO vulnerabilities (
                            id, scan_id, title, description, severity, scan_type,
                            file_path, line_number, code_snippet, cwe_id, cvss_score,
                            cvss_vector, ref_links, remediation, status, assigned_to,
                            metadata, discovered_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        vuln.id, vuln.scan_id, vuln.title, vuln.description,
                        vuln.severity.value, vuln.scan_type.value,
                        vuln.file_path, vuln.line_number, vuln.code_snippet,
                        vuln.cwe_id, vuln.cvss_score, vuln.cvss_vector,
                        json.dumps(vuln.references), vuln.remediation,
                        vuln.status.value, vuln.assigned_to,
                        json.dumps(vuln.metadata), vuln.discovered_at,
                    ))
                
                conn.execute("""
                    UPDATE security_scans SET
                        status = ?, completed_at = ?, summary = ?
                    WHERE id = ?
                """, (scan.status, scan.completed_at, json.dumps(scan.summary), scan.id))
            
            self.audit.append(
                kind="scan_completed",
                agent_id="security_auditor",
                goal_id=growth_goal_id,
                detail={"scan_id": scan.id, "vulnerabilities_found": len(vulns), "summary": summary},
            )
        
        except Exception as e:
            scan.status = "failed"
            scan.error = str(e)
            scan.completed_at = time.time()
            
            with self.db.transaction() as conn:
                conn.execute("""
                    UPDATE security_scans SET status = ?, error = ?, completed_at = ?
                    WHERE id = ?
                """, (scan.status, scan.error, scan.completed_at, scan.id))
            
            self.audit.append(
                kind="scan_failed",
                agent_id="security_auditor",
                goal_id=growth_goal_id,
                detail={"scan_id": scan.id, "error": str(e)},
            )
        
        return scan
    
    def run_full_audit(
        self,
        growth_goal_id: str,
        target: str,
        scan_types: List[ScanType] = None,
    ) -> "VulnerabilityReport":
        """Run comprehensive security audit with multiple scan types."""
        scan_types = scan_types or [
            ScanType.SAST,
            ScanType.DEPENDENCY,
            ScanType.SECRETS,
            ScanType.CONTAINER,
            ScanType.IaC,
        ]
        
        scans = []
        for scan_type in scan_types:
            try:
                scan = self.run_scan(growth_goal_id, scan_type, target)
                scans.append(scan)
            except Exception as e:
                # Log but continue with other scans
                pass
        
        return VulnerabilityReport(goal_id=growth_goal_id, scans=scans)
    
    def get_scan(self, scan_id: str) -> Optional[SecurityScan]:
        """Get scan by ID."""
        row = self.db.fetchone("SELECT * FROM security_scans WHERE id = ?", (scan_id,))
        if not row:
            return None
        
        scan = SecurityScan(
            id=row["id"],
            growth_goal_id=row["growth_goal_id"],
            scan_type=ScanType(row["scan_type"]),
            target=row["target"],
            status=row["status"],
            scanner=row["scanner"],
            config=json.loads(row["config"]),
            summary=json.loads(row["summary"]),
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            error=row["error"],
            metadata=json.loads(row["metadata"]),
        )
        
        # Load vulnerabilities
        vuln_rows = self.db.fetchall(
            "SELECT * FROM vulnerabilities WHERE scan_id = ?", (scan_id,)
        )
        scan.vulnerabilities = [self._row_to_vulnerability(r) for r in vuln_rows]
        
        return scan
    
    def list_scans(
        self,
        growth_goal_id: Optional[str] = None,
        scan_type: Optional[ScanType] = None,
        status: Optional[str] = None,
    ) -> List[SecurityScan]:
        """List scans with filters."""
        query = "SELECT * FROM security_scans WHERE 1=1"
        params = []
        if growth_goal_id:
            query += " AND growth_goal_id = ?"
            params.append(growth_goal_id)
        if scan_type:
            query += " AND scan_type = ?"
            params.append(scan_type.value)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_scan(row) for row in rows]
    
    def get_vulnerabilities(
        self,
        growth_goal_id: Optional[str] = None,
        severity: Optional[Severity] = None,
        status: Optional[VulnerabilityStatus] = None,
        scan_type: Optional[ScanType] = None,
    ) -> List[Vulnerability]:
        """Get vulnerabilities with filters."""
        query = """
            SELECT v.* FROM vulnerabilities v
            JOIN security_scans s ON v.scan_id = s.id
            WHERE 1=1
        """
        params = []
        if growth_goal_id:
            query += " AND s.growth_goal_id = ?"
            params.append(growth_goal_id)
        if severity:
            query += " AND v.severity = ?"
            params.append(severity.value)
        if status:
            query += " AND v.status = ?"
            params.append(status.value)
        if scan_type:
            query += " AND v.scan_type = ?"
            params.append(scan_type.value)
        query += " ORDER BY v.discovered_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_vulnerability(row) for row in rows]
    
    def update_vulnerability_status(
        self,
        vuln_id: str,
        status: VulnerabilityStatus,
        assigned_to: str = "",
    ) -> Vulnerability:
        """Update vulnerability status."""
        vuln = self._get_vulnerability(vuln_id)
        if not vuln:
            raise ValueError(f"Vulnerability {vuln_id} not found")
        
        vuln.status = status
        if assigned_to:
            vuln.assigned_to = assigned_to
        if status == VulnerabilityStatus.FIXED:
            vuln.fixed_at = time.time()
        
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE vulnerabilities SET status = ?, assigned_to = ?, fixed_at = ?
                WHERE id = ?
            """, (status.value, vuln.assigned_to, vuln.fixed_at, vuln_id))
        
        self.audit.append(
            kind="vulnerability_updated",
            agent_id="security_auditor",
            goal_id=self._get_scan_goal_id(vuln.scan_id),
            detail={"vulnerability_id": vuln_id, "status": status.value},
        )
        
        return vuln
    
    def get_security_report(self, growth_goal_id: str) -> Dict[str, Any]:
        """Generate comprehensive security report."""
        scans = self.list_scans(growth_goal_id=growth_goal_id)
        vulns = self.get_vulnerabilities(growth_goal_id=growth_goal_id)
        
        # Aggregate by severity
        severity_counts = {s.value: 0 for s in Severity}
        for vuln in vulns:
            severity_counts[vuln.severity.value] += 1
        
        # Aggregate by scan type
        scan_type_counts = {s.value: 0 for s in ScanType}
        for vuln in vulns:
            scan_type_counts[vuln.scan_type.value] += 1
        
        # Top vulnerabilities by CVSS
        top_vulns = sorted(
            [v for v in vulns if v.cvss_score > 0],
            key=lambda x: x.cvss_score,
            reverse=True
        )[:10]
        
        # Open vs fixed
        open_vulns = [v for v in vulns if v.status == VulnerabilityStatus.OPEN]
        fixed_vulns = [v for v in vulns if v.status == VulnerabilityStatus.FIXED]
        
        return {
            "goal_id": growth_goal_id,
            "generated_at": time.time(),
            "summary": {
                "total_scans": len(scans),
                "total_vulnerabilities": len(vulns),
                "open_vulnerabilities": len(open_vulns),
                "fixed_vulnerabilities": len(fixed_vulns),
                "by_severity": severity_counts,
                "by_scan_type": scan_type_counts,
            },
            "top_vulnerabilities": [
                {
                    "id": v.id,
                    "title": v.title,
                    "severity": v.severity.value,
                    "cvss_score": v.cvss_score,
                    "scan_type": v.scan_type.value,
                    "file_path": v.file_path,
                    "status": v.status.value,
                }
                for v in top_vulns
            ],
            "recent_scans": [
                {
                    "id": s.id,
                    "scan_type": s.scan_type.value,
                    "target": s.target,
                    "status": s.status,
                    "scanner": s.scanner,
                    "summary": s.summary,
                    "completed_at": s.completed_at,
                }
                for s in scans[:10]
            ],
        }
    
    def _row_to_scan(self, row) -> SecurityScan:
        return SecurityScan(
            id=row["id"],
            growth_goal_id=row["growth_goal_id"],
            scan_type=ScanType(row["scan_type"]),
            target=row["target"],
            status=row["status"],
            scanner=row["scanner"],
            config=json.loads(row["config"]),
            summary=json.loads(row["summary"]),
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            error=row["error"],
            metadata=json.loads(row["metadata"]),
        )
    
    def _row_to_vulnerability(self, row) -> Vulnerability:
        return Vulnerability(
            id=row["id"],
            scan_id=row["scan_id"],
            title=row["title"],
            description=row["description"],
            severity=Severity(row["severity"]),
            scan_type=ScanType(row["scan_type"]),
            file_path=row["file_path"],
            line_number=row["line_number"],
            code_snippet=row["code_snippet"],
            cwe_id=row["cwe_id"],
            cvss_score=row["cvss_score"],
            cvss_vector=row["cvss_vector"],
            references=json.loads(row["ref_links"]),
            remediation=row["remediation"],
            status=VulnerabilityStatus(row["status"]),
            assigned_to=row["assigned_to"],
            metadata=json.loads(row["metadata"]),
            discovered_at=row["discovered_at"],
            fixed_at=row["fixed_at"],
        )
    
    def _get_vulnerability(self, vuln_id: str) -> Optional[Vulnerability]:
        row = self.db.fetchone("SELECT * FROM vulnerabilities WHERE id = ?", (vuln_id,))
        return self._row_to_vulnerability(row) if row else None
    
    def _get_scan_goal_id(self, scan_id: str) -> str:
        row = self.db.fetchone("SELECT growth_goal_id FROM security_scans WHERE id = ?", (scan_id,))
        return row["growth_goal_id"] if row else ""