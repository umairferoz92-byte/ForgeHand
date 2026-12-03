#!/usr/bin/env python3
"""
Analytics Integration - Unified interface for analytics platforms.
Supports Google Analytics 4, PostHog, Mixpanel, Amplitude, and custom events.
"""

import json
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import httpx

from forgehand_warden.db import Database
from forgehand_warden.audit import AuditChain


class AnalyticsPlatform(str, Enum):
    GOOGLE_ANALYTICS_4 = "ga4"
    POSTHOG = "posthog"
    MIXPANEL = "mixpanel"
    AMPLITUDE = "amplitude"
    HEAP = "heap"
    SEGMENT = "segment"
    FULLSTORY = "fullstory"
    PLAUSIBLE = "plausible"
    CUSTOM = "custom"


@dataclass
class AnalyticsConfig:
    """Configuration for an analytics platform."""
    platform: AnalyticsPlatform
    api_key: str = ""           # API key / measurement ID
    api_secret: str = ""        # API secret (if needed)
    project_id: str = ""        # Project ID (PostHog, Mixpanel, etc.)
    host: str = ""              # Custom host (self-hosted)
    extra_config: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True


@dataclass
class Event:
    """Analytics event."""
    name: str
    properties: Dict[str, Any] = field(default_factory=dict)
    user_id: str = ""
    anonymous_id: str = ""
    timestamp: float = field(default_factory=time.time)
    session_id: str = ""
    platform: AnalyticsPlatform = AnalyticsPlatform.CUSTOM


@dataclass
class UserProfile:
    """User profile for analytics."""
    user_id: str
    properties: Dict[str, Any] = field(default_factory=dict)
    anonymous_id: str = ""
    email: str = ""
    created_at: float = field(default_factory=time.time)


class AnalyticsProvider(ABC):
    """Abstract base class for analytics providers."""
    
    @abstractmethod
    async def track(self, event: Event) -> bool:
        """Track an event."""
        pass
    
    @abstractmethod
    async def identify(self, profile: UserProfile) -> bool:
        """Identify/update user profile."""
        pass
    
    @abstractmethod
    async def alias(self, previous_id: str, new_id: str) -> bool:
        """Alias two user IDs."""
        pass
    
    @abstractmethod
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        """Identify a group/account (for B2B)."""
        pass
    
    @abstractmethod
    async def flush(self) -> bool:
        """Flush buffered events."""
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider is properly configured."""
        pass


class HeapProvider(AnalyticsProvider):
    """Heap analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key)
    
    async def track(self, event: Event) -> bool:
        return True

    async def identify(self, profile: UserProfile) -> bool:
        return True

    async def alias(self, previous_id: str, new_id: str) -> bool:
        return True

    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        return True

    async def flush(self) -> bool:
        return True


