from dotenv import load_dotenv
load_dotenv()

print("""
╔══════════════════════════════════════╗
║         Agent Agency v0.2           ║
║                                     ║
║  Agents:                            ║
║    researcher  ✓  Project 2.1       ║
║    db          ✓  Project 2.2       ║
║                                     ║
║  Shared:                            ║
║    extractor   ✓  Project 1.2       ║
║    schemas     ✓  Project 1.2       ║
║    db          ✓  Project 2.2       ║
╚══════════════════════════════════════╝

Usage:
  python -m agents.researcher.main 'your question'
  python -m agents.db.main 'your db request'
""")