"""What the scripts print and read, in UTF-8 on every system. Windows gives a script an older encoding, which has no ✓."""
import sys


def utf8():
    """Print and read UTF-8. Call it before anything is printed."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):   # a test can put something simpler in its place
            stream.reconfigure(encoding='utf-8')
