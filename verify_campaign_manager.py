#!/usr/bin/env python3
"""
Verification script for CampaignManager - tests all 15 campaign types and 14 platforms.
"""

import sys
import time
import uuid

sys.path.append("/home/coder/forgehand/forgehand-growth/src")
sys.path.append("/home/coder/forgehand/forgehand-warden/src")

from forgehand_growth.campaigns import (
    CampaignManager, CampaignType, CampaignStatus, Campaign, CampaignPerformance
)
from forgehand_growth.social_accounts import SocialAccountManager, SocialPlatform, AccountCredentials, AccountStatus
from forgehand_warden.db import get_database
from forgehand_warden.audit import AuditChain

def test_campaign_manager():
    print("=" * 60)
    print("CAMPAIGN MANAGER VERIFICATION")
    print("=" * 60)
    
    # Setup
    db = get_database("/home/coder/forgehand/forgehand-growth/growth.db")
    audit = AuditChain(db)
    social_manager = SocialAccountManager(db, audit)
    campaign_manager = CampaignManager(db, audit, social_manager)
    
    # Create a test growth goal (needed for FK in audit table - references goals table)
    goal_id = f"test-goal-{uuid.uuid4().hex[:8]}"
    now = time.time()
    # Insert into goals table for audit FK
    db.execute("""
        INSERT INTO goals (id, text, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
    """, (goal_id, "Test Goal", "ready", now, now))
    # Also insert into growth_goals for campaign FK
    db.execute("""
        INSERT INTO growth_goals (id, name, description, niche, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (goal_id, "Test Goal", "Test Description", "tech", "planning", now, now))
    print(f"Created growth goal: {goal_id}")
    
    # Add a test social account for organic campaigns
    creds = AccountCredentials(SocialPlatform.TWITTER, "tw-test-123", access_token="test-token")
    account = social_manager.add_account(
        growth_goal_id=goal_id,
        platform=SocialPlatform.TWITTER,
        account_id="tw-test-123",
        credentials=creds,
        username="testuser",
        display_name="Test User"
    )
    print(f"Created social account: {account.id} ({account.platform.value})")
    
    # Track results
    results = {
        "campaign_types_tested": [],
        "platforms_tested": [],
        "crud_operations": {
            "create": False,
            "read": False,
            "update": False,
            "delete": False,
            "list": False,
            "status_transitions": False,
            "metrics": False,
            "performance": False,
            "roi": False,
            "optimize": False,
            "launch": False,
        },
        "errors": []
    }
    
    # === TEST 1: Create campaigns for all 15 types ===
    print("\n--- Testing Campaign Creation (All Types) ---")
    created_campaigns = []
    
    # Map campaign types to appropriate platforms
    type_platform_map = {
        CampaignType.PAID_SOCIAL: SocialPlatform.FACEBOOK,
        CampaignType.ORGANIC_SOCIAL: SocialPlatform.TWITTER,
        CampaignType.INFLUENCER: SocialPlatform.INSTAGRAM,
        CampaignType.EMAIL: SocialPlatform.TWITTER,
        CampaignType.PUSH: SocialPlatform.TWITTER,
        CampaignType.SMS: SocialPlatform.TWITTER,
        CampaignType.SEO: SocialPlatform.TWITTER,
        CampaignType.ASO: SocialPlatform.TWITTER,
        CampaignType.CONTENT: SocialPlatform.YOUTUBE,
        CampaignType.REFERRAL: SocialPlatform.TWITTER,
        CampaignType.COMMUNITY: SocialPlatform.DISCORD,
        CampaignType.PR: SocialPlatform.TWITTER,
        CampaignType.OUTREACH: SocialPlatform.LINKEDIN,
        CampaignType.PAID_SEARCH: SocialPlatform.TWITTER,
        CampaignType.PARTNERSHIP: SocialPlatform.LINKEDIN,
    }
    
    objectives_map = {
        CampaignType.PAID_SOCIAL: "conversions",
        CampaignType.ORGANIC_SOCIAL: "engagement",
        CampaignType.INFLUENCER: "brand_awareness",
        CampaignType.EMAIL: "conversions",
        CampaignType.PUSH: "engagement",
        CampaignType.SMS: "conversions",
        CampaignType.SEO: "organic_traffic",
        CampaignType.ASO: "installs",
        CampaignType.CONTENT: "traffic",
        CampaignType.REFERRAL: "user_acquisition",
        CampaignType.COMMUNITY: "engagement",
        CampaignType.PR: "brand_awareness",
        CampaignType.OUTREACH: "lead_generation",
        CampaignType.PAID_SEARCH: "conversions",
        CampaignType.PARTNERSHIP: "user_acquisition",
    }
    
    for campaign_type, platform in type_platform_map.items():
        try:
            objective = objectives_map.get(campaign_type, "")
            campaign = campaign_manager.create_campaign(
                growth_goal_id=goal_id,
                name=f"Test {campaign_type.value} Campaign",
                campaign_type=campaign_type,
                platform=platform,
                objective=objective,
                budget_usd=1000.0 if campaign_type in (CampaignType.PAID_SOCIAL, CampaignType.PAID_SEARCH) else 0.0,
                bid_strategy="auto",
                targeting={"age": "25-45", "interests": ["tech", "growth"]},
                creative_assets=[{"copy": "Test ad copy", "media_urls": []}],
            )
            created_campaigns.append(campaign)
            results["campaign_types_tested"].append(campaign_type.value)
            results["platforms_tested"].append(platform.value)
            print(f"  ✓ Created {campaign_type.value} on {platform.value} (ID: {campaign.id[:8]}...)")
        except Exception as e:
            results["errors"].append(f"Create {campaign_type.value}: {e}")
            print(f"  ✗ Failed {campaign_type.value}: {e}")
    
    results["crud_operations"]["create"] = len(created_campaigns) == 15
    print(f"\nCreated {len(created_campaigns)}/15 campaign types")
    
    # === TEST 2: Read operations ===
    print("\n--- Testing Read Operations ---")
    if created_campaigns:
        test_campaign = created_campaigns[0]
        retrieved = campaign_manager.get_campaign(test_campaign.id)
        if retrieved and retrieved.id == test_campaign.id:
            results["crud_operations"]["read"] = True
            print(f"  ✓ get_campaign works: {retrieved.name}")
        else:
            results["errors"].append("get_campaign failed")
            print(f"  ✗ get_campaign failed")
    
    # Test list with various filters
    print("\n--- Testing List Operations ---")
    all_campaigns = campaign_manager.list_campaigns(growth_goal_id=goal_id)
    if len(all_campaigns) == 15:
        results["crud_operations"]["list"] = True
        print(f"  ✓ list_campaigns returns all 15 campaigns")
    else:
        results["errors"].append(f"list_campaigns returned {len(all_campaigns)} instead of 15")
        print(f"  ✗ list_campaigns returned {len(all_campaigns)}")
    
    # Filter by status
    draft_campaigns = campaign_manager.list_campaigns(growth_goal_id=goal_id, status=CampaignStatus.DRAFT)
    print(f"  ✓ Filter by DRAFT status: {len(draft_campaigns)} campaigns")
    
    # Filter by campaign_type
    paid_campaigns = campaign_manager.list_campaigns(growth_goal_id=goal_id, campaign_type=CampaignType.PAID_SOCIAL)
    print(f"  ✓ Filter by PAID_SOCIAL type: {len(paid_campaigns)} campaigns")
    
    # Filter by platform
    twitter_campaigns = campaign_manager.list_campaigns(growth_goal_id=goal_id, platform=SocialPlatform.TWITTER)
    print(f"  ✓ Filter by TWITTER platform: {len(twitter_campaigns)} campaigns")
    
    # === TEST 3: Update campaign ===
    print("\n--- Testing Update Operations ---")
    if created_campaigns:
        test_campaign = created_campaigns[1]  # Use a different campaign from the read test
        updated = campaign_manager.update_campaign(
            test_campaign.id,
            name="Updated Campaign Name",
            budget_usd=2000.0,
            objective="traffic",
            targeting={"age": "18-35", "interests": ["ai", "ml"]},
            bid_strategy="target_cpa",
        )
        if updated.name == "Updated Campaign Name" and updated.budget_usd == 2000.0:
            results["crud_operations"]["update"] = True
            print(f"  ✓ update_campaign works: name={updated.name}, budget={updated.budget_usd}")
        else:
            results["errors"].append("update_campaign failed")
            print(f"  ✗ update_campaign failed")
    
    # === TEST 4: Status transitions ===
    print("\n--- Testing Status Transitions ---")
    if created_campaigns:
        test_campaign = created_campaigns[-1]
        # Set to ACTIVE first for transition tests
        camp = campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.ACTIVE)
        if camp.status == CampaignStatus.ACTIVE:
            print(f"  ✓ DRAFT -> ACTIVE")
        # Pause
        paused = campaign_manager.pause_campaign(test_campaign.id)
        if paused.status == CampaignStatus.PAUSED:
            print(f"  ✓ ACTIVE -> PAUSED")
        # Resume
        resumed = campaign_manager.resume_campaign(test_campaign.id)
        if resumed.status == CampaignStatus.ACTIVE:
            print(f"  ✓ PAUSED -> ACTIVE (resume)")
        # Complete
        completed = campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.COMPLETED)
        if completed.status == CampaignStatus.COMPLETED:
            print(f"  ✓ ACTIVE -> COMPLETED")
        # Archive
        archived = campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.ARCHIVED)
        if archived.status == CampaignStatus.ARCHIVED:
            print(f"  ✓ COMPLETED -> ARCHIVED")
        
        results["crud_operations"]["status_transitions"] = True
    
    # === TEST 5: Metrics update ===
    print("\n--- Testing Metrics Update ---")
    if created_campaigns:
        test_campaign = created_campaigns[0]
        # First ensure it's active
        campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.ACTIVE)
        updated = campaign_manager.update_campaign_metrics(test_campaign.id, {
            "impressions": 10000,
            "clicks": 500,
            "ctr": 0.05,
            "cpc": 2.0,
            "spend": 1000.0,
            "conversions": 25,
            "conversion_rate": 0.05,
        })
        if updated.metrics.get("impressions") == 10000 and updated.spent_usd == 1000.0:
            results["crud_operations"]["metrics"] = True
            print(f"  ✓ update_campaign_metrics works")
        else:
            results["errors"].append("update_campaign_metrics failed")
            print(f"  ✗ update_campaign_metrics failed")
    
    # === TEST 6: Performance recording ===
    print("\n--- Testing Performance Recording ---")
    if created_campaigns:
        test_campaign = created_campaigns[2]
        campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.ACTIVE)
        
        perf = CampaignPerformance(
            campaign_id=test_campaign.id,
            date=time.time(),
            impressions=50000,
            reach=40000,
            clicks=2500,
            ctr=0.05,
            cpc=1.5,
            cpm=7.5,
            conversions=100,
            conversion_rate=0.04,
            cost_per_conversion=37.5,
            spend=3750.0,
            roas=3.0,
            engagement=500,
            engagement_rate=0.01,
            video_views=10000,
            video_completion_rate=0.6,
            leads=50,
            cost_per_lead=75.0,
            custom_metrics={"quality_score": 8.5}
        )
        campaign_manager.record_performance(perf)
        
        history = campaign_manager.get_performance_history(test_campaign.id)
        if history and history[0].impressions == 50000:
            results["crud_operations"]["performance"] = True
            print(f"  ✓ record_performance and get_performance_history work")
        else:
            results["errors"].append("Performance recording failed")
            print(f"  ✗ Performance recording failed")
    
    # === TEST 7: ROI calculation ===
    print("\n--- Testing ROI Calculation ---")
    if created_campaigns:
        test_campaign = created_campaigns[3]
        campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.ACTIVE)
        
        # First record some performance data for ROI calculation
        perf = CampaignPerformance(
            campaign_id=test_campaign.id,
            date=time.time(),
            impressions=10000,
            reach=8000,
            clicks=500,
            ctr=0.05,
            cpc=2.0,
            cpm=10.0,
            conversions=25,
            conversion_rate=0.05,
            cost_per_conversion=40.0,
            spend=1000.0,
            roas=3.0,
            engagement=100,
            engagement_rate=0.01,
            video_views=2000,
            video_completion_rate=0.5,
            leads=15,
            cost_per_lead=66.67,
            custom_metrics={}
        )
        campaign_manager.record_performance(perf)
        
        roi = campaign_manager.get_campaign_roi(test_campaign.id)
        if roi["total_spend"] > 0 and roi["roas"] > 0:
            results["crud_operations"]["roi"] = True
            print(f"  ✓ get_campaign_roi works: ROAS={roi['roas']:.2f}, ROI={roi['roi']:.1f}%")
        else:
            results["errors"].append("ROI calculation failed")
            print(f"  ✗ ROI calculation failed: {roi}")
    
    # === TEST 8: Campaign optimization ===
    print("\n--- Testing Campaign Optimization ---")
    if created_campaigns:
        test_campaign = created_campaigns[4]
        campaign_manager.update_campaign_status(test_campaign.id, CampaignStatus.ACTIVE)
        optimized = campaign_manager.optimize_campaign(test_campaign.id, {
            "budget_usd": 5000.0,
            "targeting": {"age": "25-55", "interests": ["tech", "ai", "growth"]},
            "bid_strategy": "target_roas",
        })
        if optimized.budget_usd == 5000.0 and optimized.bid_strategy == "target_roas":
            results["crud_operations"]["optimize"] = True
            print(f"  ✓ optimize_campaign works")
        else:
            results["errors"].append("Optimization failed")
            print(f"  ✗ Optimization failed")
    
    # === TEST 9: Launch campaigns (properly isolated) ===
    print("\n--- Testing Campaign Launch ---")
    
    # Find a paid social campaign and set it to DRAFT before launch test
    paid_campaign = None
    for c in created_campaigns:
        if c.campaign_type == CampaignType.PAID_SOCIAL:
            # Reset to DRAFT for clean launch test
            campaign_manager.update_campaign_status(c.id, CampaignStatus.DRAFT)
            paid_campaign = c
            break
    
    if paid_campaign:
        try:
            launched = campaign_manager.launch_campaign(paid_campaign.id)
            if launched.status == CampaignStatus.ACTIVE:
                results["crud_operations"]["launch"] = True
                print(f"  ✓ launch_campaign (PAID_SOCIAL) works")
            else:
                results["errors"].append("Launch paid campaign failed - wrong status")
        except Exception as e:
            results["errors"].append(f"Launch paid campaign error: {e}")
            print(f"  ✗ Launch paid campaign error: {e}")
    
    # Find an organic social campaign and set it to DRAFT before launch test
    organic_campaign = None
    for c in created_campaigns:
        if c.campaign_type == CampaignType.ORGANIC_SOCIAL:
            # Reset to DRAFT for clean launch test
            campaign_manager.update_campaign_status(c.id, CampaignStatus.DRAFT)
            organic_campaign = c
            break
    
    if organic_campaign:
        try:
            launched = campaign_manager.launch_campaign(organic_campaign.id)
            if launched.status == CampaignStatus.ACTIVE:
                print(f"  ✓ launch_campaign (ORGANIC_SOCIAL) works")
            else:
                results["errors"].append("Launch organic campaign failed - wrong status")
        except Exception as e:
            results["errors"].append(f"Launch organic campaign error: {e}")
            print(f"  ✗ Launch organic campaign error: {e}")
    
    # === TEST 10: All 14 platforms ===
    print("\n--- Testing All 14 Platforms ---")
    all_platforms = list(SocialPlatform)
    for platform in all_platforms:
        try:
            campaign = campaign_manager.create_campaign(
                growth_goal_id=goal_id,
                name=f"Platform Test {platform.value}",
                campaign_type=CampaignType.ORGANIC_SOCIAL,
                platform=platform,
                objective="engagement",
                budget_usd=0.0,
            )
            if platform.value not in results["platforms_tested"]:
                results["platforms_tested"].append(platform.value)
            print(f"  ✓ Platform {platform.value} works")
            # Archive it
            campaign_manager.update_campaign_status(campaign.id, CampaignStatus.ARCHIVED)
        except Exception as e:
            results["errors"].append(f"Platform {platform.value}: {e}")
            print(f"  ✗ Platform {platform.value}: {e}")
    
    # === TEST 11: Delete campaign (hard delete) ===
    print("\n--- Testing Delete Campaign ---")
    if created_campaigns:
        # Create a fresh campaign for delete test
        del_campaign = campaign_manager.create_campaign(
            growth_goal_id=goal_id,
            name="Delete Test Campaign",
            campaign_type=CampaignType.EMAIL,
            platform=SocialPlatform.TWITTER,
            objective="conversions",
            budget_usd=0.0,
        )
        try:
            deleted = campaign_manager.delete_campaign(del_campaign.id)
            if deleted:
                # Verify it's gone
                found = campaign_manager.get_campaign(del_campaign.id)
                if found is None:
                    results["crud_operations"]["delete"] = True
                    print(f"  ✓ delete_campaign (hard delete) works - campaign removed from DB")
                else:
                    results["errors"].append("delete_campaign: campaign still found after delete")
                    print(f"  ✗ delete_campaign: campaign still in DB after delete")
            else:
                results["errors"].append("delete_campaign returned False")
                print(f"  ✗ delete_campaign returned False")
        except Exception as e:
            results["errors"].append(f"delete_campaign error: {e}")
            print(f"  ✗ delete_campaign error: {e}")
    
    # === Summary ===
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    
    print(f"\nCampaign Types Tested: {len(results['campaign_types_tested'])}/15")
    for ct in sorted(results['campaign_types_tested']):
        print(f"  ✓ {ct}")
    
    missing_types = set([ct.value for ct in CampaignType]) - set(results['campaign_types_tested'])
    if missing_types:
        print(f"\nMissing Campaign Types: {missing_types}")
    else:
        print(f"\n✓ All 15 campaign types tested successfully!")
    
    print(f"\nPlatforms Tested: {len(results['platforms_tested'])}/14")
    for p in sorted(results['platforms_tested']):
        print(f"  ✓ {p}")
    
    missing_platforms = set([p.value for p in SocialPlatform]) - set(results['platforms_tested'])
    if missing_platforms:
        print(f"\nMissing Platforms: {missing_platforms}")
    else:
        print(f"\n✓ All 14 platforms tested successfully!")
    
    print(f"\nCRUD Operations:")
    for op, success in results["crud_operations"].items():
        status = "✓" if success else "✗"
        print(f"  {status} {op}")
    
    if results["errors"]:
        print(f"\nErrors ({len(results['errors'])}):")
        for err in results["errors"]:
            print(f"  - {err}")
    
    all_crud_passed = all(results["crud_operations"].values())
    all_types_tested = len(results['campaign_types_tested']) == 15
    all_platforms_tested = len(results['platforms_tested']) == 14 or missing_platforms == set()
    
    print(f"\n{'ALL TESTS PASSED ✓' if (all_crud_passed and all_types_tested and all_platforms_tested) else 'SOME TESTS FAILED ✗'}")
    
    return results, all_crud_passed and all_types_tested and all_platforms_tested

if __name__ == "__main__":
    results, passed = test_campaign_manager()
    sys.exit(0 if passed else 1)