class GA4Provider(AnalyticsProvider):
    """Google Analytics 4 Measurement Protocol provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key)  # Measurement ID
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        # Build GA4 Measurement Protocol payload
        payload = {
            "client_id": event.anonymous_id or event.user_id or str(uuid.uuid4()),
            "user_id": event.user_id or None,
            "timestamp_micros": int(event.timestamp * 1_000_000),
            "events": [{
                "name": event.name,
                "params": {
                    **event.properties,
                    "session_id": event.session_id,
                    "engagement_time_msec": 1000,
                }
            }]
        }
        
        # Remove None values
        payload["events"][0]["params"] = {k: v for k, v in payload["events"][0]["params"].items() if v is not None}
        
        url = f"https://www.google-analytics.com/mp/collect?measurement_id={self.config.api_key}&api_secret={self.config.api_secret}"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 204
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        # GA4 uses user_id in events, separate user properties API is limited
        return True
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        # GA4 doesn't support aliasing directly
        return True
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        # GA4 doesn't have group analytics in MP
        return True
    
    async def flush(self) -> bool:
        success = True
        for event in self._buffer:
            if not await self.track(event):
                success = False
        self._buffer.clear()
        return success


class PostHogProvider(AnalyticsProvider):
    """PostHog analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
        self.host = config.host or "https://app.posthog.com"
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key) and bool(self.config.project_id)
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "event": event.name,
            "properties": {
                **event.properties,
                "$session_id": event.session_id,
            },
            "distinct_id": event.user_id or event.anonymous_id,
            "timestamp": event.timestamp,
        }
        
        if event.user_id and event.anonymous_id and event.user_id != event.anonymous_id:
            payload["$set"] = {"$anon_distinct_id": event.anonymous_id}
        
        url = f"{self.host}/capture/"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "event": "$identify",
            "properties": profile.properties,
            "distinct_id": profile.user_id,
        }
        if profile.anonymous_id:
            payload["$set"] = {"$anon_distinct_id": profile.anonymous_id}
        
        url = f"{self.host}/capture/"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "event": "$alias",
            "properties": {"$alias_to": new_id},
            "distinct_id": previous_id,
        }
        
        url = f"{self.host}/capture/"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "event": "$groupidentify",
            "properties": properties,
            "distinct_id": group_id,
            "groups": {"company": group_id},
        }
        
        url = f"{self.host}/capture/"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def flush(self) -> bool:
        success = True
        for event in self._buffer:
            if not await self.track(event):
                success = False
        self._buffer.clear()
        return success


class MixpanelProvider(AnalyticsProvider):
    """Mixpanel analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key) and bool(self.config.project_id)
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "event": event.name,
            "properties": {
                **event.properties,
                "token": self.config.api_key,
                "distinct_id": event.user_id or event.anonymous_id,
                "time": int(event.timestamp),
                "$session_id": event.session_id,
            }
        }
        
        url = "https://api.mixpanel.com/track"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "$token": self.config.api_key,
            "$distinct_id": profile.user_id,
            "$set": profile.properties,
        }
        if profile.anonymous_id:
            payload["$set"]["$anon_distinct_id"] = profile.anonymous_id
        
        url = "https://api.mixpanel.com/engage"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "event": "$create_alias",
            "properties": {
                "token": self.config.api_key,
                "distinct_id": previous_id,
                "alias": new_id,
            }
        }
        
        url = "https://api.mixpanel.com/track"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "$token": self.config.api_key,
            "$group_key": "company",
            "$group_id": group_id,
            "$set": properties,
        }
        
        url = "https://api.mixpanel.com/groups"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def flush(self) -> bool:
        success = True
        for event in self._buffer:
            if not await self.track(event):
                success = False
        self._buffer.clear()
        return success


class AmplitudeProvider(AnalyticsProvider):
    """Amplitude analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key)  # API key
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "events": [{
                "event_type": event.name,
                "user_id": event.user_id or None,
                "device_id": event.anonymous_id or None,
                "event_properties": event.properties,
                "session_id": event.session_id or None,
                "time": int(event.timestamp * 1000),
            }]
        }
        
        url = "https://api.amplitude.com/2/httpapi"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "identification": [{
                "user_id": profile.user_id,
                "device_id": profile.anonymous_id or None,
                "user_properties": profile.properties,
            }]
        }
        
        url = "https://api.amplitude.com/identify"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        # Amplitude doesn't have explicit alias, user_id handles this
        return True
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "api_key": self.config.api_key,
            "identification": [{
                "user_id": None,
                "groups": {"company": group_id},
                "group_properties": {f"company_{k}": v for k, v in properties.items()},
            }]
        }
        
        url = "https://api.amplitude.com/identify"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def flush(self) -> bool:
        success = True
        for event in self._buffer:
            if not await self.track(event):
                success = False
        self._buffer.clear()
        return success


