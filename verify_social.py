
import sys
import os

# Add paths
sys.path.append("/home/coder/forgehand/forgehand-growth/src")
sys.path.append("/home/coder/forgehand/forgehand-warden/src")

from forgehand_growth.social_accounts import SocialAccountManager, SocialPlatform, AccountCredentials, AccountStatus
from forgehand_warden.db import get_database
from forgehand_warden.audit import AuditChain

def test_manager():
    db = get_database("/home/coder/forgehand/forgehand-growth/growth.db")
    audit = AuditChain(db)
    manager = SocialAccountManager(db, audit)
    
    # Check listing
    accounts = manager.list_accounts()
    print(f"Initial account count: {len(accounts)}")
    
    # Try adding a test account
    goal_id = "test-goal-123"
    # Ensure goal exists in goals table (FK target for audit)
    import time
    now = time.time()
    db.execute("INSERT OR IGNORE INTO goals (id, text, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?)", 
               (goal_id, "Test Goal", "ready", now, now))
    
    creds = AccountCredentials(SocialPlatform.TWITTER, "tw-123", access_token="secret")
    acc = manager.add_account(
        growth_goal_id=goal_id,
        platform=SocialPlatform.TWITTER,
        account_id="tw-123",
        credentials=creds,
        username="testuser",
        display_name="Test User"
    )
    print(f"Added account: {acc.id}")
    
    # Verify retrieval
    retrieved = manager.get_account(acc.id)
    assert retrieved.username == "testuser"
    print(f"Retrieved account: {retrieved.username}")
    
    # Test update status
    manager.update_account_status(acc.id, AccountStatus.INACTIVE)
    updated = manager.get_account(acc.id)
    assert updated.status == AccountStatus.INACTIVE
    print("Status updated successfully")

if __name__ == "__main__":
    try:
        test_manager()
        print("Verification SUCCESSFUL")
    except Exception as e:
        print(f"Verification FAILED: {e}")
        import traceback
        traceback.print_exc()
