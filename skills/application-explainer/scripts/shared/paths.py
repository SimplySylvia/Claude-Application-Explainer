"""Where the skill's own folders are. Importing this also puts the engine on Python's path, so its modules can be imported."""
import os
import sys

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.dirname(SCRIPTS)
ENGINE = os.path.join(SKILL, 'engine')
HUB = os.path.join(SKILL, 'hub')

if ENGINE not in sys.path:
    sys.path.insert(1, ENGINE)