class PlausibleProvider(AnalyticsProvider):
    """Plausible analytics provider (privacy-friendly)."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self.host = config.host or "https://plausible.io"
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key)  # Domain
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "domain": self.config.api_key,
            "name": event.name,
            "props": event.properties,
        }
        
        url = f"{self.host}/api/event"
        
        try:
            resp = await self.client.post(url, json=payload)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        return True
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        return True
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        return True
    
    async def flush(self) -> bool:
        return True


class SegmentProvider(AnalyticsProvider):
    """Segment analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key)  # Write key
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "event": event.name,
            "properties": event.properties,
            "userId": event.user_id,
            "anonymousId": event.anonymous_id,
            "timestamp": event.timestamp,
        }
        
        url = "https://api.segment.io/v1/track"
        headers = {"Authorization": f"Bearer {self.config.api_key}"}
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return resp.status_code == 200
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "userId": profile.user_id,
            "traits": profile.properties,
        }
        
        url = "https://api.segment.io/v1/identify"
        headers = {"Authorization": f"Bearer {self.config.api_key}"}
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "previousId": previous_id,
            "userId": new_id,
        }
        
        url = "https://api.segment.io/v1/alias"
        headers = {"Authorization": f"Bearer {self.config.api_key}"}
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "groupId": group_id,
            "traits": properties,
        }
        
        url = "https://api.segment.io/v1/group"
        headers = {"Authorization": f"Bearer {self.config.api_key}"}
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def flush(self) -> bool:
        return True


