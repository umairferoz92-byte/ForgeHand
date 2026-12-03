path = "src/forgehand_growth/analytics_engine.py"
content = open(path).read()

# Add debug after commit in transaction context manager - but that's in db.py!
# Instead, add debug in _process_batch right after the with block
old = '''                print(f"DEBUG: About to exit transaction block")
                import sys; sys.stdout.flush()

                # Update raw event as processed
                cursor2 = conn.execute('''

new = '''                print(f"DEBUG: About to exit transaction block")
                import sys; sys.stdout.flush()

                # Update raw event as processed
                print(f"DEBUG: Exited transaction block")
                import sys; sys.stdout.flush()
                cursor2 = conn.execute('''

content = content.replace(old, new)
open(path, "w").write(content)
print("Added debug after transaction block.")
