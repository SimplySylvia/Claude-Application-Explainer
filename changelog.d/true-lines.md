### Fixed

- **"Still true" doesn't move a statement to lines about something else.** When code changed, `update.py true` took whatever was in its old place. It now looks for the part of the file that has most of the code, and asks for the right lines when no part has much of it. A code quote is no longer copied from such a place either.
