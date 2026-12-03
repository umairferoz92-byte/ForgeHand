#!/usr/bin/env python3
"""
Social Account Manager - Manages multi-platform social media accounts.
Supports Meta (Facebook/Instagram), Twitter/X, LinkedIn, TikTok, YouTube, etc.
"""

import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from cryptography.fernet import Fernet

from forgehand_warden.db import Database
from forgehand_warden.audit import AuditChain


class SocialPlatform(str, Enum):
    """Supported social media platforms."""
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    THREADS = "threads"
    TWITTER = "twitter"
    X = "x"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    REDDIT = "reddit"
    DISCORD = "discord"
    TELEGRAM = "telegram"
    WHATSAPP_BUSINESS = "whatsapp_business"
    SNAPCHAT = "snapchat"
    PINTEREST = "pinterest"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    EXPIRED = "expired"
    REVOKED = "revoked"
    ERROR = "error"
    PENDING_VERIFICATION = "pending_verification"


@dataclass
class AccountCredentials:
    """Encrypted credentials for a social account."""
    platform: SocialPlatform
    account_id: str
    access_token: str = ""
    refresh_token: str = ""
    token_expires_at: Optional[float] = None
    api_key: str = ""
    api_secret: str = ""
    client_id: str = ""
    client_secret: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "platform": self.platform.value,
            "account_id": self.account_id,
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_expires_at": self.token_expires_at,
            "api_key": self.api_key,
            "api_secret": self.api_secret,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccountCredentials":
        return cls(
            platform=SocialPlatform(data["platform"]),
            account_id=data["account_id"],
            access_token=data.get("access_token", ""),
            refresh_token=data.get("refresh_token", ""),
            token_expires_at=data.get("token_expires_at"),
            api_key=data.get("api_key", ""),
            api_secret=data.get("api_secret", ""),
            client_id=data.get("client_id", ""),
            client_secret=data.get("client_secret", ""),
            extra=data.get("extra", {}),
        )