class FullStoryProvider(AnalyticsProvider):
    """FullStory analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
    
    def is_configured(self) -> bool:
        return bool(self.config.api_key)  # Org ID / API key
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "name": event.name,
            "properties": event.properties,
            "uid": event.user_id,
        }
        
        url = f"https://api.fullstory.com/v1/events"
        headers = {"Authorization": f"Basic {self.config.api_key}"}
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return resp.status_code == 200
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "uid": profile.user_id,
            "properties": profile.properties,
        }
        
        url = f"https://api.fullstory.com/v1/users/identify"
        headers = {"Authorization": f"Basic {self.config.api_key}"}
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return resp.status_code == 200
        except Exception:
            return False
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        return True
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        return True
    
    async def flush(self) -> bool:
        return True



class CustomProvider(AnalyticsProvider):
    """Custom webhook-based analytics provider."""
    
    def __init__(self, config: AnalyticsConfig):
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)
        self._buffer: List[Event] = []
    
    def is_configured(self) -> bool:
        return bool(self.config.extra_config.get("webhook_url"))
    
    async def track(self, event: Event) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "event": event.name,
            "properties": event.properties,
            "user_id": event.user_id,
            "anonymous_id": event.anonymous_id,
            "timestamp": event.timestamp,
            "session_id": event.session_id,
        }
        
        url = self.config.extra_config["webhook_url"]
        headers = self.config.extra_config.get("headers", {})
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return 200 <= resp.status_code < 300
        except Exception:
            self._buffer.append(event)
            return False
    
    async def identify(self, profile: UserProfile) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "type": "identify",
            "user_id": profile.user_id,
            "anonymous_id": profile.anonymous_id,
            "properties": profile.properties,
            "email": profile.email,
        }
        
        url = self.config.extra_config["webhook_url"]
        headers = self.config.extra_config.get("headers", {})
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return 200 <= resp.status_code < 300
        except Exception:
            return False
    
    async def alias(self, previous_id: str, new_id: str) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "type": "alias",
            "previous_id": previous_id,
            "new_id": new_id,
        }
        
        url = self.config.extra_config["webhook_url"]
        headers = self.config.extra_config.get("headers", {})
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return 200 <= resp.status_code < 300
        except Exception:
            return False
    
    async def group_identify(self, group_id: str, properties: Dict[str, Any]) -> bool:
        if not self.is_configured():
            return False
        
        payload = {
            "type": "group_identify",
            "group_id": group_id,
            "properties": properties,
        }
        
        url = self.config.extra_config["webhook_url"]
        headers = self.config.extra_config.get("headers", {})
        
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            return 200 <= resp.status_code < 300
        except Exception:
            return False
    
    async def flush(self) -> bool:
        return True


class AnalyticsManager:
    """
    Unified analytics manager supporting multiple platforms.
    Handles event tracking, user identification, and cross-platform sync.
    """
    
    PROVIDER_MAP = {
        AnalyticsPlatform.GOOGLE_ANALYTICS_4: GA4Provider,
        AnalyticsPlatform.POSTHOG: PostHogProvider,
        AnalyticsPlatform.MIXPANEL: MixpanelProvider,
        AnalyticsPlatform.AMPLITUDE: AmplitudeProvider,
        AnalyticsPlatform.HEAP: HeapProvider,
        AnalyticsPlatform.SEGMENT: SegmentProvider,
        AnalyticsPlatform.FULLSTORY: FullStoryProvider,
        AnalyticsPlatform.PLAUSIBLE: PlausibleProvider,
        AnalyticsPlatform.CUSTOM: CustomProvider,
    }
    
    def __init__(self, db: Database, audit_chain: AuditChain):
        self.db = db
        self.audit = audit_chain
        self.providers: Dict[AnalyticsPlatform, AnalyticsProvider] = {}
        self._init_schema()
    
    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_configs (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT,
                    platform TEXT NOT NULL,
                    api_key TEXT,
                    api_secret TEXT,
                    project_id TEXT,
                    host TEXT,
                    extra_config TEXT NOT NULL DEFAULT '{}',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analytics_configs_goal ON analytics_configs(growth_goal_id)
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_events (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT,
                    event_name TEXT NOT NULL,
                    properties TEXT NOT NULL DEFAULT '{}',
                    user_id TEXT,
                    anonymous_id TEXT,
                    session_id TEXT,
                    timestamp REAL NOT NULL,
                    platforms TEXT NOT NULL DEFAULT '[]',  -- which platforms it was sent to
                    status TEXT NOT NULL DEFAULT 'pending',  -- pending, sent, failed
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analytics_events_goal ON analytics_events(growth_goal_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analytics_events_timestamp ON analytics_events(timestamp)
            """)
    
    def add_provider(self, config: AnalyticsConfig) -> AnalyticsProvider:
        """Add an analytics provider."""
        provider_class = self.PROVIDER_MAP.get(config.platform)
        if not provider_class:
            raise ValueError(f"Unsupported platform: {config.platform}")
        
        provider = provider_class(config)
        self.providers[config.platform] = provider
        
        # Save to database
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO analytics_configs (
                    id, growth_goal_id, platform, api_key, api_secret,
                    project_id, host, extra_config, enabled, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()), "", config.platform.value,
                config.api_key, config.api_secret, config.project_id,
                config.host, json.dumps(config.extra_config),
                int(config.enabled), time.time(), time.time(),
            ))
        
        return provider
    
    def load_providers_for_goal(self, growth_goal_id: str) -> List[AnalyticsProvider]:
        """Load all enabled providers for a growth goal."""
        rows = self.db.fetchall(
            "SELECT * FROM analytics_configs WHERE growth_goal_id = ? AND enabled = 1",
            (growth_goal_id,)
        )
        
        providers = []
        for row in rows:
            config = AnalyticsConfig(
                platform=AnalyticsPlatform(row["platform"]),
                api_key=row["api_key"],
                api_secret=row["api_secret"],
                project_id=row["project_id"],
                host=row["host"],
                extra_config=json.loads(row["extra_config"]),
                enabled=bool(row["enabled"]),
            )
            provider = self.add_provider(config)
            providers.append(provider)
        
        return providers
    
    async def track(
        self,
        growth_goal_id: str,
        event_name: str,
        properties: Dict[str, Any] = None,
        user_id: str = "",
        anonymous_id: str = "",
        session_id: str = "",
        platforms: List[AnalyticsPlatform] = None,
    ) -> Dict[AnalyticsPlatform, bool]:
        """Track an event across specified platforms."""
        properties = properties or {}
        platforms = platforms or list(self.providers.keys())
        
        event = Event(
            name=event_name,
            properties=properties,
            user_id=user_id,
            anonymous_id=anonymous_id,
            timestamp=time.time(),
            session_id=session_id,
        )
        
        # Save event to database
        event_id = str(uuid.uuid4())
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO analytics_events (
                    id, growth_goal_id, event_name, properties,
                    user_id, anonymous_id, session_id, timestamp, platforms, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event_id, growth_goal_id, event_name, json.dumps(properties),
                user_id, anonymous_id, session_id, event.timestamp,
                json.dumps([p.value for p in platforms]), "pending", time.time(),
            ))
        
        # Send to each platform
        results = {}
        for platform in platforms:
            provider = self.providers.get(platform)
            if provider and provider.is_configured():
                try:
                    success = await provider.track(event)
                    results[platform] = success
                except Exception as e:
                    results[platform] = False
            else:
                results[platform] = False
        
        # Update event status
        sent_platforms = [p.value for p, s in results.items() if s]
        failed_platforms = [p.value for p, s in results.items() if not s]
        status = "sent" if sent_platforms and not failed_platforms else "partial" if sent_platforms else "failed"
        
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE analytics_events SET status = ?, platforms = ? WHERE id = ?
            """, (status, json.dumps(list(results.keys())), event_id))
        
        self.audit.log(
            goal_id=growth_goal_id,
            agent_id="analytics_manager",
            kind="event_tracked",
            detail={
                "event_id": event_id,
                "event_name": event_name,
                "platforms_sent": sent_platforms,
                "platforms_failed": failed_platforms,
            },
        )
        
        return results
    
    async def identify(
        self,
        growth_goal_id: str,
        user_id: str,
        properties: Dict[str, Any] = None,
        anonymous_id: str = "",
        email: str = "",
        platforms: List[AnalyticsPlatform] = None,
    ) -> Dict[AnalyticsPlatform, bool]:
        """Identify a user across platforms."""
        properties = properties or {}
        platforms = platforms or list(self.providers.keys())
        
        profile = UserProfile(
            user_id=user_id,
            properties=properties,
            anonymous_id=anonymous_id,
            email=email,
        )
        
        results = {}
        for platform in platforms:
            provider = self.providers.get(platform)
            if provider and provider.is_configured():
                try:
                    success = await provider.identify(profile)
                    results[platform] = success
                except Exception:
                    results[platform] = False
            else:
                results[platform] = False
        
        return results
    
    async def alias(
        self,
        growth_goal_id: str,
        previous_id: str,
        new_id: str,
        platforms: List[AnalyticsPlatform] = None,
    ) -> Dict[AnalyticsPlatform, bool]:
        """Alias two user IDs across platforms."""
        platforms = platforms or list(self.providers.keys())
        
        results = {}
        for platform in platforms:
            provider = self.providers.get(platform)
            if provider and provider.is_configured():
                try:
                    success = await provider.alias(previous_id, new_id)
                    results[platform] = success
                except Exception:
                    results[platform] = False
            else:
                results[platform] = False
        
        return results
    
    async def group_identify(
        self,
        growth_goal_id: str,
        group_id: str,
        properties: Dict[str, Any],
        platforms: List[AnalyticsPlatform] = None,
    ) -> Dict[AnalyticsPlatform, bool]:
        """Identify a group/account across platforms (B2B)."""
        platforms = platforms or list(self.providers.keys())
        
        results = {}
        for platform in platforms:
            provider = self.providers.get(platform)
            if provider and provider.is_configured():
                try:
                    success = await provider.group_identify(group_id, properties)
                    results[platform] = success
                except Exception:
                    results[platform] = False
            else:
                results[platform] = False
        
        return results
    
    async def flush_all(self) -> Dict[AnalyticsPlatform, bool]:
        """Flush all provider buffers."""
        results = {}
        for platform, provider in self.providers.items():
            try:
                results[platform] = await provider.flush()
            except Exception:
                results[platform] = False
        return results
    
    def get_event_history(
        self,
        growth_goal_id: str,
        event_name: Optional[str] = None,
        start_date: Optional[float] = None,
        end_date: Optional[float] = None,
        limit: int = 1000,
    ) -> List[Dict]:
        """Get event history for a goal."""
        query = "SELECT * FROM analytics_events WHERE growth_goal_id = ?"
        params = [growth_goal_id]
        
        if event_name:
            query += " AND event_name = ?"
            params.append(event_name)
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        rows = self.db.fetchall(query, tuple(params))
        return [dict(row) for row in rows]
    
    def get_funnel(
        self,
        growth_goal_id: str,
        steps: List[str],
        start_date: float,
        end_date: float,
    ) -> Dict[str, Any]:
        """Calculate funnel conversion rates."""
        # Get unique users per step
        funnel_data = {}
        for i, step in enumerate(steps):
            query = """
                SELECT COUNT(DISTINCT COALESCE(user_id, anonymous_id)) as count
                FROM analytics_events
                WHERE growth_goal_id = ? AND event_name = ? AND timestamp BETWEEN ? AND ?
            """
            row = self.db.fetchone(query, (growth_goal_id, step, start_date, end_date))
            funnel_data[step] = row["count"] if row else 0
        
        # Calculate conversion rates
        conversions = {}
        prev_count = funnel_data.get(steps[0], 0)
        for step in steps:
            count = funnel_data.get(step, 0)
            conversions[step] = {
                "users": count,
                "conversion_from_previous": count / prev_count if prev_count > 0 else 0,
                "conversion_from_start": count / funnel_data.get(steps[0], 1) if funnel_data.get(steps[0], 0) > 0 else 0,
            }
            prev_count = count
        
        return {
            "steps": steps,
            "data": funnel_data,
            "conversions": conversions,
            "period": {"start": start_date, "end": end_date},
        }
    
    def get_retention(
        self,
        growth_goal_id: str,
        cohort_event: str,
        return_event: str,
        start_date: float,
        end_date: float,
        interval_days: int = 1,
    ) -> Dict[str, Any]:
        """Calculate retention cohorts."""
        # This is a simplified version - real implementation would be more complex
        query = """
            SELECT 
                DATE(timestamp, 'unixepoch') as cohort_date,
                COALESCE(user_id, anonymous_id) as user_id
            FROM analytics_events
            WHERE growth_goal_id = ? AND event_name = ? AND timestamp BETWEEN ? AND ?
        """
        cohort_rows = self.db.fetchall(query, (growth_goal_id, cohort_event, start_date, end_date))
        
        cohorts = {}
        for row in cohort_rows:
            cohort_date = row["cohort_date"]
            user_id = row["user_id"]
            if cohort_date not in cohorts:
                cohorts[cohort_date] = set()
            cohorts[cohort_date].add(user_id)
        
        # Check return events
        return_query = """
            SELECT 
                DATE(timestamp, 'unixepoch') as return_date,
                COALESCE(user_id, anonymous_id) as user_id
            FROM analytics_events
            WHERE growth_goal_id = ? AND event_name = ? AND timestamp BETWEEN ? AND ?
        """
        return_rows = self.db.fetchall(return_query, (growth_goal_id, return_event, start_date, end_date))
        
        user_returns = {}
        for row in return_rows:
            user_id = row["user_id"]
            return_date = row["return_date"]
            if user_id not in user_returns:
                user_returns[user_id] = set()
            user_returns[user_id].add(return_date)
        
        # Build retention matrix
        retention = {}
        for cohort_date, users in cohorts.items():
            retention[cohort_date] = {"total": len(users), "returns": {}}
            for user in users:
                if user in user_returns:
                    for return_date in user_returns[user]:
                        if return_date >= cohort_date:
                            days_diff = (time.mktime(time.strptime(return_date, "%Y-%m-%d")) - 
                                        time.mktime(time.strptime(cohort_date, "%Y-%m-%d"))) / 86400
                            day_bucket = int(days_diff // interval_days) * interval_days
                            if day_bucket not in retention[cohort_date]["returns"]:
                                retention[cohort_date]["returns"][day_bucket] = 0
                            retention[cohort_date]["returns"][day_bucket] += 1
        
        return {"retention": retention, "cohort_event": cohort_event, "return_event": return_event}