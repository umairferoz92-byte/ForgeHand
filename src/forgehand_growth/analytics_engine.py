#!/usr/bin/env python3
"""
Real-Time Analytics Engine - Internal analytics processing subsystem.
Handles event ingestion, metrics computation, dashboards, anomaly detection,
reporting, data export, and privacy compliance.
"""

import asyncio
import csv
import hashlib
import json
import math
import os
import re
import time
import uuid
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
from contextlib import asynccontextmanager

import httpx

from forgehand_warden.db import Database
from forgehand_warden.audit import AuditChain
from forgehand_warden.policy import PolicyEngine, PolicyContext, PolicyDecision


# ============================================================================
# Enums & Constants
# ============================================================================

class IngestionProtocol(str, Enum):
    HTTP = "http"
    WEBSOCKET = "websocket"
    BATCH = "batch"
    AG_UI = "ag_ui"


class MetricType(str, Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    RATE = "rate"
    PERCENTILE = "percentile"


class AggregationWindow(str, Enum):
    REALTIME = "realtime"      # 1 second
    MINUTE = "1m"
    FIVE_MINUTES = "5m"
    FIFTEEN_MINUTES = "15m"
    HOUR = "1h"
    DAY = "1d"
    WEEK = "1w"
    MONTH = "1M"


class AnomalySeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ExportFormat(str, Enum):
    CSV = "csv"
    PARQUET = "parquet"
    JSON = "json"
    JSONL = "jsonl"
    WEBHOOK = "webhook"


class PrivacyRegulation(str, Enum):
    GDPR = "gdpr"
    CCPA = "ccpa"
    LGPD = "lgpd"
    PIPEDA = "pipeda"


class ReportSchedule(str, Enum):
    ON_DEMAND = "on_demand"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


# ============================================================================
# Data Classes
# ============================================================================

@dataclass
class RawEvent:
    """Raw ingested event before processing."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source: str = ""
    event_type: str = ""
    user_id: str = ""
    anonymous_id: str = ""
    session_id: str = ""
    timestamp: float = field(default_factory=time.time)
    properties: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)  # device, geo, referrer, etc.
    ingestion_protocol: IngestionProtocol = IngestionProtocol.HTTP
    received_at: float = field(default_factory=time.time)
    processed: bool = False


@dataclass
class ProcessedEvent:
    """Processed event with computed fields."""
    raw_event: RawEvent
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    enriched_properties: Dict[str, Any] = field(default_factory=dict)
    pii_fields: Set[str] = field(default_factory=set)
    pii_redacted: bool = False
    processing_time_ms: float = 0.0
    derived_metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class MetricDefinition:
    """Definition of a computed metric."""
    id: str
    name: str
    description: str
    metric_type: MetricType
    formula: str  # SQL-like or Python expression
    dimensions: List[str] = field(default_factory=list)  # Group-by fields
    filters: Dict[str, Any] = field(default_factory=dict)
    window: AggregationWindow = AggregationWindow.MINUTE
    unit: str = ""
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class MetricValue:
    """Computed metric value at a point in time."""
    metric_id: str
    value: float
    timestamp: float
    dimensions: Dict[str, str] = field(default_factory=dict)
    sample_count: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TimeSeriesPoint:
    """Single point in a time series."""
    timestamp: float
    value: float
    dimensions: Dict[str, str] = field(default_factory=dict)


@dataclass
class TimeSeries:
    """Time series data for a metric."""
    metric_id: str
    metric_name: str
    points: List[TimeSeriesPoint] = field(default_factory=list)
    window: AggregationWindow = AggregationWindow.MINUTE
    start_time: float = 0.0
    end_time: float = 0.0


@dataclass
class FunnelStep:
    """Single step in a funnel."""
    name: str
    event_name: str
    filters: Dict[str, Any] = field(default_factory=dict)
    order: int = 0


@dataclass
class FunnelResult:
    """Funnel analysis result."""
    funnel_id: str
    name: str
    steps: List[FunnelStep]
    step_counts: Dict[str, int]
    conversion_rates: Dict[str, float]
    drop_off_rates: Dict[str, float]
    period_start: float
    period_end: float
    total_users: int


@dataclass
class CohortDefinition:
    """Cohort analysis definition."""
    id: str
    name: str
    cohort_event: str
    return_event: str
    cohort_filters: Dict[str, Any] = field(default_factory=dict)
    return_filters: Dict[str, Any] = field(default_factory=dict)
    interval_days: int = 1
    max_intervals: int = 30


@dataclass
class CohortResult:
    """Cohort retention analysis result."""
    cohort_id: str
    name: str
    cohorts: Dict[str, Dict[int, float]]  # cohort_date -> {day: retention_rate}
    cohort_sizes: Dict[str, int]
    interval_days: int
    period_start: float
    period_end: float


@dataclass
class AttributionTouchpoint:
    """Single touchpoint in attribution."""
    timestamp: float
    channel: str
    campaign_id: str = ""
    source: str = ""
    medium: str = ""
    content: str = ""
    term: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AttributionResult:
    """Attribution analysis result."""
    user_id: str
    conversion_event: str
    conversion_timestamp: float
    conversion_value: float
    touchpoints: List[AttributionTouchpoint]
    model: str  # first_touch, last_touch, linear, time_decay, u_shaped
    credited_touchpoints: Dict[str, float]  # touchpoint_id -> credit


@dataclass
class Dashboard:
    """Dashboard definition."""
    id: str
    name: str
    description: str
    owner_id: str
    widgets: List[Dict[str, Any]] = field(default_factory=list)
    layout: Dict[str, Any] = field(default_factory=dict)
    refresh_interval_seconds: int = 60
    is_public: bool = False
    tags: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class DashboardWidget:
    """Dashboard widget configuration."""
    id: str
    dashboard_id: str
    type: str  # timeseries, funnel, cohort, attribution, metric, table, text
    title: str
    config: Dict[str, Any] = field(default_factory=dict)
    position: Dict[str, int] = field(default_factory=dict)  # x, y, w, h
    data_source: str = ""  # metric_id, funnel_id, cohort_id, etc.


@dataclass
class Report:
    """Report definition."""
    id: str
    name: str
    description: str
    owner_id: str
    dashboard_id: str = ""
    widgets: List[str] = field(default_factory=list)  # widget IDs
    schedule: ReportSchedule = ReportSchedule.ON_DEMAND
    recipients: List[str] = field(default_factory=list)  # emails, webhooks
    format: ExportFormat = ExportFormat.JSON
    filters: Dict[str, Any] = field(default_factory=dict)
    timezone: str = "UTC"
    enabled: bool = True
    last_run_at: Optional[float] = None
    next_run_at: Optional[float] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class AnomalyRule:
    """Anomaly detection rule."""
    id: str
    name: str
    description: str
    metric_id: str
    detection_type: str  # threshold, z_score, iqr, rate_of_change, ml
    parameters: Dict[str, Any] = field(default_factory=dict)  # threshold, window, sensitivity
    severity: AnomalySeverity = AnomalySeverity.WARNING
    cooldown_minutes: int = 60
    enabled: bool = True
    notification_channels: List[str] = field(default_factory=list)


@dataclass
class AnomalyAlert:
    """Anomaly alert instance."""
    id: str
    rule_id: str
    rule_name: str
    metric_id: str
    metric_name: str
    severity: AnomalySeverity
    detected_at: float
    value: float
    expected_value: float
    deviation: float
    dimensions: Dict[str, str] = field(default_factory=dict)
    message: str = ""
    acknowledged: bool = False
    acknowledged_at: Optional[float] = None
    acknowledged_by: str = ""


@dataclass
class ExportJob:
    """Data export job."""
    id: str
    name: str
    query: str
    format: ExportFormat
    destination: str  # file path, webhook URL, etc.
    schedule: ReportSchedule = ReportSchedule.ON_DEMAND
    filters: Dict[str, Any] = field(default_factory=dict)
    compression: bool = False
    encryption: bool = False
    password: str = ""
    status: str = "pending"  # pending, running, completed, failed
    progress: float = 0.0
    result_url: str = ""
    error: str = ""
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


@dataclass
class PrivacyPolicy:
    """Privacy compliance policy."""
    id: str
    regulation: PrivacyRegulation
    name: str
    description: str
    pii_fields: List[str] = field(default_factory=list)  # Field patterns to redact
    retention_days: int = 365
    anonymization_rules: Dict[str, str] = field(default_factory=dict)  # field -> method
    consent_required: bool = True
    right_to_deletion: bool = True
    right_to_portability: bool = True
    data_processing_basis: str = "legitimate_interest"
    enabled: bool = True


@dataclass
class DataSubjectRequest:
    """GDPR/CCPA data subject request."""
    id: str
    subject_id: str
    request_type: str  # access, deletion, portability, rectification, restriction
    regulation: PrivacyRegulation
    status: str = "pending"  # pending, processing, completed, rejected
    requested_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    details: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# PII Detection & Redaction
# ============================================================================

class PIIDetector:
    """Detect and redact PII from events."""

    # Common PII field patterns
    PII_PATTERNS = {
        "email": [r"email", r"e_mail", r"mail"],
        "phone": [r"phone", r"telephone", r"mobile", r"cell"],
        "name": [r"^name$", r"first_name", r"last_name", r"full_name", r"username"],
        "address": [r"address", r"street", r"city", r"state", r"zip", r"postal", r"country"],
        "ip": [r"ip", r"ipv4", r"ipv6"],
        "id_number": [r"ssn", r"passport", r"license", r"national_id", r"tax_id"],
        "financial": [r"credit_card", r"card_number", r"cvv", r"iban", r"account_number", r"routing"],
        "location": [r"lat", r"lon", r"latitude", r"longitude", r"gps", r"location"],
        "device_id": [r"device_id", r"deviceid", r"udid", r"idfa", r"gaid", r"advertising_id"],
    }

    # PII value patterns (regex)
    VALUE_PATTERNS = {
        "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
        "phone": r"^\+?1?\d{9,15}$",
        "ipv4": r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$",
        "ipv6": r"^([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}$",
        "credit_card": r"^\d{13,19}$",
        "ssn": r"^\d{3}-?\d{2}-?\d{4}$",
    }

    def __init__(self, custom_patterns: Optional[Dict[str, List[str]]] = None):
        self.field_patterns = self.PII_PATTERNS.copy()
        if custom_patterns:
            self.field_patterns.update(custom_patterns)

    def detect_pii_fields(self, data: Dict[str, Any], prefix: str = "") -> Set[str]:
        """Detect PII fields in a dictionary recursively."""
        pii_fields = set()

        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            key_lower = key.lower()

            # Check field name patterns
            for pii_type, patterns in self.field_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, key_lower, re.IGNORECASE):
                        pii_fields.add(full_key)
                        break

            # Check value patterns for strings
            if isinstance(value, str):
                for pii_type, pattern in self.VALUE_PATTERNS.items():
                    if re.match(pattern, value):
                        pii_fields.add(full_key)
                        break

            # Recurse into nested dicts
            elif isinstance(value, dict):
                pii_fields.update(self.detect_pii_fields(value, full_key))

            # Check list items
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        pii_fields.update(self.detect_pii_fields(item, f"{full_key}[{i}]"))

        return pii_fields

    def redact_pii(self, data: Dict[str, Any], pii_fields: Set[str], method: str = "hash") -> Dict[str, Any]:
        """Redact PII fields from data."""
        import copy
        import hashlib

        result = copy.deepcopy(data)

        def redact_value(obj: Any, path: str = "") -> Any:
            if isinstance(obj, dict):
                new_obj = {}
                for k, v in obj.items():
                    full_path = f"{path}.{k}" if path else k
                    if full_path in pii_fields:
                        if method == "hash":
                            new_obj[k] = f"REDACTED_{hashlib.sha256(str(v).encode()).hexdigest()[:8]}"
                        elif method == "mask":
                            new_obj[k] = self._mask_value(str(v))
                        elif method == "remove":
                            continue
                        else:
                            new_obj[k] = "[REDACTED]"
                    else:
                        new_obj[k] = redact_value(v, full_path)
                return new_obj
            elif isinstance(obj, list):
                return [redact_value(item, f"{path}[{i}]") for i, item in enumerate(obj)]
            return obj

        return redact_value(result)

    def _mask_value(self, value: str) -> str:
        """Mask a string value (show first/last chars)."""
        if len(value) <= 4:
            return "*" * len(value)
        return value[:2] + "*" * (len(value) - 4) + value[-2:]


# ============================================================================
# Event Ingestion
# ============================================================================

class EventIngestion:
    """Real-time event ingestion from multiple protocols."""

    def __init__(
        self,
        db: Database,
        audit: AuditChain,
        policy: PolicyEngine,
        pii_detector: PIIDetector,
        privacy_policies: List[PrivacyPolicy],
        max_batch_size: int = 1000,
        flush_interval_seconds: float = 5.0,
    ):
        self.db = db
        self.audit = audit
        self.policy = policy
        self.pii_detector = pii_detector
        self.privacy_policies = privacy_policies
        self.max_batch_size = max_batch_size
        self.flush_interval = flush_interval_seconds

        self._http_queue: asyncio.Queue[RawEvent] = asyncio.Queue(maxsize=100000)
        self._ws_connections: Set[asyncio.Queue] = set()
        self._batch_buffer: List[RawEvent] = []
        self._running = False
        self._flush_task: Optional[asyncio.Task] = None
        self._process_task: Optional[asyncio.Task] = None

        self._init_schema()

    def _init_schema(self):
        """Initialize database tables for event ingestion."""
        with self.db.transaction() as conn:
            # Raw events table (append-only, time-partitioned)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_raw_events (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    user_id TEXT,
                    anonymous_id TEXT,
                    session_id TEXT,
                    timestamp REAL NOT NULL,
                    properties TEXT NOT NULL DEFAULT '{}',
                    context TEXT NOT NULL DEFAULT '{}',
                    ingestion_protocol TEXT NOT NULL DEFAULT 'http',
                    received_at REAL NOT NULL,
                    processed INTEGER NOT NULL DEFAULT 0,
                    pii_fields TEXT NOT NULL DEFAULT '[]',
                    pii_redacted INTEGER NOT NULL DEFAULT 0
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_raw_events_ts ON analytics_raw_events(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_raw_events_source ON analytics_raw_events(source)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_raw_events_user ON analytics_raw_events(user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_raw_events_processed ON analytics_raw_events(processed)")

            # Real-time counters table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_realtime_counters (
                    key TEXT PRIMARY KEY,
                    value REAL NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL
                )
            """)

            # Processed events table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_events (
                    id TEXT PRIMARY KEY,
                    raw_event_id TEXT NOT NULL REFERENCES analytics_raw_events(id),
                    event_type TEXT NOT NULL,
                    user_id TEXT,
                    anonymous_id TEXT,
                    session_id TEXT,
                    timestamp REAL NOT NULL,
                    campaign_id TEXT,
                    channel TEXT,
                    enriched_properties TEXT NOT NULL DEFAULT '{}',
                    derived_metrics TEXT NOT NULL DEFAULT '{}',
                    pii_redacted INTEGER NOT NULL DEFAULT 0,
                    processing_time_ms REAL NOT NULL,
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_ts ON analytics_events(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_type ON analytics_events(event_type)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_user ON analytics_events(user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_session ON analytics_events(session_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_campaign ON analytics_events(campaign_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_channel ON analytics_events(channel)")
            # Add missing columns for existing databases
            try:
                conn.execute("ALTER TABLE analytics_events ADD COLUMN campaign_id TEXT")
            except:
                pass
            try:
                conn.execute("ALTER TABLE analytics_events ADD COLUMN channel TEXT")
            except:
                pass

    async def start(self):
        """Start ingestion processors."""
        self._running = True
        self._flush_task = asyncio.create_task(self._flush_loop())
        self._process_task = asyncio.create_task(self._process_loop())

    async def wait_until_empty(self):
        while not self._http_queue.empty():
            await asyncio.sleep(0.1)
        # Give processing task time to complete
        await asyncio.sleep(0.5)

    async def stop(self):
        """Stop ingestion processors."""
        self._running = False
        if self._flush_task:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except asyncio.CancelledError:
                pass
        if self._process_task:
            self._process_task.cancel()
            try:
                await self._process_task
            except asyncio.CancelledError:
                pass
        # Flush remaining
        await self._flush_batch()

    async def ingest_http(self, events: List[RawEvent]) -> Dict[str, Any]:
        """Ingest events via HTTP (batch)."""
        count = len(events)
        for event in events:
            event.ingestion_protocol = IngestionProtocol.HTTP
            try:
                await self._http_queue.put(event)
            except asyncio.QueueFull:
                return {"accepted": 0, "rejected": count, "error": "Queue full"}

        # Insert raw events directly so FK constraint is satisfied when processed
        with self.db.transaction() as conn:
            for event in events:
                pii_fields = self.pii_detector.detect_pii_fields(event.properties)
                pii_fields.update(self.pii_detector.detect_pii_fields(event.context))
                conn.execute("INSERT INTO analytics_raw_events (id, source, event_type, user_id, anonymous_id, session_id, timestamp, properties, context, ingestion_protocol, received_at, pii_fields) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (event.id, event.source, event.event_type, event.user_id, event.anonymous_id, event.session_id, event.timestamp, json.dumps(event.properties), json.dumps(event.context), event.ingestion_protocol.value, event.received_at, json.dumps(list(pii_fields))))

        return {"accepted": count, "rejected": 0}

    async def ingest_websocket(self, queue: asyncio.Queue) -> asyncio.Queue:
        """Register a WebSocket connection for event ingestion."""
        self._ws_connections.add(queue)
        return queue

    async def remove_websocket(self, queue: asyncio.Queue):
        """Remove a WebSocket connection."""
        self._ws_connections.discard(queue)

    async def ingest_batch(self, events: List[RawEvent]) -> Dict[str, Any]:
        """Ingest events via batch upload."""
        for event in events:
            event.ingestion_protocol = IngestionProtocol.BATCH
            self._batch_buffer.append(event)
            if len(self._batch_buffer) >= self.max_batch_size:
                await self._flush_batch()

        return {"accepted": len(events), "rejected": 0}

    async def _flush_batch(self):
        """Flush batch buffer to database."""
        if not self._batch_buffer:
            return

        events = self._batch_buffer[:self.max_batch_size]
        self._batch_buffer = self._batch_buffer[self.max_batch_size:]

        with self.db.transaction() as conn:
            for event in events:
                pii_fields = self.pii_detector.detect_pii_fields(event.properties)
                pii_fields.update(self.pii_detector.detect_pii_fields(event.context))

                conn.execute("""
                    INSERT INTO analytics_raw_events (
                        id, source, event_type, user_id, anonymous_id, session_id,
                        timestamp, properties, context, ingestion_protocol, received_at,
                        pii_fields
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    event.id, event.source, event.event_type, event.user_id,
                    event.anonymous_id, event.session_id, event.timestamp,
                    json.dumps(event.properties), json.dumps(event.context),
                    event.ingestion_protocol.value, event.received_at,
                    json.dumps(list(pii_fields))
                ))

    async def _flush_loop(self):
        """Periodic flush loop."""
        while self._running:
            await asyncio.sleep(self.flush_interval)
            if self._running:
                await self._flush_batch()

    async def _process_loop(self):
        """Process raw events into enriched events."""
        while self._running:
            try:
                # Process HTTP queue events
                batch = []
                try:
                    # Get at least one event
                    event = await asyncio.wait_for(self._http_queue.get(), timeout=1.0)
                    batch.append(event)
                    # Drain up to batch size
                    while len(batch) < self.max_batch_size and not self._http_queue.empty():
                        batch.append(self._http_queue.get_nowait())
                except asyncio.TimeoutError:
                    continue

                await self._process_batch(batch)

            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log error but continue
                self.audit.append("ingestion_error", "analytics_engine", {"error": str(e)})

    async def _process_batch(self, raw_events: List[RawEvent]):
        print(f"DEBUG: _process_batch called with {len(raw_events)} events")
        import sys; sys.stdout.flush()
        """Process a batch of raw events."""
        processed_events = []

        for raw_event in raw_events:
            start_time = time.time()

            # Detect PII
            pii_fields = self.pii_detector.detect_pii_fields(raw_event.properties)
            pii_fields.update(self.pii_detector.detect_pii_fields(raw_event.context))

            # Check privacy policies for redaction
            should_redact = any(p.enabled and p.pii_fields for p in self.privacy_policies)
            pii_redacted = False
            enriched_props = raw_event.properties

            if should_redact and pii_fields:
                # Apply redaction based on privacy policies
                for policy in self.privacy_policies:
                    if not policy.enabled:
                        continue
                    # Check if any PII field matches policy
                    policy_fields = set(policy.pii_fields)
                    if pii_fields & policy_fields:
                        enriched_props = self.pii_detector.redact_pii(
                            enriched_props,
                            pii_fields & policy_fields,
                            policy.anonymization_rules.get("default", "hash")
                        )
                        pii_redacted = True

            # Compute derived metrics
            derived_metrics = self._compute_derived_metrics(raw_event, enriched_props)

            processing_time = (time.time() - start_time) * 1000

            processed = ProcessedEvent(
                raw_event=raw_event,
                enriched_properties=enriched_props,
                pii_fields=pii_fields,
                pii_redacted=pii_redacted,
                processing_time_ms=processing_time,
                derived_metrics=derived_metrics,
            )
            processed_events.append(processed)

        # Store processed events
        print(f"DEBUG: Starting transaction block")
        import sys; sys.stdout.flush()
        try:
            with self.db.transaction() as conn:
                for proc in processed_events:
                    campaign_id = proc.enriched_properties.get("campaign_id")
                    channel = proc.enriched_properties.get("channel")
                    cursor = conn.execute("""
                        INSERT INTO analytics_events (
                            id, raw_event_id, event_type, user_id, anonymous_id, session_id,
                            timestamp, campaign_id, channel, enriched_properties, derived_metrics,
                            pii_redacted, processing_time_ms, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        proc.event_id, proc.raw_event.id, proc.raw_event.event_type,
                        proc.raw_event.user_id, proc.raw_event.anonymous_id,
                        proc.raw_event.session_id, proc.raw_event.timestamp,
                        campaign_id, channel,
                        json.dumps(proc.enriched_properties), json.dumps(proc.derived_metrics),
                        int(proc.pii_redacted), proc.processing_time_ms, time.time()
                    ))
                    print(f"DEBUG: INSERT completed, rowcount = {cursor.rowcount}")
                    import sys; sys.stdout.flush()

                    # Update raw event as processed
                    cursor2 = conn.execute(
                        "UPDATE analytics_raw_events SET processed = 1 WHERE id = ?",
                        (proc.raw_event.id,)
                    )
                    print(f"DEBUG: UPDATE completed, rowcount = {cursor2.rowcount}")
                    import sys; sys.stdout.flush()

                    print(f"DEBUG: About to exit transaction block")
                    import sys; sys.stdout.flush()
            print(f"DEBUG: Exited transaction block successfully")
            import sys; sys.stdout.flush()
        except Exception as e:
            print(f"DEBUG: Transaction block EXCEPTION: {e}")
            import sys; sys.stdout.flush()
            raise

        # Update real-time counters
        await self._update_realtime_counters(processed_events)

    def _compute_derived_metrics(self, raw_event: RawEvent, enriched_props: Dict) -> Dict[str, float]:
        """Compute derived metrics from event."""
        metrics = {}

        # Revenue metrics
        if "revenue" in enriched_props:
            metrics["revenue"] = float(enriched_props["revenue"])
        if "price" in enriched_props and "quantity" in enriched_props:
            metrics["revenue"] = float(enriched_props["price"]) * float(enriched_props["quantity"])

        # Conversion metrics
        if raw_event.event_type in ("purchase", "signup", "subscription", "conversion"):
            metrics["conversion"] = 1.0

        # Engagement metrics
        if "duration" in enriched_props:
            metrics["engagement_duration"] = float(enriched_props["duration"])
        if "pages_viewed" in enriched_props:
            metrics["pages_viewed"] = float(enriched_props["pages_viewed"])

        # Cost metrics (for ROAS)
        if "cost" in enriched_props:
            metrics["cost"] = float(enriched_props["cost"])
        if "ad_spend" in enriched_props:
            metrics["ad_spend"] = float(enriched_props["ad_spend"])

        return metrics

    async def _update_realtime_counters(self, events: List[ProcessedEvent]):
        """Update real-time counters in Redis (or SQLite fallback)."""
        # For now, use SQLite as counter store
        # In production, this would use Redis
        counters = defaultdict(float)

        for event in events:
            key = f"{event.raw_event.source}:{event.raw_event.event_type}"
            counters[key] += 1

            for metric_name, value in event.derived_metrics.items():
                counters[f"{key}:{metric_name}"] += value

        with self.db.transaction() as conn:
            for key, value in counters.items():
                conn.execute("""
                    INSERT INTO analytics_realtime_counters (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = value + excluded.value, updated_at = excluded.updated_at
                """, (key, value, time.time()))

    def get_realtime_counter(self, key: str) -> float:
        """Get real-time counter value."""
        row = self.db.fetchone(
            "SELECT value FROM analytics_realtime_counters WHERE key = ?",
            (key,)
        )
        return row[0] if row else 0.0


# ============================================================================
# Metrics Computation
# ============================================================================

class MetricsEngine:
    """Compute business metrics from events."""

    def __init__(self, db: Database, audit: AuditChain):
        self.db = db
        self.audit = audit
        self._metric_definitions: Dict[str, MetricDefinition] = {}
        self._register_default_metrics()

    def _register_default_metrics(self):
        """Register default business metrics."""
        defaults = [
            MetricDefinition(
                id="ctr",
                name="Click-Through Rate",
                description="Clicks / Impressions",
                metric_type=MetricType.RATE,
                formula="SUM(CASE WHEN event_type='click' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN event_type='impression' THEN 1 ELSE 0 END), 0)",
                dimensions=["campaign_id", "channel"],
                window=AggregationWindow.HOUR,
                unit="ratio",
            ),
            MetricDefinition(
                id="cpc",
                name="Cost Per Click",
                description="Total Cost / Clicks",
                metric_type=MetricType.RATE,
                formula="SUM(cost) / NULLIF(SUM(CASE WHEN event_type='click' THEN 1 ELSE 0 END), 0)",
                dimensions=["campaign_id", "channel"],
                window=AggregationWindow.HOUR,
                unit="currency",
            ),
            MetricDefinition(
                id="cpa",
                name="Cost Per Acquisition",
                description="Total Cost / Conversions",
                metric_type=MetricType.RATE,
                formula="SUM(cost) / NULLIF(SUM(CASE WHEN event_type IN ('purchase','signup','conversion') THEN 1 ELSE 0 END), 0)",
                dimensions=["campaign_id", "channel"],
                window=AggregationWindow.DAY,
                unit="currency",
            ),
            MetricDefinition(
                id="roas",
                name="Return on Ad Spend",
                description="Revenue / Ad Spend",
                metric_type=MetricType.RATE,
                formula="SUM(revenue) / NULLIF(SUM(ad_spend), 0)",
                dimensions=["campaign_id", "channel"],
                window=AggregationWindow.DAY,
                unit="ratio",
            ),
            MetricDefinition(
                id="ltv",
                name="Lifetime Value",
                description="Average revenue per user over lifetime",
                metric_type=MetricType.GAUGE,
                formula="AVG(user_lifetime_revenue)",
                dimensions=["cohort"],
                window=AggregationWindow.MONTH,
                unit="currency",
            ),
            MetricDefinition(
                id="churn_rate",
                name="Churn Rate",
                description="Users lost / Users at start of period",
                metric_type=MetricType.RATE,
                formula="churned_users / NULLIF(active_users_start, 0)",
                dimensions=["segment"],
                window=AggregationWindow.MONTH,
                unit="ratio",
            ),
            MetricDefinition(
                id="retention_rate",
                name="Retention Rate",
                description="Users retained / Users at start",
                metric_type=MetricType.RATE,
                formula="retained_users / NULLIF(cohort_size, 0)",
                dimensions=["cohort", "period"],
                window=AggregationWindow.DAY,
                unit="ratio",
            ),
            MetricDefinition(
                id="arpu",
                name="Average Revenue Per User",
                description="Total Revenue / Active Users",
                metric_type=MetricType.RATE,
                formula="SUM(revenue) / NULLIF(COUNT(DISTINCT user_id), 0)",
                dimensions=["segment"],
                window=AggregationWindow.DAY,
                unit="currency",
            ),
            MetricDefinition(
                id="dau",
                name="Daily Active Users",
                description="Unique users per day",
                metric_type=MetricType.COUNTER,
                formula="COUNT(DISTINCT user_id)",
                dimensions=[],
                window=AggregationWindow.DAY,
                unit="count",
            ),
            MetricDefinition(
                id="mau",
                name="Monthly Active Users",
                description="Unique users per month",
                metric_type=MetricType.COUNTER,
                formula="COUNT(DISTINCT user_id)",
                dimensions=[],
                window=AggregationWindow.MONTH,
                unit="count",
            ),
        ]

        for metric in defaults:
            self._metric_definitions[metric.id] = metric

    def register_metric(self, metric: MetricDefinition):
        """Register a custom metric definition."""
        self._metric_definitions[metric.id] = metric

    def get_metric(self, metric_id: str) -> Optional[MetricDefinition]:
        """Get metric definition by ID."""
        return self._metric_definitions.get(metric_id)

    def list_metrics(self) -> List[MetricDefinition]:
        """List all metric definitions."""
        return list(self._metric_definitions.values())

    def compute_metric(
        self,
        metric_id: str,
        start_time: float,
        end_time: float,
        dimensions: Optional[Dict[str, str]] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[MetricValue]:
        """Compute a metric over a time range."""
        metric = self._metric_definitions.get(metric_id)
        if not metric:
            raise ValueError(f"Metric {metric_id} not found")

        # Build query based on metric type
        if metric.metric_type == MetricType.COUNTER:
            return self._compute_counter(metric, start_time, end_time, dimensions, filters)
        elif metric.metric_type == MetricType.RATE:
            return self._compute_rate(metric, start_time, end_time, dimensions, filters)
        elif metric.metric_type == MetricType.GAUGE:
            return self._compute_gauge(metric, start_time, end_time, dimensions, filters)
        elif metric.metric_type == MetricType.HISTOGRAM:
            return self._compute_histogram(metric, start_time, end_time, dimensions, filters)
        else:
            raise ValueError(f"Unsupported metric type: {metric.metric_type}")

    def _compute_counter(
        self,
        metric: MetricDefinition,
        start_time: float,
        end_time: float,
        dimensions: Optional[Dict[str, str]],
        filters: Optional[Dict[str, Any]],
    ) -> List[MetricValue]:
        """Compute counter metric."""
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

        if dimensions:
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
                group_by = " GROUP BY " + ", ".join(dim_cols)

        # Check if formula uses DISTINCT (e.g., for DAU/MAU)
        if "DISTINCT" in metric.formula.upper():
            # Extract the column name from DISTINCT clause
            import re
            match = re.search(r"DISTINCT\s+(\w+)", metric.formula, re.IGNORECASE)
            distinct_col = match.group(1) if match else "user_id"
            count_expr = f"COUNT(DISTINCT {distinct_col})"
        else:
            count_expr = "COUNT(*)"

        # Use half-open interval [start_time, end_time) to avoid double-counting at boundaries
        query = f"""
            SELECT {count_expr} as value{dim_select}
            FROM analytics_events
            WHERE timestamp >= ? AND timestamp < ?{dim_clause}
            {group_by}
        """

        rows = self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            dims = {}
            if dimensions:
                for i, col in enumerate(dimensions.keys()):
                    dims[col] = row[col]
            results.append(MetricValue(
                metric_id=metric.id,
                value=row["value"],
                timestamp=end_time,
                dimensions=dims,
                sample_count=row["value"],
            ))
        return results

    def _compute_rate(
        self,
        metric: MetricDefinition,
        start_time: float,
        end_time: float,
        dimensions: Optional[Dict[str, str]],
        filters: Optional[Dict[str, Any]],
    ) -> List[MetricValue]:
        """Compute rate metric (numerator/denominator)."""
        # For complex formulas, we evaluate using SQL
        # This is a simplified version - real implementation would parse formula
        numerator_query = self._build_metric_query(metric.formula, "numerator", start_time, end_time, dimensions, filters)
        denominator_query = self._build_metric_query(metric.formula, "denominator", start_time, end_time, dimensions, filters)

        # Simplified: just run a custom query based on metric ID
        if metric.id == "ctr":
            return self._compute_ctr(start_time, end_time, dimensions)
        elif metric.id == "cpc":
            return self._compute_cpc(start_time, end_time, dimensions)
        elif metric.id == "roas":
            return self._compute_roas(start_time, end_time, dimensions)
        elif metric.id == "cpa":
            return self._compute_cpa(start_time, end_time, dimensions)
        elif metric.id == "arpu":
            return self._compute_arpu(start_time, end_time, dimensions)
        elif metric.id == "churn_rate":
            return self._compute_churn_rate(start_time, end_time, dimensions)
        elif metric.id == "retention_rate":
            return self._compute_retention_rate(start_time, end_time, dimensions)

        # Fallback
        return [MetricValue(metric_id=metric.id, value=0.0, timestamp=end_time)]

    def _compute_ctr(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

        if dimensions:
            # Validate dimension keys against whitelist to prevent SQL injection
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
        
        # Add user_id filter for data isolation
        user_id_filter = ''
        if user_id:
            user_id_filter = ' AND user_id = ?'
            params.append(user_id)
    """Simple rate limiter to prevent API abuse."""
    
    def __init__(self, rate_per_minute: int = 60):
        self.rate_per_minute = rate_per_minute
        self.calls: List[float] = []
    
    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed."""
        now = time.time()
        # Remove calls older than 1 minute
        self.calls = [c for c in self.calls if now - c < 60]
        if len(self.calls) < self.rate_per_minute:
            self.calls.append(now)
            return True
        return False

# Global rate limiter instance
analytics_rate_limiter = RateLimiter(100)  # 100 requests per minute

                group_by = " GROUP BY " + ", ".join(dim_cols)

        query = f"""
            SELECT
                SUM(CASE WHEN event_type = 'click' THEN 1 ELSE 0 END) as clicks,
                SUM(CASE WHEN event_type = 'impression' THEN 1 ELSE 0 END) as impressions
                {dim_select}
            FROM analytics_events
            WHERE timestamp BETWEEN ? AND ?{dim_clause}
            {group_by}
        """

        rows = self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            dims = {}
            if dimensions:
                for col in dimensions.keys():
                    dims[col] = row[col]
            clicks = row["clicks"] or 0
            impressions = row["impressions"] or 0
            ctr = clicks / impressions if impressions > 0 else 0.0
            results.append(MetricValue(
                metric_id="ctr",
                value=ctr,
                timestamp=end_time,
                dimensions=dims,
                sample_count=impressions,
            ))
        return results

    def _compute_cpc(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

        if dimensions:
            # Validate dimension keys against whitelist to prevent SQL injection
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
        
        # Add user_id filter for data isolation
        user_id_filter = ''
        if user_id:
            user_id_filter = ' AND user_id = ?'
            params.append(user_id)
    """Simple rate limiter to prevent API abuse."""
    
    def __init__(self, rate_per_minute: int = 60):
        self.rate_per_minute = rate_per_minute
        self.calls: List[float] = []
    
    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed."""
        now = time.time()
        # Remove calls older than 1 minute
        self.calls = [c for c in self.calls if now - c < 60]
        if len(self.calls) < self.rate_per_minute:
            self.calls.append(now)
            return True
        return False

# Global rate limiter instance
analytics_rate_limiter = RateLimiter(100)  # 100 requests per minute

                group_by = " GROUP BY " + ", ".join(dim_cols)

        query = f"""
            SELECT
                SUM(JSON_EXTRACT(enriched_properties, '$.cost')) as total_cost,
                SUM(CASE WHEN event_type = 'click' THEN 1 ELSE 0 END) as clicks
                {dim_select}
            FROM analytics_events
            WHERE timestamp BETWEEN ? AND ?{dim_clause}
            {group_by}
        """

        rows = self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            dims = {}
            if dimensions:
                for col in dimensions.keys():
                    dims[col] = row[col]
            cost = row["total_cost"] or 0
            clicks = row["clicks"] or 0
            cpc = cost / clicks if clicks > 0 else 0.0
            results.append(MetricValue(
                metric_id="cpc",
                value=cpc,
                timestamp=end_time,
                dimensions=dims,
                sample_count=clicks,
            ))
        return results

    def _compute_roas(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        if dimensions:
            ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

            # Validate dimension keys against whitelist to prevent SQL injection
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
        
        # Add user_id filter for data isolation
        user_id_filter = ''
        if user_id:
            user_id_filter = ' AND user_id = ?'
            params.append(user_id)
    """Simple rate limiter to prevent API abuse."""
    
    def __init__(self, rate_per_minute: int = 60):
        self.rate_per_minute = rate_per_minute
        self.calls: List[float] = []
    
    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed."""
        now = time.time()
        # Remove calls older than 1 minute
        self.calls = [c for c in self.calls if now - c < 60]
        if len(self.calls) < self.rate_per_minute:
            self.calls.append(now)
            return True
        return False

# Global rate limiter instance
analytics_rate_limiter = RateLimiter(100)  # 100 requests per minute

                group_by = " GROUP BY " + ", ".join(dim_cols)
            dim_cols = list(dimensions.keys())
            dim_select = ", " + ", ".join(dim_cols)
            dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
            params.extend(dimensions.values())
            group_by = " GROUP BY " + ", ".join(dim_cols)

        query = f"""
            SELECT
                SUM(JSON_EXTRACT(enriched_properties, '$.revenue')) as revenue,
                SUM(JSON_EXTRACT(enriched_properties, '$.ad_spend')) as ad_spend
                {dim_select}
            FROM analytics_events
            WHERE timestamp BETWEEN ? AND ?{dim_clause}
            {group_by}
        """

        rows = self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            dims = {}
            if dimensions:
                for col in dimensions.keys():
                    dims[col] = row[col]
            revenue = row["revenue"] or 0
            ad_spend = row["ad_spend"] or 0
            roas = revenue / ad_spend if ad_spend > 0 else 0.0
            results.append(MetricValue(
                metric_id="roas",
                value=roas,
                timestamp=end_time,
                dimensions=dims,
                sample_count=1,
            ))
        return results

    def _compute_cpa(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        if dimensions:
            ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

            # Validate dimension keys against whitelist to prevent SQL injection
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
        
        # Add user_id filter for data isolation
        user_id_filter = ''
        if user_id:
            user_id_filter = ' AND user_id = ?'
            params.append(user_id)
    """Simple rate limiter to prevent API abuse."""
    
    def __init__(self, rate_per_minute: int = 60):
        self.rate_per_minute = rate_per_minute
        self.calls: List[float] = []
    
    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed."""
        now = time.time()
        # Remove calls older than 1 minute
        self.calls = [c for c in self.calls if now - c < 60]
        if len(self.calls) < self.rate_per_minute:
            self.calls.append(now)
            return True
        return False

# Global rate limiter instance
analytics_rate_limiter = RateLimiter(100)  # 100 requests per minute

                group_by = " GROUP BY " + ", ".join(dim_cols)
            dim_cols = list(dimensions.keys())
            dim_select = ", " + ", ".join(dim_cols)
            dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
            params.extend(dimensions.values())
            group_by = " GROUP BY " + ", ".join(dim_cols)

        query = f"""
            SELECT
                SUM(JSON_EXTRACT(enriched_properties, '$.cost')) as total_cost,
                SUM(CASE WHEN event_type IN ('purchase','signup','conversion','subscription') THEN 1 ELSE 0 END) as conversions
                {dim_select}
            FROM analytics_events
            WHERE timestamp BETWEEN ? AND ?{dim_clause}
            {group_by}
        """

        rows = self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            dims = {}
            if dimensions:
                for col in dimensions.keys():
                    dims[col] = row[col]
            cost = row["total_cost"] or 0
            conversions = row["conversions"] or 0
            cpa = cost / conversions if conversions > 0 else 0.0
            results.append(MetricValue(
                metric_id="cpa",
                value=cpa,
                timestamp=end_time,
                dimensions=dims,
                sample_count=conversions,
            ))
        return results

    def _compute_arpu(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        if dimensions:
            ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

            # Validate dimension keys against whitelist to prevent SQL injection
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
        
        # Add user_id filter for data isolation
        user_id_filter = ''
        if user_id:
            user_id_filter = ' AND user_id = ?'
            params.append(user_id)
    """Simple rate limiter to prevent API abuse."""
    
    def __init__(self, rate_per_minute: int = 60):
        self.rate_per_minute = rate_per_minute
        self.calls: List[float] = []
    
    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed."""
        now = time.time()
        # Remove calls older than 1 minute
        self.calls = [c for c in self.calls if now - c < 60]
        if len(self.calls) < self.rate_per_minute:
            self.calls.append(now)
            return True
        return False

# Global rate limiter instance
analytics_rate_limiter = RateLimiter(100)  # 100 requests per minute

                group_by = " GROUP BY " + ", ".join(dim_cols)
            dim_cols = list(dimensions.keys())
            dim_select = ", " + ", ".join(dim_cols)
            dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
            params.extend(dimensions.values())
            group_by = " GROUP BY " + ", ".join(dim_cols)

        query = f"""
            SELECT
                SUM(JSON_EXTRACT(enriched_properties, '$.revenue')) as revenue,
                COUNT(DISTINCT user_id) as unique_users
                {dim_select}
            FROM analytics_events
            WHERE timestamp BETWEEN ? AND ?{dim_clause}
            {group_by}
        """

        rows = self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            dims = {}
            if dimensions:
                for col in dimensions.keys():
                    dims[col] = row[col]
            revenue = row["revenue"] or 0
            users = row["unique_users"] or 0
            arpu = revenue / users if users > 0 else 0.0
            results.append(MetricValue(
                metric_id="arpu",
                value=arpu,
                timestamp=end_time,
                dimensions=dims,
                sample_count=users,
            ))
        return results

    def _compute_churn_rate(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

        # Simplified churn: users active in previous period but not in current
        prev_start = start_time - (end_time - start_time)

        if dimensions:
            # Validate dimension keys against whitelist to prevent SQL injection
            valid_dims = {k: v for k, v in dimensions.items() if k in ALLOWED_DIMENSIONS}
            if valid_dims:
                dim_cols = list(valid_dims.keys())
                dim_select = ", " + ", ".join(dim_cols)
                dim_clause = " AND " + " AND ".join(f"{col} = ?" for col in dim_cols)
                params.extend(valid_dims.values())
        
        # Add user_id filter for data isolation
        user_id_filter = ''
        if user_id:
            user_id_filter = ' AND user_id = ?'
            params.append(user_id)
    """Simple rate limiter to prevent API abuse."""
    
    def __init__(self, rate_per_minute: int = 60):
        self.rate_per_minute = rate_per_minute
        self.calls: List[float] = []
    
    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed."""
        now = time.time()
        # Remove calls older than 1 minute
        self.calls = [c for c in self.calls if now - c < 60]
        if len(self.calls) < self.rate_per_minute:
            self.calls.append(now)
            return True
        return False

# Global rate limiter instance
analytics_rate_limiter = RateLimiter(100)  # 100 requests per minute

                group_by = " GROUP BY " + ", ".join(dim_cols)

        query = f"""
        # Simplified churn: users active in previous period but not in current
        prev_start = start_time - (end_time - start_time)
        query = f"""
            SELECT
                COUNT(DISTINCT CASE WHEN timestamp BETWEEN ? AND ? THEN user_id END) as prev_users,
                COUNT(DISTINCT CASE WHEN timestamp BETWEEN ? AND ? THEN user_id END) as curr_users,
                COUNT(DISTINCT CASE
                    WHEN timestamp BETWEEN ? AND ? THEN user_id
                    AND user_id NOT IN (
                        SELECT DISTINCT user_id FROM analytics_events
                        WHERE timestamp BETWEEN ? AND ?
                    )
                END) as churned_users
        """
        params = [prev_start, start_time, start_time, end_time, prev_start, start_time, start_time, end_time]
        row = self.db.fetchone(query, tuple(params))

        if row and row["prev_users"] > 0:
            churn_rate = row["churned_users"] / row["prev_users"]
        else:
            churn_rate = 0.0

        return [MetricValue(
            metric_id="churn_rate",
            value=churn_rate,
            timestamp=end_time,
            sample_count=row["prev_users"] if row else 0,
        )]

    def _compute_retention_rate(self, start_time: float, end_time: float, dimensions: Optional[Dict[str, str]]) -> List[MetricValue]:
        dim_clause = ""
        dim_select = ""
        group_by = ""
        params = [start_time, end_time]

        ALLOWED_DIMENSIONS = {"campaign_id", "platform", "channel", "device"}

        # Day 1 retention
        query = f"""
            SELECT
                COUNT(DISTINCT user_id) as cohort_size,
                COUNT(DISTINCT CASE
                    WHEN user_id IN (
                        SELECT DISTINCT user_id FROM analytics_events"
        # Day 1 retention
        query = f"""
            SELECT
                COUNT(DISTINCT user_id) as cohort_size,
                COUNT(DISTINCT CASE
                    WHEN user_id IN (
                        SELECT DISTINCT user_id FROM analytics_events
                        WHERE timestamp BETWEEN ? + 86400 AND ? + 86400
                    ) THEN user_id
                END) as retained_users
            FROM analytics_events
            WHERE timestamp BETWEEN ? AND ?
        """
        params = [start_time, end_time, start_time, end_time]
        row = self.db.fetchone(query, tuple(params))

        if row and row["cohort_size"] > 0:
            retention = row["retained_users"] / row["cohort_size"]
        else:
            retention = 0.0

        return [MetricValue(
            metric_id="retention_rate",
            value=retention,
            timestamp=end_time,
            sample_count=row["cohort_size"] if row else 0,
        )]

    def _build_metric_query(self, formula: str, part: str, start_time: float, end_time: float,
                           dimensions: Optional[Dict], filters: Optional[Dict]) -> str:
        """Build SQL query from formula (placeholder for formula parser)."""
        # In a real implementation, this would parse the formula
        return ""

    def _compute_gauge(self, metric: MetricDefinition, start_time: float, end_time: float,
                       dimensions: Optional[Dict], filters: Optional[Dict]) -> List[MetricValue]:
        """Compute gauge metric (latest value)."""
        # For LTV, compute average lifetime revenue per user
        if metric.id == "ltv":
            query = """
                SELECT user_id, SUM(JSON_EXTRACT(enriched_properties, '$.revenue')) as lifetime_revenue
                FROM analytics_events
                WHERE user_id != '' AND timestamp <= ?
                GROUP BY user_id
            """
            rows = self.db.fetchall(query, (end_time,))
            if rows:
                avg_ltv = sum(r["lifetime_revenue"] or 0 for r in rows) / len(rows)
                return [MetricValue(metric_id=metric.id, value=avg_ltv, timestamp=end_time, sample_count=len(rows))]
        return [MetricValue(metric_id=metric.id, value=0.0, timestamp=end_time)]

    def _compute_histogram(self, metric: MetricDefinition, start_time: float, end_time: float,
                          dimensions: Optional[Dict], filters: Optional[Dict]) -> List[MetricValue]:
        """Compute histogram metric (percentiles)."""
        # Placeholder for percentile computation
        return [MetricValue(metric_id=metric.id, value=0.0, timestamp=end_time)]

    def get_time_series(
        self,
        metric_id: str,
        start_time: float,
        end_time: float,
        window: AggregationWindow = AggregationWindow.HOUR,
        dimensions: Optional[Dict[str, str]] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> TimeSeries:
        """Get time series data for a metric."""
        metric = self._metric_definitions.get(metric_id)
        if not metric:
            raise ValueError(f"Metric {metric_id} not found")

        # Determine interval seconds
        interval_map = {
            AggregationWindow.REALTIME: 1,
            AggregationWindow.MINUTE: 60,
            AggregationWindow.FIVE_MINUTES: 300,
            AggregationWindow.FIFTEEN_MINUTES: 900,
            AggregationWindow.HOUR: 3600,
            AggregationWindow.DAY: 86400,
            AggregationWindow.WEEK: 604800,
            AggregationWindow.MONTH: 2592000,
        }
        interval = interval_map.get(window, 3600)

        points = []
        current = start_time
        while current < end_time:
            next_time = min(current + interval, end_time)
            values = self.compute_metric(metric_id, current, next_time, dimensions, filters)
            if values:
                # Aggregate values in this window (avg for rates, sum for counters)
                if metric.metric_type in (MetricType.RATE, MetricType.GAUGE):
                    value = sum(v.value * v.sample_count for v in values) / sum(v.sample_count for v in values) if sum(v.sample_count for v in values) > 0 else 0
                else:
                    value = sum(v.value for v in values)
                points.append(TimeSeriesPoint(timestamp=current, value=value, dimensions=dimensions or {}))
            current = next_time

        return TimeSeries(
            metric_id=metric_id,
            metric_name=metric.name,
            points=points,
            window=window,
            start_time=start_time,
            end_time=end_time,
        )


# ============================================================================
# Dashboard API
# ============================================================================

class DashboardEngine:
    """Dashboard management and query engine."""

    def __init__(self, db: Database, audit: AuditChain, metrics_engine: MetricsEngine):
        self.db = db
        self.audit = audit
        self.metrics = metrics_engine
        self._init_schema()

    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_dashboards (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    owner_id TEXT NOT NULL,
                    widgets TEXT NOT NULL DEFAULT '[]',
                    layout TEXT NOT NULL DEFAULT '{}',
                    refresh_interval_seconds INTEGER NOT NULL DEFAULT 60,
                    is_public INTEGER NOT NULL DEFAULT 0,
                    tags TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_dashboard_widgets (
                    id TEXT PRIMARY KEY,
                    dashboard_id TEXT NOT NULL REFERENCES analytics_dashboards(id),
                    type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    config TEXT NOT NULL DEFAULT '{}',
                    position TEXT NOT NULL DEFAULT '{}',
                    data_source TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_dashboards_owner ON analytics_dashboards(owner_id)")

            # Funnels table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_funnels (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    steps TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)

    def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        """Create a new dashboard."""
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_dashboards (
                    id, name, description, owner_id, widgets, layout,
                    refresh_interval_seconds, is_public, tags, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                dashboard.id, dashboard.name, dashboard.description, dashboard.owner_id,
                json.dumps([w.__dict__ if hasattr(w, '__dict__') else w for w in dashboard.widgets]),
                json.dumps(dashboard.layout), dashboard.refresh_interval_seconds,
                int(dashboard.is_public), json.dumps(dashboard.tags),
                dashboard.created_at, dashboard.updated_at
            ))

            for widget in dashboard.widgets:
                w = widget if isinstance(widget, DashboardWidget) else DashboardWidget(**widget)
                conn.execute("""
                    INSERT INTO analytics_dashboard_widgets (
                        id, dashboard_id, type, title, config, position, data_source, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    w.id, dashboard.id, w.type, w.title,
                    json.dumps(w.config), json.dumps(w.position), w.data_source,
                    time.time(), time.time()
                ))

        self.audit.append("dashboard_created", "analytics_engine", {"dashboard_id": dashboard.id, "name": dashboard.name})
        return dashboard

    def get_dashboard(self, dashboard_id: str) -> Optional[Dashboard]:
        """Get dashboard by ID."""
        row = self.db.fetchone("SELECT * FROM analytics_dashboards WHERE id = ?", (dashboard_id,))
        if not row:
            return None

        widgets_rows = self.db.fetchall(
            "SELECT * FROM analytics_dashboard_widgets WHERE dashboard_id = ?",
            (dashboard_id,)
        )
        widgets = [DashboardWidget(
            id=r["id"], dashboard_id=r["dashboard_id"], type=r["type"], title=r["title"],
            config=json.loads(r["config"]), position=json.loads(r["position"]),
            data_source=r["data_source"]
        ) for r in widgets_rows]

        return Dashboard(
            id=row["id"], name=row["name"], description=row["description"],
            owner_id=row["owner_id"], widgets=widgets, layout=json.loads(row["layout"]),
            refresh_interval_seconds=row["refresh_interval_seconds"],
            is_public=bool(row["is_public"]), tags=json.loads(row["tags"]),
            created_at=row["created_at"], updated_at=row["updated_at"]
        )

    def list_dashboards(self, owner_id: Optional[str] = None, public_only: bool = False) -> List[Dashboard]:
        """List dashboards."""
        query = "SELECT * FROM analytics_dashboards WHERE 1=1"
        params = []
        if owner_id:
            query += " AND owner_id = ?"
            params.append(owner_id)
        if public_only:
            query += " AND is_public = 1"
        query += " ORDER BY updated_at DESC"

        rows = self.db.fetchall(query, tuple(params))
        return [self.get_dashboard(r["id"]) for r in rows]

    def update_dashboard(self, dashboard: Dashboard) -> Dashboard:
        """Update dashboard."""
        dashboard.updated_at = time.time()
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE analytics_dashboards SET
                    name = ?, description = ?, widgets = ?, layout = ?,
                    refresh_interval_seconds = ?, is_public = ?, tags = ?, updated_at = ?
                WHERE id = ?
            """, (
                dashboard.name, dashboard.description,
                json.dumps([w.__dict__ if hasattr(w, '__dict__') else w for w in dashboard.widgets]),
                json.dumps(dashboard.layout), dashboard.refresh_interval_seconds,
                int(dashboard.is_public), json.dumps(dashboard.tags),
                dashboard.updated_at, dashboard.id
            ))
        return dashboard

    def delete_dashboard(self, dashboard_id: str) -> bool:
        """Delete dashboard."""
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM analytics_dashboard_widgets WHERE dashboard_id = ?", (dashboard_id,))
            conn.execute("DELETE FROM analytics_dashboards WHERE id = ?", (dashboard_id,))
        return True

    async def query_dashboard(self, dashboard_id: str, time_range: Tuple[float, float]) -> Dict[str, Any]:
        """Query all widgets in a dashboard."""
        dashboard = self.get_dashboard(dashboard_id)
        if not dashboard:
            raise ValueError(f"Dashboard {dashboard_id} not found")

        start_time, end_time = time_range
        results = {}

        for widget in dashboard.widgets:
            try:
                if widget.type == "timeseries":
                    results[widget.id] = await self._query_timeseries(widget, start_time, end_time)
                elif widget.type == "metric":
                    results[widget.id] = await self._query_metric(widget, start_time, end_time)
                elif widget.type == "funnel":
                    results[widget.id] = await self._query_funnel(widget, start_time, end_time)
                elif widget.type == "cohort":
                    results[widget.id] = await self._query_cohort(widget, start_time, end_time)
                elif widget.type == "attribution":
                    results[widget.id] = await self._query_attribution(widget, start_time, end_time)
                elif widget.type == "table":
                    results[widget.id] = await self._query_table(widget, start_time, end_time)
            except Exception as e:
                results[widget.id] = {"error": str(e)}

        return {
            "dashboard_id": dashboard_id,
            "dashboard_name": dashboard.name,
            "time_range": {"start": start_time, "end": end_time},
            "widgets": results,
            "queried_at": time.time(),
        }

    async def _query_timeseries(self, widget: DashboardWidget, start_time: float, end_time: float) -> Dict:
        config = widget.config
        metric_id = config.get("metric_id") or widget.data_source
        window = AggregationWindow(config.get("window", "1h"))
        dimensions = config.get("dimensions", {})

        ts = self.metrics.get_time_series(metric_id, start_time, end_time, window, dimensions)
        return {
            "type": "timeseries",
            "metric_id": metric_id,
            "metric_name": ts.metric_name,
            "window": window.value,
            "points": [{"timestamp": p.timestamp, "value": p.value, "dimensions": p.dimensions} for p in ts.points],
        }

    async def _query_metric(self, widget: DashboardWidget, start_time: float, end_time: float) -> Dict:
        config = widget.config
        metric_id = config.get("metric_id") or widget.data_source
        dimensions = config.get("dimensions", {})

        values = self.metrics.compute_metric(metric_id, start_time, end_time, dimensions)
        metric = self.metrics.get_metric(metric_id)
        return {
            "type": "metric",
            "metric_id": metric_id,
            "metric_name": metric.name if metric else metric_id,
            "value": values[0].value if values else 0,
            "dimensions": values[0].dimensions if values else {},
            "unit": metric.unit if metric else "",
        }

    async def _query_funnel(self, widget: DashboardWidget, start_time: float, end_time: float) -> Dict:
        config = widget.config
        funnel_id = config.get("funnel_id") or widget.data_source
        steps = config.get("steps", [])

        # Get funnel from database or compute from config
        funnel = await self._get_or_compute_funnel(funnel_id, steps, start_time, end_time)
        return {
            "type": "funnel",
            "funnel_id": funnel_id,
            "name": funnel.name,
            "steps": [
                {
                    "name": step.name,
                    "count": funnel.step_counts.get(step.name, 0),
                    "conversion_from_previous": funnel.conversion_rates.get(step.name, 0),
                    "drop_off": funnel.drop_off_rates.get(step.name, 0),
                }
                for step in funnel.steps
            ],
            "total_users": funnel.total_users,
        }

    async def _query_cohort(self, widget: DashboardWidget, start_time: float, end_time: float) -> Dict:
        config = widget.config
        cohort_id = config.get("cohort_id") or widget.data_source
        cohort = await self._get_or_compute_cohort(cohort_id, config, start_time, end_time)
        return {
            "type": "cohort",
            "cohort_id": cohort_id,
            "name": cohort.name,
            "interval_days": cohort.interval_days,
            "cohorts": cohort.cohorts,
            "cohort_sizes": cohort.cohort_sizes,
        }

    async def _query_attribution(self, widget: DashboardWidget, start_time: float, end_time: float) -> Dict:
        config = widget.config
        model = config.get("model", "last_touch")
        results = await self._compute_attribution(model, start_time, end_time)
        return {
            "type": "attribution",
            "model": model,
            "results": results,
        }

    async def _query_table(self, widget: DashboardWidget, start_time: float, end_time: float) -> Dict:
        config = widget.config
        query = config.get("query", "")
        limit = config.get("limit", 100)

        if not query:
            return {"type": "table", "columns": [], "rows": []}

        # Safe query execution (in production, use parameterized queries)
        rows = self.db.fetchall(query + f" LIMIT {limit}")
        columns = list(rows[0].keys()) if rows else []
        return {
            "type": "table",
            "columns": columns,
            "rows": [list(r.values()) for r in rows],
        }

    async def _get_or_compute_funnel(self, funnel_id: str, steps: List[Dict], start_time: float, end_time: float) -> FunnelResult:
        """Get or compute funnel."""
        # Check if stored
        row = self.db.fetchone("SELECT * FROM analytics_funnels WHERE id = ?", (funnel_id,))
        if row:
            funnel_steps = [FunnelStep(**json.loads(s)) for s in json.loads(row["steps"])]
        else:
            funnel_steps = [FunnelStep(**s) for s in steps]

        # Compute funnel
        step_counts = {}
        prev_count = 0
        for i, step in enumerate(funnel_steps):
            query = """
                SELECT COUNT(DISTINCT COALESCE(user_id, anonymous_id)) as count
                FROM analytics_events
                WHERE event_type = ? AND timestamp BETWEEN ? AND ?
            """
            params = [step.event_name, start_time, end_time]
            if step.filters:
                for k, v in step.filters.items():
                    query += f" AND JSON_EXTRACT(enriched_properties, '$.{k}') = ?"
                    params.append(v)

            row = self.db.fetchone(query, tuple(params))
            count = row["count"] if row else 0
            step_counts[step.name] = count
            prev_count = count if i == 0 else prev_count

        # Calculate conversions
        conversions = {}
        drop_offs = {}
        first_count = step_counts.get(funnel_steps[0].name, 0) if funnel_steps else 0
        for i, step in enumerate(funnel_steps):
            count = step_counts.get(step.name, 0)
            if i == 0:
                conversions[step.name] = 1.0
                drop_offs[step.name] = 0.0
            else:
                prev = step_counts.get(funnel_steps[i-1].name, 0)
                conversions[step.name] = count / prev if prev > 0 else 0.0
                drop_offs[step.name] = 1.0 - conversions[step.name]

        return FunnelResult(
            funnel_id=funnel_id,
            name=f"Funnel {funnel_id}",
            steps=funnel_steps,
            step_counts=step_counts,
            conversion_rates=conversions,
            drop_off_rates=drop_offs,
            period_start=start_time,
            period_end=end_time,
            total_users=first_count,
        )

    async def _get_or_compute_cohort(self, cohort_id: str, config: Dict, start_time: float, end_time: float) -> CohortResult:
        """Get or compute cohort retention."""
        cohort_event = config.get("cohort_event", "signup")
        return_event = config.get("return_event", "active")
        interval_days = config.get("interval_days", 1)
        max_intervals = config.get("max_intervals", 30)

        # Compute cohorts
        query = """
            SELECT DATE(timestamp, 'unixepoch') as cohort_date, COALESCE(user_id, anonymous_id) as user_id
            FROM analytics_events
            WHERE event_type = ? AND timestamp BETWEEN ? AND ?
        """
        cohort_rows = self.db.fetchall(query, (cohort_event, start_time, end_time))

        cohorts = {}
        for row in cohort_rows:
            date = row["cohort_date"]
            user = row["user_id"]
            if date not in cohorts:
                cohorts[date] = set()
            cohorts[date].add(user)

        # Return events
        return_query = """
            SELECT DATE(timestamp, 'unixepoch') as return_date, COALESCE(user_id, anonymous_id) as user_id
            FROM analytics_events
            WHERE event_type = ? AND timestamp BETWEEN ? AND ?
        """
        return_rows = self.db.fetchall(return_query, (return_event, start_time, end_time))

        user_returns = {}
        for row in return_rows:
            user = row["user_id"]
            date = row["return_date"]
            if user not in user_returns:
                user_returns[user] = set()
            user_returns[user].add(date)

        # Build retention matrix
        retention = {}
        cohort_sizes = {}
        for cohort_date, users in cohorts.items():
            cohort_sizes[cohort_date] = len(users)
            retention[cohort_date] = {"total": len(users), "returns": {}}
            for user in users:
                if user in user_returns:
                    for return_date in user_returns[user]:
                        if return_date >= cohort_date:
                            days_diff = (time.mktime(time.strptime(return_date, "%Y-%m-%d")) -
                                        time.mktime(time.strptime(cohort_date, "%Y-%m-%d"))) / 86400
                            day_bucket = int(days_diff // interval_days) * interval_days
                            if day_bucket <= max_intervals:
                                if day_bucket not in retention[cohort_date]["returns"]:
                                    retention[cohort_date]["returns"][day_bucket] = 0
                                retention[cohort_date]["returns"][day_bucket] += 1

        # Convert counts to rates
        for cohort_date in retention:
            total = retention[cohort_date]["total"]
            # Day 0 retention is always 1.0 (cohort members are present on day 0)
            retention[cohort_date]["returns"][0] = 1.0
            for day in retention[cohort_date]["returns"]:
                if day != 0:
                    retention[cohort_date]["returns"][day] = retention[cohort_date]["returns"][day] / total if total > 0 else 0

        return CohortResult(
            cohort_id=cohort_id,
            name=f"Cohort {cohort_id}",
            cohorts=retention,
            cohort_sizes=cohort_sizes,
            interval_days=interval_days,
            period_start=start_time,
            period_end=end_time,
        )

    async def _compute_attribution(self, model: str, start_time: float, end_time: float) -> List[Dict]:
        """Compute attribution for conversions in period."""
        # Get conversion events
        conv_query = """
            SELECT user_id, timestamp, JSON_EXTRACT(enriched_properties, '$.revenue') as value
            FROM analytics_events
            WHERE event_type IN ('purchase', 'signup', 'conversion', 'subscription')
            AND timestamp BETWEEN ? AND ?
        """
        conversions = self.db.fetchall(conv_query, (start_time, end_time))

        results = []
        for conv in conversions:
            user_id = conv["user_id"]
            if not user_id:
                continue

            # Get touchpoints for this user before conversion
            tp_query = """
                SELECT timestamp, JSON_EXTRACT(enriched_properties, '$.utm_source') as source,
                       JSON_EXTRACT(enriched_properties, '$.utm_medium') as medium,
                       JSON_EXTRACT(enriched_properties, '$.utm_campaign') as campaign,
                       JSON_EXTRACT(enriched_properties, '$.utm_content') as content,
                       JSON_EXTRACT(enriched_properties, '$.utm_term') as term,
                       JSON_EXTRACT(enriched_properties, '$.channel') as channel
                FROM analytics_events
                WHERE COALESCE(user_id, anonymous_id) = ?
                AND timestamp < ?
                AND (source IS NOT NULL OR medium IS NOT NULL OR campaign IS NOT NULL OR channel IS NOT NULL)
                ORDER BY timestamp
            """
            touchpoints = self.db.fetchall(tp_query, (user_id, conv["timestamp"]))

            if not touchpoints:
                continue

            # Apply attribution model
            credited = {}
            if model == "first_touch":
                credited[touchpoints[0]["timestamp"]] = 1.0
            elif model == "last_touch":
                credited[touchpoints[-1]["timestamp"]] = 1.0
            elif model == "linear":
                credit = 1.0 / len(touchpoints)
                for tp in touchpoints:
                    credited[tp["timestamp"]] = credit
            elif model == "time_decay":
                # Exponential decay: more recent = more credit
                half_life = 7 * 86400  # 7 days
                weights = []
                for tp in touchpoints:
                    days_diff = (conv["timestamp"] - tp["timestamp"]) / 86400
                    weight = math.exp(-days_diff * math.log(2) / 7)
                    weights.append(weight)
                total = sum(weights)
                for i, tp in enumerate(touchpoints):
                    credited[tp["timestamp"]] = weights[i] / total if total > 0 else 0
            elif model == "u_shaped":
                # 40% first, 40% last, 20% distributed
                if len(touchpoints) == 1:
                    credited[touchpoints[0]["timestamp"]] = 1.0
                elif len(touchpoints) == 2:
                    credited[touchpoints[0]["timestamp"]] = 0.5
                    credited[touchpoints[1]["timestamp"]] = 0.5
                else:
                    credited[touchpoints[0]["timestamp"]] = 0.4
                    credited[touchpoints[-1]["timestamp"]] = 0.4
                    remaining = 0.2 / (len(touchpoints) - 2)
                    for tp in touchpoints[1:-1]:
                        credited[tp["timestamp"]] = remaining

            results.append({
                "user_id": user_id,
                "conversion_timestamp": conv["timestamp"],
                "conversion_value": conv["value"] or 0,
                "model": model,
                "credited_touchpoints": credited,
            })

        return results


# ============================================================================
# Anomaly Detection
# ============================================================================

class AnomalyDetector:
    """Statistical and ML-based anomaly detection."""

    def __init__(self, db: Database, audit: AuditChain, metrics_engine: MetricsEngine):
        self.db = db
        self.audit = audit
        self.metrics = metrics_engine
        self._rules: Dict[str, AnomalyRule] = {}
        self._alerts: List[AnomalyAlert] = []
        self._last_alert: Dict[str, float] = {}  # rule_id -> last_alert_time
        self._init_schema()

    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_anomaly_rules (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    metric_id TEXT NOT NULL,
                    detection_type TEXT NOT NULL,
                    parameters TEXT NOT NULL DEFAULT '{}',
                    severity TEXT NOT NULL DEFAULT 'warning',
                    cooldown_minutes INTEGER NOT NULL DEFAULT 60,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    notification_channels TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_anomaly_alerts (
                    id TEXT PRIMARY KEY,
                    rule_id TEXT NOT NULL,
                    rule_name TEXT NOT NULL,
                    metric_id TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    detected_at REAL NOT NULL,
                    value REAL NOT NULL,
                    expected_value REAL NOT NULL,
                    deviation REAL NOT NULL,
                    dimensions TEXT NOT NULL DEFAULT '{}',
                    message TEXT,
                    acknowledged INTEGER NOT NULL DEFAULT 0,
                    acknowledged_at REAL,
                    acknowledged_by TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_detected ON analytics_anomaly_alerts(detected_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_rule ON analytics_anomaly_alerts(rule_id)")

    def add_rule(self, rule: AnomalyRule):
        """Add anomaly detection rule."""
        self._rules[rule.id] = rule
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO analytics_anomaly_rules (
                    id, name, description, metric_id, detection_type, parameters,
                    severity, cooldown_minutes, enabled, notification_channels,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                rule.id, rule.name, rule.description, rule.metric_id, rule.detection_type,
                json.dumps(rule.parameters), (rule.severity.value if hasattr(rule.severity, 'value') else str(rule.severity)), rule.cooldown_minutes,
                int(rule.enabled), json.dumps(rule.notification_channels),
                time.time(), time.time()
            ))

    def get_rule(self, rule_id: str) -> Optional[AnomalyRule]:
        return self._rules.get(rule_id)

    def list_rules(self) -> List[AnomalyRule]:
        return list(self._rules.values())

    def remove_rule(self, rule_id: str) -> bool:
        if rule_id in self._rules:
            del self._rules[rule_id]
            with self.db.transaction() as conn:
                conn.execute("DELETE FROM analytics_anomaly_rules WHERE id = ?", (rule_id,))
            return True
        return False

    async def check_anomalies(self, metric_id: str, current_value: float, dimensions: Dict[str, str],
                              timestamp: float = None) -> List[AnomalyAlert]:
        """Check all rules for a metric."""
        timestamp = timestamp or time.time()
        alerts = []

        for rule in self._rules.values():
            if not rule.enabled or rule.metric_id != metric_id:
                continue

            # Check cooldown
            last = self._last_alert.get(rule.id, 0)
            if timestamp - last < rule.cooldown_minutes * 60:
                continue

            alert = await self._evaluate_rule(rule, current_value, dimensions, timestamp)
            if alert:
                alerts.append(alert)
                self._last_alert[rule.id] = timestamp
                self._alerts.append(alert)
                await self._store_alert(alert)
                await self._notify_alert(alert)

        return alerts

    async def _evaluate_rule(
        self,
        rule: AnomalyRule,
        current_value: float,
        dimensions: Dict[str, str],
        timestamp: float,
    ) -> Optional[AnomalyAlert]:
        """Evaluate a single anomaly rule."""
        params = rule.parameters
        detection_type = rule.detection_type

        # For threshold detection, we don't need historical data
        if detection_type == "threshold":
            threshold = params.get("threshold", 0)
            operator = params.get("operator", ">")
            if operator == ">" and current_value > threshold:
                triggered = True
                deviation = current_value - threshold
                expected = threshold
            elif operator == "<" and current_value < threshold:
                triggered = True
                deviation = threshold - current_value
                expected = threshold
            elif operator == ">=" and current_value >= threshold:
                triggered = True
                deviation = current_value - threshold
                expected = threshold
            elif operator == "<=" and current_value <= threshold:
                triggered = True
                deviation = threshold - current_value
                expected = threshold
            else:
                triggered = False

            if not triggered:
                return None
        else:
            # Get historical data for baseline (z-score, iqr, rate_of_change, ml)
            lookback_hours = params.get("lookback_hours", 24)
            start_time = timestamp - (lookback_hours * 3600)

            historical = self.metrics.get_time_series(
                rule.metric_id, start_time, timestamp,
                AggregationWindow.HOUR, dimensions
            )

            if len(historical.points) < params.get("min_samples", 10):
                return None  # Not enough data

            values = [p.value for p in historical.points]
            mean_val = sum(values) / len(values)
            std_dev = math.sqrt(sum((v - mean_val) ** 2 for v in values) / len(values)) if len(values) > 1 else 0

            expected = mean_val
            deviation = 0.0
            triggered = False

            if detection_type == "z_score":
                if std_dev > 0:
                    z_score = abs(current_value - mean_val) / std_dev
                    threshold = params.get("threshold", 3.0)
                    if z_score > threshold:
                        triggered = True
                        deviation = z_score
                        expected = mean_val

            elif detection_type == "iqr":
                # Interquartile range
                sorted_vals = sorted(values)
                q1_idx = len(sorted_vals) // 4
                q3_idx = 3 * len(sorted_vals) // 4
                q1 = sorted_vals[q1_idx]
                q3 = sorted_vals[q3_idx]
                iqr = q3 - q1
                lower = q1 - 1.5 * iqr
                upper = q3 + 1.5 * iqr
                if current_value < lower or current_value > upper:
                    triggered = True
                    deviation = min(abs(current_value - lower), abs(current_value - upper))
                    expected = (lower + upper) / 2

            elif detection_type == "rate_of_change":
                if len(values) >= 2:
                    prev = values[-2]
                    if prev != 0:
                        roc = abs(current_value - prev) / abs(prev)
                        threshold = params.get("threshold", 0.5)  # 50% change
                        if roc > threshold:
                            triggered = True
                            deviation = roc
                            expected = prev

            elif detection_type == "ml":
                # Placeholder for ML-based detection (isolation forest, etc.)
                # Would integrate with sklearn or similar
                pass

        if triggered:
            return AnomalyAlert(
                id=str(uuid.uuid4()),
                rule_id=rule.id,
                rule_name=rule.name,
                metric_id=rule.metric_id,
                metric_name=self.metrics.get_metric(rule.metric_id).name if self.metrics.get_metric(rule.metric_id) else rule.metric_id,
                severity=rule.severity,
                detected_at=timestamp,
                value=current_value,
                expected_value=expected,
                deviation=deviation,
                dimensions=dimensions,
                message=f"Anomaly detected: {rule.name} - value {current_value:.2f} deviates from expected {expected:.2f}",
            )

        return None

    async def _store_alert(self, alert: AnomalyAlert):
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_anomaly_alerts (
                    id, rule_id, rule_name, metric_id, metric_name, severity,
                    detected_at, value, expected_value, deviation, dimensions,
                    message, acknowledged, acknowledged_at, acknowledged_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert.id, alert.rule_id, alert.rule_name, alert.metric_id, alert.metric_name,
                alert.severity.value, alert.detected_at, alert.value, alert.expected_value,
                alert.deviation, json.dumps(alert.dimensions), alert.message,
                int(alert.acknowledged), alert.acknowledged_at, alert.acknowledged_by
            ))

    async def _notify_alert(self, alert: AnomalyAlert):
        rule = self._rules.get(alert.rule_id)
        if not rule:
            return

        for channel in rule.notification_channels:
            if channel.startswith("webhook:"):
                url = channel[8:]
                try:
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        await client.post(url, json={
                            "alert_id": alert.id,
                            "rule": alert.rule_name,
                            "metric": alert.metric_name,
                            "severity": alert.severity.value,
                            "value": alert.value,
                            "expected": alert.expected_value,
                            "message": alert.message,
                            "timestamp": alert.detected_at,
                        })
                except Exception:
                    pass  # Log but don't fail

    def get_alerts(self, rule_id: Optional[str] = None, limit: int = 100,
                   start_time: Optional[float] = None) -> List[AnomalyAlert]:
        query = "SELECT * FROM analytics_anomaly_alerts WHERE 1=1"
        params = []
        if rule_id:
            query += " AND rule_id = ?"
            params.append(rule_id)
        if start_time:
            query += " AND detected_at >= ?"
            params.append(start_time)
        query += " ORDER BY detected_at DESC LIMIT ?"
        params.append(limit)

        rows = self.db.fetchall(query, tuple(params))
        return [AnomalyAlert(
            id=r["id"], rule_id=r["rule_id"], rule_name=r["rule_name"],
            metric_id=r["metric_id"], metric_name=r["metric_name"],
            severity=AnomalySeverity(r["severity"]), detected_at=r["detected_at"],
            value=r["value"], expected_value=r["expected_value"],
            deviation=r["deviation"], dimensions=json.loads(r["dimensions"]),
            message=r["message"], acknowledged=bool(r["acknowledged"]),
            acknowledged_at=r["acknowledged_at"], acknowledged_by=r["acknowledged_by"]
        ) for r in rows]

    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE analytics_anomaly_alerts
                SET acknowledged = 1, acknowledged_at = ?, acknowledged_by = ?
                WHERE id = ?
            """, (time.time(), user_id, alert_id))
            return conn.execute("SELECT changes()").fetchone()[0] > 0


# ============================================================================
# Report Builder & Scheduler
# ============================================================================

class ReportEngine:
    """Custom report builder and scheduled delivery."""

    def __init__(self, db: Database, audit: AuditChain, dashboard_engine: DashboardEngine):
        self.db = db
        self.audit = audit
        self.dashboards = dashboard_engine
        self._reports: Dict[str, Report] = {}
        self._running = False
        self._scheduler_task: Optional[asyncio.Task] = None
        self._init_schema()

    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_reports (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    owner_id TEXT NOT NULL,
                    dashboard_id TEXT,
                    widgets TEXT NOT NULL DEFAULT '[]',
                    schedule TEXT NOT NULL DEFAULT 'on_demand',
                    recipients TEXT NOT NULL DEFAULT '[]',
                    format TEXT NOT NULL DEFAULT 'json',
                    filters TEXT NOT NULL DEFAULT '{}',
                    timezone TEXT NOT NULL DEFAULT 'UTC',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    last_run_at REAL,
                    next_run_at REAL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_report_runs (
                    id TEXT PRIMARY KEY,
                    report_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at REAL NOT NULL,
                    completed_at REAL,
                    result_url TEXT,
                    error TEXT,
                    row_count INTEGER DEFAULT 0
                )
            """)

    def create_report(self, report: Report) -> Report:
        """Create a new report."""
        # Calculate next run time
        report.next_run_at = self._calculate_next_run(report.schedule, report.timezone)
        self._reports[report.id] = report

        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_reports (
                    id, name, description, owner_id, dashboard_id, widgets,
                    schedule, recipients, format, filters, timezone, enabled,
                    last_run_at, next_run_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report.id, report.name, report.description, report.owner_id,
                report.dashboard_id, json.dumps(report.widgets),
                report.schedule.value, json.dumps(report.recipients),
                report.format.value, json.dumps(report.filters),
                report.timezone, int(report.enabled),
                report.last_run_at, report.next_run_at,
                report.created_at, report.updated_at
            ))

        return report

    def get_report(self, report_id: str) -> Optional[Report]:
        if report_id in self._reports:
            return self._reports[report_id]

        row = self.db.fetchone("SELECT * FROM analytics_reports WHERE id = ?", (report_id,))
        if not row:
            return None

        report = Report(
            id=row["id"], name=row["name"], description=row["description"],
            owner_id=row["owner_id"], dashboard_id=row["dashboard_id"],
            widgets=json.loads(row["widgets"]), schedule=ReportSchedule(row["schedule"]),
            recipients=json.loads(row["recipients"]), format=ExportFormat(row["format"]),
            filters=json.loads(row["filters"]), timezone=row["timezone"],
            enabled=bool(row["enabled"]), last_run_at=row["last_run_at"],
            next_run_at=row["next_run_at"], created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
        self._reports[report.id] = report
        return report

    def list_reports(self, owner_id: Optional[str] = None, enabled_only: bool = True) -> List[Report]:
        query = "SELECT * FROM analytics_reports WHERE 1=1"
        params = []
        if owner_id:
            query += " AND owner_id = ?"
            params.append(owner_id)
        if enabled_only:
            query += " AND enabled = 1"
        query += " ORDER BY created_at DESC"

        rows = self.db.fetchall(query, tuple(params))
        return [Report(
            id=r["id"], name=r["name"], description=r["description"],
            owner_id=r["owner_id"], dashboard_id=r["dashboard_id"],
            widgets=json.loads(r["widgets"]), schedule=ReportSchedule(r["schedule"]),
            recipients=json.loads(r["recipients"]), format=ExportFormat(r["format"]),
            filters=json.loads(r["filters"]), timezone=r["timezone"],
            enabled=bool(r["enabled"]), last_run_at=r["last_run_at"],
            next_run_at=r["next_run_at"], created_at=r["created_at"],
            updated_at=r["updated_at"]
        ) for r in rows]

    async def run_report(self, report_id: str, time_range: Optional[Tuple[float, float]] = None) -> Dict[str, Any]:
        """Execute a report and return results."""
        report = self.get_report(report_id)
        if not report:
            raise ValueError(f"Report {report_id} not found")

        run_id = str(uuid.uuid4())
        start_time = time.time()

        # Record run start
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_report_runs (id, report_id, status, started_at)
                VALUES (?, ?, ?, ?)
            """, (run_id, report_id, "running", start_time))

        try:
            # Determine time range
            if time_range:
                tr_start, tr_end = time_range
            else:
                tr_end = time.time()
                # Default to last 24 hours for scheduled reports
                tr_start = tr_end - 86400

            # Get dashboard data if dashboard_id specified
            if report.dashboard_id:
                dashboard_data = await self.dashboards.query_dashboard(report.dashboard_id, (tr_start, tr_end))
            else:
                # Query individual widgets
                dashboard_data = {"widgets": {}}
                for widget_id in report.widgets:
                    # Would need widget lookup - simplified
                    pass

            # Apply filters
            if report.filters:
                dashboard_data = self._apply_filters(dashboard_data, report.filters)

            # Format output
            result = self._format_report(dashboard_data, report.format)

            # Save result using system temp directory instead of hardcoded /tmp
            import tempfile
            result_path = Path(tempfile.gettempdir()) / f"report_{run_id}.{report.format.value}"
            if report.format == ExportFormat.CSV:
                self._write_csv(result, str(result_path))
            elif report.format == ExportFormat.JSON:
                with open(result_path, "w") as f:
                    json.dump(result, f, indent=2)
            elif report.format == ExportFormat.JSONL:
                with open(result_path, "w") as f:
                    for item in result.get("data", []):
                        f.write(json.dumps(item) + "\n")

            completed_at = time.time()

            # Update run record
            with self.db.transaction() as conn:
                conn.execute("""
                    UPDATE analytics_report_runs
                    SET status = ?, completed_at = ?, result_url = ?, row_count = ?
                    WHERE id = ?
                """, ("completed", completed_at, result_path, len(result.get("data", [])), run_id))

            # Update report last run
            report.last_run_at = completed_at
            report.next_run_at = self._calculate_next_run(report.schedule, report.timezone)
            report.updated_at = completed_at

            with self.db.transaction() as conn:
                conn.execute("""
                    UPDATE analytics_reports SET last_run_at = ?, next_run_at = ?, updated_at = ?
                    WHERE id = ?
                """, (report.last_run_at, report.next_run_at, report.updated_at, report_id))

            # Deliver to recipients
            await self._deliver_report(report, result_path, result)

            return {
                "run_id": run_id,
                "status": "completed",
                "result_url": result_path,
                "row_count": len(result.get("data", [])),
                "duration_ms": (completed_at - start_time) * 1000,
            }

        except Exception as e:
            with self.db.transaction() as conn:
                conn.execute("""
                    UPDATE analytics_report_runs SET status = ?, completed_at = ?, error = ?
                    WHERE id = ?
                """, ("failed", time.time(), str(e), run_id))
            raise

    def _calculate_next_run(self, schedule: ReportSchedule, timezone: str) -> float:
        """Calculate next run timestamp."""
        now = time.time()
        if schedule == ReportSchedule.ON_DEMAND:
            return 0
        elif schedule == ReportSchedule.HOURLY:
            return now + 3600 - (now % 3600)
        elif schedule == ReportSchedule.DAILY:
            return now + 86400 - (now % 86400)
        elif schedule == ReportSchedule.WEEKLY:
            return now + 604800 - (now % 604800)
        elif schedule == ReportSchedule.MONTHLY:
            # Approximate
            return now + 2592000 - (now % 2592000)
        return 0

    def _apply_filters(self, data: Dict, filters: Dict) -> Dict:
        """Apply filters to report data."""
        # Simplified filter application
        return data

    def _format_report(self, dashboard_data: Dict, format: ExportFormat) -> Dict:
        """Format report data for export."""
        return {
            "generated_at": time.time(),
            "format": format.value,
            "data": dashboard_data.get("widgets", {}),
        }

    def _write_csv(self, data: Dict, path: str):
        """Write report as CSV."""
        widgets = data.get("data", {})
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["widget_id", "widget_type", "metric", "value", "dimensions", "timestamp"])
            for widget_id, widget_data in widgets.items():
                if isinstance(widget_data, dict):
                    writer.writerow([
                        widget_id,
                        widget_data.get("type", ""),
                        widget_data.get("metric_name", widget_data.get("metric_id", "")),
                        widget_data.get("value", ""),
                        json.dumps(widget_data.get("dimensions", {})),
                        widget_data.get("timestamp", ""),
                    ])

    async def _deliver_report(self, report: Report, result_path: str, result: Dict):
        """Deliver report to recipients."""
        for recipient in report.recipients:
            if recipient.startswith("webhook:"):
                url = recipient[8:]
                try:
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        await client.post(url, json={
                            "report_id": report.id,
                            "report_name": report.name,
                            "result_url": result_path,
                            "data": result,
                        })
                except Exception:
                    pass
            elif "@" in recipient:
                # Email delivery - placeholder
                pass

    async def start_scheduler(self):
        """Start the report scheduler."""
        self._running = True
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())

    async def stop_scheduler(self):
        """Stop the report scheduler."""
        self._running = False
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass

    async def _scheduler_loop(self):
        """Check and run scheduled reports."""
        while self._running:
            now = time.time()
            for report in self._reports.values():
                if report.enabled and report.next_run_at and report.next_run_at <= now:
                    try:
                        await self.run_report(report.id)
                    except Exception as e:
                        self.audit.append("report_run_failed", "analytics_engine",
                                        {"report_id": report.id, "error": str(e)})
            await asyncio.sleep(60)  # Check every minute


# ============================================================================
# Data Export
# ============================================================================

class ExportEngine:
    """Data export in multiple formats."""

    def __init__(self, db: Database, audit: AuditChain):
        self.db = db
        self.audit = audit
        self._jobs: Dict[str, ExportJob] = {}
        self._init_schema()

    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_export_jobs (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    query TEXT NOT NULL,
                    format TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    schedule TEXT NOT NULL DEFAULT 'on_demand',
                    filters TEXT NOT NULL DEFAULT '{}',
                    compression INTEGER NOT NULL DEFAULT 0,
                    encryption INTEGER NOT NULL DEFAULT 0,
                    password TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    progress REAL NOT NULL DEFAULT 0.0,
                    result_url TEXT,
                    error TEXT,
                    created_at REAL NOT NULL,
                    started_at REAL,
                    completed_at REAL
                )
            """)

    def create_export_job(self, job: ExportJob) -> ExportJob:
        """Create an export job."""
        self._jobs[job.id] = job
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_export_jobs (
                    id, name, query, format, destination, schedule, filters,
                    compression, encryption, password, status, progress,
                    result_url, error, created_at, started_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.id, job.name, job.query, job.format.value, job.destination,
                job.schedule.value, json.dumps(job.filters), int(job.compression),
                int(job.encryption), job.password, job.status, job.progress,
                job.result_url, job.error, job.created_at, job.started_at, job.completed_at
            ))
        return job

    def get_job(self, job_id: str) -> Optional[ExportJob]:
        if job_id in self._jobs:
            return self._jobs[job_id]

        row = self.db.fetchone("SELECT * FROM analytics_export_jobs WHERE id = ?", (job_id,))
        if not row:
            return None

        job = ExportJob(
            id=row["id"], name=row["name"], query=row["query"],
            format=ExportFormat(row["format"]), destination=row["destination"],
            schedule=ReportSchedule(row["schedule"]), filters=json.loads(row["filters"]),
            compression=bool(row["compression"]), encryption=bool(row["encryption"]),
            password=row["password"] or "", status=row["status"],
            progress=row["progress"], result_url=row["result_url"],
            error=row["error"], created_at=row["created_at"],
            started_at=row["started_at"], completed_at=row["completed_at"]
        )
        self._jobs[job.id] = job
        return job

    async def run_export(self, job_id: str) -> ExportJob:
        """Execute an export job."""
        job = self.get_job(job_id)
        if not job:
            raise ValueError(f"Export job {job_id} not found")

        job.status = "running"
        job.started_at = time.time()
        job.progress = 0.0

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE analytics_export_jobs SET status = ?, started_at = ?, progress = ?
                WHERE id = ?
            """, (job.status, job.started_at, job.progress, job_id))

        try:
            # Execute query in chunks
            chunk_size = 10000
            offset = 0
            all_rows = []

            while True:
                chunk_query = f"{job.query} LIMIT {chunk_size} OFFSET {offset}"
                rows = self.db.fetchall(chunk_query, tuple(job.filters.values()))
                if not rows:
                    break
                all_rows.extend([dict(r) for r in rows])
                offset += chunk_size
                job.progress = min(0.9, offset / 100000)  # Rough progress

                with self.db.transaction() as conn:
                    conn.execute("UPDATE analytics_export_jobs SET progress = ? WHERE id = ?",
                               (job.progress, job_id))

            # Write output
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{job.name}_{timestamp}.{job.format.value}"
            output_path = str(Path(tempfile.gettempdir()) / filename)

            if job.format == ExportFormat.CSV:
                self._write_csv(all_rows, output_path)
            elif job.format == ExportFormat.JSON:
                with open(output_path, "w") as f:
                    json.dump(all_rows, f, indent=2)
            elif job.format == ExportFormat.JSONL:
                with open(output_path, "w") as f:
                    for row in all_rows:
                        f.write(json.dumps(row) + "\n")
            elif job.format == ExportFormat.PARQUET:
                self._write_parquet(all_rows, output_path)
            elif job.format == ExportFormat.WEBHOOK:
                await self._send_webhook(job.destination, all_rows)
                output_path = job.destination

            # Compress if requested
            if job.compression and job.format != ExportFormat.WEBHOOK:
                import gzip
                compressed_path = output_path + ".gz"
                with open(output_path, "rb") as f_in:
                    with gzip.open(compressed_path, "wb") as f_out:
                        f_out.write(f_in.read())
                output_path = compressed_path

            # Encrypt if requested
            if job.encryption and job.password and job.format != ExportFormat.WEBHOOK:
                output_path = self._encrypt_file(output_path, job.password)

            job.status = "completed"
            job.completed_at = time.time()
            job.progress = 1.0
            job.result_url = output_path

            with self.db.transaction() as conn:
                conn.execute("""
                    UPDATE analytics_export_jobs
                    SET status = ?, completed_at = ?, progress = ?, result_url = ?
                    WHERE id = ?
                """, (job.status, job.completed_at, job.progress, job.result_url, job_id))

            self.audit.append("export_completed", "analytics_engine",
                            {"job_id": job_id, "rows": len(all_rows), "format": job.format.value})

            return job

        except Exception as e:
            job.status = "failed"
            job.error = str(e)
            job.completed_at = time.time()

            with self.db.transaction() as conn:
                conn.execute("""
                    UPDATE analytics_export_jobs SET status = ?, completed_at = ?, error = ?
                    WHERE id = ?
                """, (job.status, job.completed_at, job.error, job_id))

            raise

    def _write_csv(self, rows: List[Dict], path: str):
        if not rows:
            with open(path, "w") as f:
                f.write("")
            return

        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def _write_parquet(self, rows: List[Dict], path: str):
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
            table = pa.Table.from_pylist(rows)
            pq.write_table(table, path)
        except ImportError:
            # Fallback to JSON
            with open(path.replace(".parquet", ".json"), "w") as f:
                json.dump(rows, f)

    def _encrypt_file(self, path: str, password: str) -> str:
        """Encrypt file with AES (placeholder - use cryptography in production)."""
        # Simplified: just append .enc
        encrypted_path = path + ".enc"
        import shutil
        shutil.copy2(path, encrypted_path)
        return encrypted_path

    async def _send_webhook(self, url: str, data: List[Dict]):
        async with httpx.AsyncClient(timeout=30.0) as client:
            await client.post(url, json={"data": data})


# ============================================================================
# Privacy Compliance
# ============================================================================

class PrivacyEngine:
    """GDPR, CCPA, and other privacy regulation compliance."""

    def __init__(self, db: Database, audit: AuditChain, pii_detector: PIIDetector):
        self.db = db
        self.audit = audit
        self.pii_detector = pii_detector
        self._policies: Dict[str, PrivacyPolicy] = {}
        self._requests: Dict[str, DataSubjectRequest] = {}
        self._init_schema()

    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_privacy_policies (
                    id TEXT PRIMARY KEY,
                    regulation TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    pii_fields TEXT NOT NULL DEFAULT '[]',
                    retention_days INTEGER NOT NULL DEFAULT 365,
                    anonymization_rules TEXT NOT NULL DEFAULT '{}',
                    consent_required INTEGER NOT NULL DEFAULT 1,
                    right_to_deletion INTEGER NOT NULL DEFAULT 1,
                    right_to_portability INTEGER NOT NULL DEFAULT 1,
                    data_processing_basis TEXT NOT NULL DEFAULT 'legitimate_interest',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_data_subject_requests (
                    id TEXT PRIMARY KEY,
                    subject_id TEXT NOT NULL,
                    request_type TEXT NOT NULL,
                    regulation TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    requested_at REAL NOT NULL,
                    completed_at REAL,
                    details TEXT NOT NULL DEFAULT '{}'
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_dsr_subject ON analytics_data_subject_requests(subject_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_dsr_status ON analytics_data_subject_requests(status)")

    def add_policy(self, policy: PrivacyPolicy):
        """Add privacy policy."""
        self._policies[policy.id] = policy
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO analytics_privacy_policies (
                    id, regulation, name, description, pii_fields, retention_days,
                    anonymization_rules, consent_required, right_to_deletion,
                    right_to_portability, data_processing_basis, enabled,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                policy.id, policy.regulation.value, policy.name, policy.description,
                json.dumps(policy.pii_fields), policy.retention_days,
                json.dumps(policy.anonymization_rules), int(policy.consent_required),
                int(policy.right_to_deletion), int(policy.right_to_portability),
                policy.data_processing_basis, int(policy.enabled),
                time.time(), time.time()
            ))

    def get_policy(self, policy_id: str) -> Optional[PrivacyPolicy]:
        return self._policies.get(policy_id)

    def list_policies(self, regulation: Optional[PrivacyRegulation] = None) -> List[PrivacyPolicy]:
        policies = list(self._policies.values())
        if regulation:
            policies = [p for p in policies if p.regulation == regulation]
        return policies

    def create_data_subject_request(
        self,
        subject_id: str,
        request_type: str,
        regulation: PrivacyRegulation,
        details: Optional[Dict] = None,
    ) -> DataSubjectRequest:
        """Create a data subject request (access, deletion, portability, etc.)."""
        request = DataSubjectRequest(
            id=str(uuid.uuid4()),
            subject_id=subject_id,
            request_type=request_type,
            regulation=regulation,
            details=details or {},
        )
        self._requests[request.id] = request

        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_data_subject_requests (
                    id, subject_id, request_type, regulation, status, requested_at, details
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                request.id, request.subject_id, request.request_type,
                request.regulation.value, request.status, request.requested_at,
                json.dumps(request.details)
            ))

        return request

    async def process_request(self, request_id: str) -> DataSubjectRequest:
        """Process a data subject request."""
        request = self._requests.get(request_id)
        if not request:
            row = self.db.fetchone("SELECT * FROM analytics_data_subject_requests WHERE id = ?", (request_id,))
            if not row:
                raise ValueError(f"Request {request_id} not found")
            request = DataSubjectRequest(
                id=row["id"], subject_id=row["subject_id"], request_type=row["request_type"],
                regulation=PrivacyRegulation(row["regulation"]), status=row["status"],
                requested_at=row["requested_at"], completed_at=row["completed_at"],
                details=json.loads(row["details"])
            )
            self._requests[request.id] = request

        request.status = "processing"
        self._update_request_status(request)

        try:
            if request.request_type == "access":
                await self._handle_access_request(request)
            elif request.request_type == "deletion":
                await self._handle_deletion_request(request)
            elif request.request_type == "portability":
                await self._handle_portability_request(request)
            elif request.request_type == "rectification":
                await self._handle_rectification_request(request)
            elif request.request_type == "restriction":
                await self._handle_restriction_request(request)

            request.status = "completed"
            request.completed_at = time.time()
            self._update_request_status(request)

        except Exception as e:
            request.status = "failed"
            request.details["error"] = str(e)
            self._update_request_status(request)
            raise

        return request

    def _update_request_status(self, request: DataSubjectRequest):
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE analytics_data_subject_requests
                SET status = ?, completed_at = ?, details = ?
                WHERE id = ?
            """, (request.status, request.completed_at, json.dumps(request.details), request.id))

    async def _handle_access_request(self, request: DataSubjectRequest):
        """Handle data access request - export all data for subject."""
        subject_id = request.subject_id

        # Find all events for this user
        events = self.db.fetchall(
            "SELECT * FROM analytics_events WHERE user_id = ? OR anonymous_id = ?",
            (subject_id, subject_id)
        )

        raw_events = self.db.fetchall(
            "SELECT * FROM analytics_raw_events WHERE user_id = ? OR anonymous_id = ?",
            (subject_id, subject_id)
        )

        # Export to file
        export_data = {
            "subject_id": subject_id,
            "request_id": request.id,
            "generated_at": time.time(),
            "events": [dict(r) for r in events],
            "raw_events": [dict(r) for r in raw_events],
        }

        path = str(Path(tempfile.gettempdir()) / f"dsr_access_{request.id}.json")
        with open(path, "w") as f:
            json.dump(export_data, f, indent=2)

        request.details["export_path"] = path
        request.details["event_count"] = len(events)
        request.details["raw_event_count"] = len(raw_events)

    async def _handle_deletion_request(self, request: DataSubjectRequest):
        """Handle right to deletion (right to be forgotten)."""
        subject_id = request.subject_id

        # Check applicable policies
        applicable = [p for p in self._policies.values() if p.enabled and p.right_to_deletion]
        if not applicable:
            raise ValueError("No applicable privacy policy allows deletion")

        # Delete or anonymize data
        with self.db.transaction() as conn:
            # Anonymize events (keep for analytics but remove PII)
            conn.execute("""
                UPDATE analytics_events
                SET user_id = 'DELETED', anonymous_id = 'DELETED',
                    enriched_properties = '{}'
                WHERE user_id = ? OR anonymous_id = ?
            """, (subject_id, subject_id))

            conn.execute("""
                UPDATE analytics_raw_events
                SET user_id = 'DELETED', anonymous_id = 'DELETED',
                    properties = '{}', context = '{}'
                WHERE user_id = ? OR anonymous_id = ?
            """, (subject_id, subject_id))

            deleted_events = conn.execute("SELECT changes()").fetchone()[0]

        request.details["deleted_events"] = deleted_events
        request.details["subject_id"] = subject_id

        self.audit.append("data_deletion", "privacy_engine",
                        {"subject_id": subject_id, "request_id": request.id, "events_affected": deleted_events})

    async def _handle_portability_request(self, request: DataSubjectRequest):
        """Handle data portability request - export in machine-readable format."""
        # Similar to access but structured for portability
        await self._handle_access_request(request)
        request.details["format"] = "json"  # Machine-readable

    async def _handle_rectification_request(self, request: DataSubjectRequest):
        """Handle data rectification request."""
        corrections = request.details.get("corrections", {})
        subject_id = request.subject_id

        VALIDATED_FIELDS = {'enriched_properties', 'user_id', 'anonymous_id', 'campaign_id'}

        with self.db.transaction() as conn:
            for field, new_value in corrections.items():
                if field not in VALIDATED_FIELDS:
                    continue  # Skip unvalidated field names to prevent SQL injection
                conn.execute(f"""
                    UPDATE analytics_events
                    SET enriched_properties = JSON_SET(enriched_properties, '$.{field}', ?)
                    WHERE user_id = ? OR anonymous_id = ?
                """, (new_value, subject_id, subject_id))

        request.details["corrected_fields"] = list(corrections.keys())

    async def _handle_restriction_request(self, request: DataSubjectRequest):
        """Handle processing restriction request."""
        # Mark subject's data as restricted
        subject_id = request.subject_id

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE analytics_events
                SET enriched_properties = JSON_SET(enriched_properties, '$.privacy_restricted', 1)
                WHERE user_id = ? OR anonymous_id = ?
            """, (subject_id, subject_id))

        request.details["restricted"] = True

    def apply_retention_policies(self) -> Dict[str, int]:
        """Apply data retention policies - delete/anonymize old data."""
        results = {}

        for policy in self._policies.values():
            if not policy.enabled:
                continue

            cutoff = time.time() - (policy.retention_days * 86400)

            with self.db.transaction() as conn:
                # Anonymize old raw events
                conn.execute("""
                    UPDATE analytics_raw_events
                    SET properties = '{}', context = '{}', user_id = 'ANONYMIZED', anonymous_id = 'ANONYMIZED'
                    WHERE timestamp < ? AND user_id != 'ANONYMIZED'
                """, (cutoff,))
                anonymized = conn.execute("SELECT changes()").fetchone()[0]

                # Delete very old processed events (keep aggregates)
                conn.execute("DELETE FROM analytics_events WHERE timestamp < ?", (cutoff - 86400,))
                deleted = conn.execute("SELECT changes()").fetchone()[0]

            results[policy.id] = {"anonymized": anonymized, "deleted": deleted}

        return results

    def check_consent(self, user_id: str, purpose: str) -> bool:
        """Check if user has consented to data processing for a purpose."""
        # In production, this would check a consent database
        # For now, return True (legitimate interest basis)
        policy = next((p for p in self._policies.values() if p.enabled), None)
        if policy and policy.consent_required:
            # Would check actual consent record
            return True
        return True


# ============================================================================
# AG-UI Integration
# ============================================================================

class AGUIAnalyticsHandler:
    """Handle AG-UI protocol analytics messages."""

    def __init__(self, analytics_engine: "AnalyticsEngine"):
        self.engine = analytics_engine

    async def handle_track(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle analytics.track message."""
        event = RawEvent(
            source=payload.get("source", "ag_ui"),
            event_type=payload.get("event", ""),
            user_id=payload.get("user_id", ""),
            anonymous_id=payload.get("anonymous_id", ""),
            session_id=payload.get("session_id", ""),
            properties=payload.get("properties", {}),
            context=payload.get("context", {}),
            ingestion_protocol=IngestionProtocol.AG_UI,
        )
        result = await self.engine.ingestion.ingest_http([event])
        return {"success": result["accepted"] > 0, "event_id": event.id}

    async def handle_query(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle analytics.query message."""
        query_type = payload.get("query_type", "metric")
        params = payload.get("params", {})

        if query_type == "metric":
            metric_id = params.get("metric_id")
            start = params.get("start_time", time.time() - 3600)
            end = params.get("end_time", time.time())
            dimensions = params.get("dimensions")
            values = self.engine.metrics.compute_metric(metric_id, start, end, dimensions)
            return {"values": [v.__dict__ for v in values]}

        elif query_type == "timeseries":
            metric_id = params.get("metric_id")
            start = params.get("start_time", time.time() - 3600)
            end = params.get("end_time", time.time())
            window = AggregationWindow(params.get("window", "1h"))
            dimensions = params.get("dimensions")
            ts = self.engine.metrics.get_time_series(metric_id, start, end, window, dimensions)
            return {"timeseries": ts.__dict__}

        elif query_type == "funnel":
            funnel_id = params.get("funnel_id")
            steps = params.get("steps", [])
            start = params.get("start_time", time.time() - 86400)
            end = params.get("end_time", time.time())
            funnel = await self.engine.dashboards._get_or_compute_funnel(funnel_id, steps, start, end)
            return {"funnel": funnel.__dict__}

        elif query_type == "cohort":
            cohort_id = params.get("cohort_id")
            config = params.get("config", {})
            start = params.get("start_time", time.time() - 86400 * 30)
            end = params.get("end_time", time.time())
            cohort = await self.engine.dashboards._get_or_compute_cohort(cohort_id, config, start, end)
            return {"cohort": cohort.__dict__}

        return {"error": f"Unknown query type: {query_type}"}

    async def handle_report(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle analytics.report message."""
        report_id = payload.get("report_id")
        time_range = payload.get("time_range")
        if time_range:
            tr = (time_range["start"], time_range["end"])
        else:
            tr = None
        return await self.engine.reports.run_report(report_id, tr)

    async def handle_alert(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle analytics.alert message."""
        action = payload.get("action", "list")

        if action == "list":
            rule_id = payload.get("rule_id")
            limit = payload.get("limit", 100)
            alerts = self.engine.anomalies.get_alerts(rule_id, limit)
            return {"alerts": [a.__dict__ for a in alerts]}

        elif action == "acknowledge":
            alert_id = payload.get("alert_id")
            user_id = payload.get("user_id", "system")
            success = self.engine.anomalies.acknowledge_alert(alert_id, user_id)
            return {"success": success}

        elif action == "create_rule":
            rule = AnomalyRule(**payload.get("rule", {}))
            self.engine.anomalies.add_rule(rule)
            return {"success": True, "rule_id": rule.id}

        return {"error": f"Unknown alert action: {action}"}


# ============================================================================
# Main Analytics Engine
# ============================================================================

class AnalyticsEngine:
    """
    Main analytics engine orchestrating all subsystems.
    Provides unified interface for real-time analytics & reporting.
    """

    def __init__(
        self,
        db: Database,
        audit: AuditChain,
        policy: PolicyEngine,
        config: Optional[Dict[str, Any]] = None,
    ):
        self.db = db
        self.audit = audit
        self.policy = policy
        self.config = config or {}

        # Initialize components
        self.pii_detector = PIIDetector(self.config.get("pii_patterns"))

        # Load privacy policies
        self.privacy_policies = self._load_privacy_policies()

        # Core subsystems
        self.ingestion = EventIngestion(
            db, audit, policy, self.pii_detector, self.privacy_policies,
            max_batch_size=self.config.get("max_batch_size", 1000),
            flush_interval_seconds=self.config.get("flush_interval", 5.0),
        )

        self.metrics = MetricsEngine(db, audit)
        self.dashboards = DashboardEngine(db, audit, self.metrics)
        self.anomalies = AnomalyDetector(db, audit, self.metrics)
        self.reports = ReportEngine(db, audit, self.dashboards)
        self.exports = ExportEngine(db, audit)
        self.privacy = PrivacyEngine(db, audit, self.pii_detector)
        for p in self.privacy_policies:
            self.privacy._policies[p.id] = p
        for p in self.privacy_policies:
            self.privacy._policies[p.id] = p

        # AG-UI handler
        self.ag_ui = AGUIAnalyticsHandler(self)

        # Load persisted rules
        self._load_anomaly_rules()

        self._running = False

    def _load_privacy_policies(self) -> List[PrivacyPolicy]:
        """Load privacy policies from database."""
        policies = []
        rows = self.db.fetchall("SELECT * FROM analytics_privacy_policies WHERE enabled = 1")
        for row in rows:
            policy = PrivacyPolicy(
                id=row["id"], regulation=PrivacyRegulation(row["regulation"]),
                name=row["name"], description=row["description"],
                pii_fields=json.loads(row["pii_fields"]),
                retention_days=row["retention_days"],
                anonymization_rules=json.loads(row["anonymization_rules"]),
                consent_required=bool(row["consent_required"]),
                right_to_deletion=bool(row["right_to_deletion"]),
                right_to_portability=bool(row["right_to_portability"]),
                data_processing_basis=row["data_processing_basis"],
                enabled=bool(row["enabled"]),
            )
            policies.append(policy)
        
        if not policies:
            policies.append(PrivacyPolicy(
                id="default_gdpr",
                regulation=PrivacyRegulation.GDPR,
                name="Default GDPR Policy",
                description="Default privacy policy allowing deletion and portability",
                pii_fields=["email", "phone", "name", "address", "ip", "id_number", "financial", "location", "device_id"],
                retention_days=365,
                right_to_deletion=True,
                right_to_portability=True,
                enabled=True,
            ))
        return policies

    def _load_anomaly_rules(self):
        """Load anomaly rules from database."""
        rows = self.db.fetchall("SELECT * FROM analytics_anomaly_rules WHERE enabled = 1")
        for row in rows:
            rule = AnomalyRule(
                id=row["id"], name=row["name"], description=row["description"],
                metric_id=row["metric_id"], detection_type=row["detection_type"],
                parameters=json.loads(row["parameters"]),
                severity=AnomalySeverity(row["severity"]),
                cooldown_minutes=row["cooldown_minutes"],
                enabled=bool(row["enabled"]),
                notification_channels=json.loads(row["notification_channels"]),
            )
            self.anomalies._rules[rule.id] = rule

    async def start(self):
        """Start all background processors."""
        self._running = True
        await self.ingestion.start()
        await self.reports.start_scheduler()
        self.audit.append("analytics_engine_started", "analytics_engine", {})

    async def stop(self):
        """Stop all background processors."""
        self._running = False
        await self.ingestion.stop()
        await self.reports.stop_scheduler()
        self.audit.append("analytics_engine_stopped", "analytics_engine", {})

    # Convenience methods for common operations

    async def track_event(self, event: RawEvent, wait: bool = True) -> str:
        """Track a single event."""
        result = await self.ingestion.ingest_http([event])
        if wait:
            await self.ingestion.wait_until_empty()
        return event.id if result["accepted"] > 0 else ""

    async def track_events(self, events: List[RawEvent], wait: bool = True) -> Dict[str, int]:
        """Track multiple events."""
        result = await self.ingestion.ingest_http(events)
        if wait:
            await self.ingestion.wait_until_empty()
        return result

    def get_metric(self, metric_id: str, start: float, end: float,
                   dimensions: Optional[Dict] = None) -> List[MetricValue]:
        """Get computed metric values."""
        return self.metrics.compute_metric(metric_id, start, end, dimensions)

    def get_timeseries(self, metric_id: str, start: float, end: float,
                       window: AggregationWindow = AggregationWindow.HOUR,
                       dimensions: Optional[Dict] = None) -> TimeSeries:
        """Get time series for a metric."""
        return self.metrics.get_time_series(metric_id, start, end, window, dimensions)

    async def query_dashboard(self, dashboard_id: str, start: float, end: float) -> Dict:
        """Query dashboard data."""
        return await self.dashboards.query_dashboard(dashboard_id, (start, end))

    async def run_report(self, report_id: str, time_range: Optional[Tuple[float, float]] = None) -> Dict:
        """Run a report."""
        return await self.reports.run_report(report_id, time_range)

    def create_anomaly_rule(self, rule: AnomalyRule):
        """Create anomaly detection rule."""
        self.anomalies.add_rule(rule)

    async def check_anomalies(self, metric_id: str, value: float, dimensions: Dict[str, str]) -> List[AnomalyAlert]:
        """Check for anomalies on a metric value."""
        return await self.anomalies.check_anomalies(metric_id, value, dimensions)

    async def export_data(self, job: ExportJob) -> ExportJob:
        """Run data export."""
        self.exports.create_export_job(job)
        return await self.exports.run_export(job.id)

    def create_privacy_policy(self, policy: PrivacyPolicy):
        """Create privacy policy."""
        self.privacy.add_policy(policy)
        self.privacy_policies.append(policy)

    async def handle_data_subject_request(self, subject_id: str, request_type: str,
                                          regulation: PrivacyRegulation) -> DataSubjectRequest:
        """Handle GDPR/CCPA data subject request."""
        request = self.privacy.create_data_subject_request(subject_id, request_type, regulation)
        return await self.privacy.process_request(request.id)

    def apply_retention(self) -> Dict[str, int]:
        """Apply data retention policies."""
        return self.privacy.apply_retention_policies()


# ============================================================================
# Module Exports
# ============================================================================

__all__ = [
    # Enums
    "IngestionProtocol",
    "MetricType",
    "AggregationWindow",
    "AnomalySeverity",
    "ExportFormat",
    "PrivacyRegulation",
    "ReportSchedule",
    # Data Classes
    "RawEvent",
    "ProcessedEvent",
    "MetricDefinition",
    "MetricValue",
    "TimeSeriesPoint",
    "TimeSeries",
    "FunnelStep",
    "FunnelResult",
    "CohortDefinition",
    "CohortResult",
    "AttributionTouchpoint",
    "AttributionResult",
    "Dashboard",
    "DashboardWidget",
    "Report",
    "AnomalyRule",
    "AnomalyAlert",
    "ExportJob",
    "PrivacyPolicy",
    "DataSubjectRequest",
    # Core Classes
    "PIIDetector",
    "EventIngestion",
    "MetricsEngine",
    "DashboardEngine",
    "AnomalyDetector",
    "ReportEngine",
    "ExportEngine",
    "PrivacyEngine",
    "AGUIAnalyticsHandler",
    "AnalyticsEngine",
]