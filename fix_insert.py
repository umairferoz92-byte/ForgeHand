path = "src/forgehand_growth/analytics_engine.py"
content = open(path).read()

old = '''        # Store processed events
        with self.db.transaction() as conn:
            for proc in processed_events:
                conn.execute("""
                    INSERT INTO analytics_events (
                        id, raw_event_id, event_type, user_id, anonymous_id, session_id,
                        timestamp, enriched_properties, derived_metrics,
                        pii_redacted, processing_time_ms, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    proc.event_id, proc.raw_event.id, proc.raw_event.event_type,
                    proc.raw_event.user_id, proc.raw_event.anonymous_id,
                    proc.raw_event.session_id, proc.raw_event.timestamp,
                    json.dumps(proc.enriched_properties), json.dumps(proc.derived_metrics),
                    int(proc.pii_redacted), proc.processing_time_ms, time.time()
                ))
                print(f"DEBUG: INSERT completed, rowcount = {cursor.rowcount}")
                import sys; sys.stdout.flush()

                # Update raw event as processed'''

new = '''        # Store processed events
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

                # Update raw event as processed'''

content = content.replace(old, new)
open(path, "w").write(content)
print("Fixed INSERT")
