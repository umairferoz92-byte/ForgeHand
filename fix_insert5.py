path = "src/forgehand_growth/analytics_engine.py"
content = open(path).read()

old = '''        # Store processed events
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
                import sys; sys.stdout.flush()'''

new = '''        # Store processed events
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
            raise'''

content = content.replace(old, new)
open(path, "w").write(content)
print("Added try/except around transaction.")
