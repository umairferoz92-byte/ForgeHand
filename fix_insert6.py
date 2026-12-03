path = "src/forgehand_growth/analytics_engine.py"
content = open(path).read()

# Remove the duplicate lines 804-807
old = '''        except Exception as e:
            print(f"DEBUG: Transaction block EXCEPTION: {e}")
            import sys; sys.stdout.flush()
            raise
                conn.execute(
                    "UPDATE analytics_raw_events SET processed = 1 WHERE id = ?",
                    (proc.raw_event.id,)
                )

        # Update real-time counters'''

new = '''        except Exception as e:
            print(f"DEBUG: Transaction block EXCEPTION: {e}")
            import sys; sys.stdout.flush()
            raise

        # Update real-time counters'''

content = content.replace(old, new)
open(path, "w").write(content)
print("Fixed duplicate code.")