@dataclass
class SocialAccount:
    """Social media account representation."""
    id: str
    growth_goal_id: str
    platform: SocialPlatform
    account_id: str
    username: Optional[str] = None
    display_name: Optional[str] = None
    credentials_encrypted: str = ""
    permissions: List[str] = field(default_factory=list)
    status: AccountStatus = AccountStatus.ACTIVE
    follower_count: int = 0
    following_count: int = 0
    engagement_rate: float = 0.0
    last_sync_at: Optional[float] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "growth_goal_id": self.growth_goal_id,
            "platform": self.platform.value,
            "account_id": self.account_id,
            "username": self.username,
            "display_name": self.display_name,
            "permissions": self.permissions,
            "status": self.status.value,
            "follower_count": self.follower_count,
            "following_count": self.following_count,
            "engagement_rate": self.engagement_rate,
            "last_sync_at": self.last_sync_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class SocialAccountManager:
    """
    Manages social media accounts across multiple platforms.
    Handles OAuth flows, token refresh, permissions, and platform-specific APIs.
    """

    PLATFORM_CONFIGS = {
        SocialPlatform.FACEBOOK: {
            "oauth_url": "https://www.facebook.com/v18.0/dialog/oauth",
            "token_url": "https://graph.facebook.com/v18.0/oauth/access_token",
            "api_base": "https://graph.facebook.com/v18.0",
            "scopes": ["pages_manage_posts", "pages_read_engagement", "instagram_basic", "instagram_manage_comments"],
            "business_scopes": ["business_management", "ads_management", "ads_read"],
        },
        SocialPlatform.INSTAGRAM: {
            "oauth_url": "https://api.instagram.com/oauth/authorize",
            "token_url": "https://api.instagram.com/oauth/access_token",
            "api_base": "https://graph.facebook.com/v18.0",
            "scopes": ["instagram_basic", "instagram_manage_comments", "instagram_manage_insights"],
        },
        SocialPlatform.THREADS: {
            "oauth_url": "https://threads.net/oauth/authorize",
            "token_url": "https://graph.threads.net/oauth/access_token",
            "api_base": "https://graph.threads.net/v1.0",
            "scopes": ["threads_basic", "threads_content_publish"],
        },
        SocialPlatform.TWITTER: {
            "oauth_url": "https://twitter.com/i/oauth2/authorize",
            "token_url": "https://api.twitter.com/2/oauth2/token",
            "api_base": "https://api.twitter.com/2",
            "scopes": ["tweet.read", "tweet.write", "users.read", "offline.access"],
        },
        SocialPlatform.X: {
            "oauth_url": "https://x.com/i/oauth2/authorize",
            "token_url": "https://api.x.com/2/oauth2/token",
            "api_base": "https://api.x.com/2",
            "scopes": ["tweet.read", "tweet.write", "users.read", "offline.access"],
        },
        SocialPlatform.LINKEDIN: {
            "oauth_url": "https://www.linkedin.com/oauth/v2/authorization",
            "token_url": "https://www.linkedin.com/oauth/v2/accessToken",
            "api_base": "https://api.linkedin.com/v2",
            "scopes": ["r_liteprofile", "r_emailaddress", "w_member_social", "rw_organization_admin"],
        },
        SocialPlatform.TIKTOK: {
            "oauth_url": "https://www.tiktok.com/v2/auth/authorize/",
            "token_url": "https://open.tiktokapis.com/v2/oauth/token/",
            "api_base": "https://open.tiktokapis.com/v2",
            "scopes": ["user.info.basic", "video.list", "video.upload"],
        },
        SocialPlatform.YOUTUBE: {
            "oauth_url": "https://accounts.google.com/o/oauth2/v2/auth",
            "token_url": "https://oauth2.googleapis.com/token",
            "api_base": "https://www.googleapis.com/youtube/v3",
            "scopes": ["https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.force-ssl"],
        },
        SocialPlatform.REDDIT: {
            "oauth_url": "https://www.reddit.com/api/v1/authorize",
            "token_url": "https://www.reddit.com/api/v1/access_token",
            "api_base": "https://oauth.reddit.com",
            "scopes": ["identity", "read", "submit", "privatemessages", "history"],
        },
        SocialPlatform.DISCORD: {
            "oauth_url": "https://discord.com/oauth2/authorize",
            "token_url": "https://discord.com/api/oauth2/token",
            "api_base": "https://discord.com/api/v10",
            "scopes": ["identify", "guilds", "bot", "applications.commands"],
        },
        SocialPlatform.TELEGRAM: {
            "oauth_url": "https://oauth.telegram.org/auth",
            "token_url": "https://api.telegram.org/bot",
            "api_base": "https://api.telegram.org/bot",
            "scopes": ["bot"],
        },
        SocialPlatform.WHATSAPP_BUSINESS: {
            "oauth_url": "https://www.facebook.com/v18.0/dialog/oauth",
            "token_url": "https://graph.facebook.com/v18.0/oauth/access_token",
            "api_base": "https://graph.facebook.com/v18.0",
            "scopes": ["whatsapp_business_management", "whatsapp_business_messaging"],
            "business_scopes": ["business_management"],
        },
        SocialPlatform.SNAPCHAT: {
            "oauth_url": "https://accounts.snapchat.com/login/oauth2/authorize",
            "token_url": "https://accounts.snapchat.com/login/oauth2/access_token",
            "api_base": "https://api.snapchat.com/v1",
            "scopes": ["snapchat_marketing_api"],
        },
        SocialPlatform.PINTEREST: {
            "oauth_url": "https://www.pinterest.com/oauth/",
            "token_url": "https://api.pinterest.com/v5/oauth/token",
            "api_base": "https://api.pinterest.com/v5",
            "scopes": ["user_accounts:read", "pins:read", "pins:write", "boards:read", "boards:write"],
        },
    }

    def __init__(self, db: Database, audit_chain: AuditChain, encryption_key: Optional[bytes] = None):
        self.db = db
        self.audit = audit_chain
        self._cipher = Fernet(encryption_key) if encryption_key else Fernet(Fernet.generate_key())

    def _encrypt_credentials(self, creds: AccountCredentials) -> str:
        """Encrypt credentials for storage."""
        data = json.dumps(creds.to_dict()).encode()
        return self._cipher.encrypt(data).decode()

    def _decrypt_credentials(self, encrypted: str) -> AccountCredentials:
        """Decrypt credentials from storage."""
        data = self._cipher.decrypt(encrypted.encode())
        return AccountCredentials.from_dict(json.loads(data))

    def add_account(
        self,
        growth_goal_id: str,
        platform: SocialPlatform,
        account_id: str,
        credentials: AccountCredentials,
        username: Optional[str] = None,
        display_name: Optional[str] = None,
        permissions: List[str] = None,
    ) -> SocialAccount:
        """Add a new social account."""
        account = SocialAccount(
            id=str(uuid.uuid4()),
            growth_goal_id=growth_goal_id,
            platform=platform,
            account_id=account_id,
            username=username,
            display_name=display_name,
            credentials_encrypted=self._encrypt_credentials(credentials),
            permissions=permissions or [],
            status=AccountStatus.ACTIVE,
        )

        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO social_accounts (
                    id, growth_goal_id, platform, account_id, username, display_name,
                    credentials_encrypted, permissions, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                account.id, account.growth_goal_id, account.platform.value, account.account_id,
                account.username, account.display_name, account.credentials_encrypted,
                json.dumps(account.permissions), account.status.value,
                account.created_at, account.updated_at,
            ))

        self.audit.append(
            goal_id=growth_goal_id,
            agent_id="social_account_manager",
            kind="account_added",
            detail={"account_id": account.id, "platform": platform.value, "account_id": account_id},
        )
        return account

    def get_account(self, account_id: str) -> Optional[SocialAccount]:
        """Get a social account by ID."""
        row = self.db.fetchone("SELECT * FROM social_accounts WHERE id = ?", (account_id,))
        if not row:
            return None
        return self._row_to_account(row)

    def list_accounts(
        self,
        growth_goal_id: Optional[str] = None,
        platform: Optional[SocialPlatform] = None,
        status: Optional[AccountStatus] = None,
    ) -> List[SocialAccount]:
        """List social accounts with optional filters."""
        query = "SELECT * FROM social_accounts WHERE 1=1"
        params = []
        if growth_goal_id:
            query += " AND growth_goal_id = ?"
            params.append(growth_goal_id)
        if platform:
            query += " AND platform = ?"
            params.append(platform.value)
        if status:
            query += " AND status = ?"
            params.append(status.value)
        query += " ORDER BY created_at DESC"

        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_account(row) for row in rows]

    def update_account_status(self, account_id: str, status: AccountStatus) -> SocialAccount:
        """Update account status."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        account.status = status
        account.updated_at = time.time()

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE social_accounts SET status = ?, updated_at = ? WHERE id = ?
            """, (status.value, account.updated_at, account_id))

        return account

    def update_account_metrics(
        self,
        account_id: str,
        follower_count: Optional[int] = None,
        following_count: Optional[int] = None,
        engagement_rate: Optional[float] = None,
    ) -> SocialAccount:
        """Update account metrics (followers, engagement, etc.)."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        if follower_count is not None:
            account.follower_count = follower_count
        if following_count is not None:
            account.following_count = following_count
        if engagement_rate is not None:
            account.engagement_rate = engagement_rate

        account.last_sync_at = time.time()
        account.updated_at = time.time()

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE social_accounts SET
                    follower_count = ?, following_count = ?, engagement_rate = ?,
                    last_sync_at = ?, updated_at = ? WHERE id = ?
            """, (
                account.follower_count, account.following_count, account.engagement_rate,
                account.last_sync_at, account.updated_at, account_id,
            ))

        return account

    def update_account(
        self,
        account_id: str,
        username: Optional[str] = None,
        display_name: Optional[str] = None,
    ) -> SocialAccount:
        """Update account display details."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        if username is not None:
            account.username = username
        if display_name is not None:
            account.display_name = display_name

        account.updated_at = time.time()

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE social_accounts SET username = ?, display_name = ?, updated_at = ? WHERE id = ?
            """, (account.username, account.display_name, account.updated_at, account_id))

        self.audit.append(
            goal_id=account.growth_goal_id,
            agent_id="social_account_manager",
            kind="account_updated",
            detail={"account_id": account.id, "fields": ["username", "display_name"]},
        )
        return account

    def update_account_credentials(self, account_id: str, credentials: AccountCredentials) -> SocialAccount:
        """Update account credentials (re-encrypts and stores)."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        account.credentials_encrypted = self._encrypt_credentials(credentials)
        account.updated_at = time.time()

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE social_accounts SET credentials_encrypted = ?, updated_at = ? WHERE id = ?
            """, (account.credentials_encrypted, account.updated_at, account_id))

        self.audit.append(
            goal_id=account.growth_goal_id,
            agent_id="social_account_manager",
            kind="account_credentials_updated",
            detail={"account_id": account.id},
        )
        return account

    def update_account_permissions(self, account_id: str, permissions: List[str]) -> SocialAccount:
        """Update account permissions."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        account.permissions = permissions
        account.updated_at = time.time()

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE social_accounts SET permissions = ?, updated_at = ? WHERE id = ?
            """, (json.dumps(account.permissions), account.updated_at, account_id))

        self.audit.append(
            goal_id=account.growth_goal_id,
            agent_id="social_account_manager",
            kind="account_permissions_updated",
            detail={"account_id": account.id, "permissions": permissions},
        )
        return account

    def delete_account(self, account_id: str) -> bool:
        """Delete a social account."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        growth_goal_id = account.growth_goal_id

        with self.db.transaction() as conn:
            conn.execute("DELETE FROM social_accounts WHERE id = ?", (account_id,))

        self.audit.append(
            goal_id=growth_goal_id,
            agent_id="social_account_manager",
            kind="account_deleted",
            detail={"account_id": account_id, "platform": account.platform.value},
        )
        return True

    def get_credentials(self, account_id: str) -> AccountCredentials:
        """Get decrypted credentials for an account."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")
        return self._decrypt_credentials(account.credentials_encrypted)

    def refresh_token(self, account_id: str) -> AccountCredentials:
        """Refresh OAuth access token for an account."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        creds = self.get_credentials(account_id)
        config = self.PLATFORM_CONFIGS.get(account.platform)

        if not config or not creds.refresh_token:
            raise ValueError(f"Token refresh not supported for {account.platform.value}")

        # Platform-specific token refresh logic would go here
        # This is a placeholder - implement per platform
        if account.platform == SocialPlatform.TWITTER:
            return self._refresh_twitter_token(creds)
        elif account.platform == SocialPlatform.LINKEDIN:
            return self._refresh_linkedin_token(creds)

        raise NotImplementedError(f"Token refresh not implemented for {account.platform.value}")

    def _refresh_twitter_token(self, creds: AccountCredentials) -> AccountCredentials:
        """Refresh Twitter/X OAuth 2.0 token."""
        # Implement Twitter token refresh
        pass

    def _refresh_linkedin_token(self, creds: AccountCredentials) -> AccountCredentials:
        """Refresh LinkedIn OAuth 2.0 token."""
        # Implement LinkedIn token refresh
        pass

    def get_oauth_url(self, platform: SocialPlatform, redirect_uri: str, state: str, scopes: List[str] = None) -> str:
        """Generate OAuth authorization URL for a platform."""
        config = self.PLATFORM_CONFIGS.get(platform)
        if not config:
            raise ValueError(f"Platform {platform.value} not supported")

        from urllib.parse import urlencode
        params = {
            "client_id": "YOUR_CLIENT_ID",  # Would come from config
            "redirect_uri": redirect_uri,
            "scope": " ".join(scopes or config["scopes"]),
            "response_type": "code",
            "state": state,
        }
        return f"{config['oauth_url']}?{urlencode(params)}"

    def exchange_code_for_token(self, platform: SocialPlatform, code: str, redirect_uri: str) -> AccountCredentials:
        """Exchange OAuth authorization code for access token."""
        config = self.PLATFORM_CONFIGS.get(platform)
        if not config:
            raise ValueError(f"Platform {platform.value} not supported")

        # Platform-specific token exchange would go here
        # This is a placeholder
        raise NotImplementedError(f"Token exchange not implemented for {platform.value}")

    def sync_account_metrics(self, account_id: str) -> SocialAccount:
        """Sync latest metrics from platform API."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        creds = self.get_credentials(account_id)

        # Platform-specific metric fetching would go here
        # This is a placeholder - implement per platform
        if account.platform == SocialPlatform.TWITTER:
            return self._sync_twitter_metrics(account, creds)
        elif account.platform == SocialPlatform.LINKEDIN:
            return self._sync_linkedin_metrics(account, creds)

        return account

    def _sync_twitter_metrics(self, account: SocialAccount, creds: AccountCredentials) -> SocialAccount:
        """Sync metrics from Twitter API v2."""
        # Implement Twitter API v2 calls
        # GET /2/users/{id}?public_metrics=true
        pass

    def _sync_linkedin_metrics(self, account: SocialAccount, creds: AccountCredentials) -> SocialAccount:
        """Sync metrics from LinkedIn API."""
        # Implement LinkedIn API calls
        pass

    def post_content(
        self,
        account_id: str,
        content: str,
        media_urls: List[str] = None,
        link: str = None,
        scheduled_at: Optional[float] = None,
    ) -> Dict:
        """Post content to a social account."""
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        creds = self.get_credentials(account_id)

        # Platform-specific posting would go here
        if account.platform == SocialPlatform.TWITTER:
            return self._post_to_twitter(account, creds, content, media_urls, link, scheduled_at)
        elif account.platform == SocialPlatform.LINKEDIN:
            return self._post_to_linkedin(account, creds, content, media_urls, link, scheduled_at)

        raise NotImplementedError(f"Posting not implemented for {account.platform.value}")

    def _post_to_twitter(self, account, creds, content, media_urls, link, scheduled_at):
        """Post to Twitter/X via API v2."""
        pass

    def _post_to_linkedin(self, account, creds, content, media_urls, link, scheduled_at):
        """Post to LinkedIn via API."""
        pass

    def _row_to_account(self, row) -> SocialAccount:
        return SocialAccount(
            id=row["id"],
            growth_goal_id=row["growth_goal_id"],
            platform=SocialPlatform(row["platform"]),
            account_id=row["account_id"],
            username=row["username"],
            display_name=row["display_name"],
            credentials_encrypted=row["credentials_encrypted"],
            permissions=json.loads(row["permissions"]),
            status=AccountStatus(row["status"]),
            follower_count=row["follower_count"],
            following_count=row["following_count"],
            engagement_rate=row["engagement_rate"],
            last_sync_at=row["last_sync_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )