path = "src/forgehand_growth/analytics_engine.py"
content = open(path).read()

# Fix the syntax error
content = content.replace(
    'print(f"DEBUG: About to exit transaction block\n',
    'print(f"DEBUG: About to exit transaction block")\n'
)
open(path, "w").write(content)
print("Fixed syntax error.")
