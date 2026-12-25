### Fixed

- **Engram works on Windows.** Its scripts stopped at the first character that Windows' older text encoding doesn't have, such as ✗, and showed others as garbage. They now read and print UTF-8 everywhere.
- **The page test finds a browser on Windows.** It looks where Chrome is installed there, and uses Edge when there is no Chrome. Without it no guide could be finished.
- **The link from a guide to its hub** has forward slashes on Windows, as a link needs.
- **A commit made with PowerShell starts the check of the guide.** Only commits made with Bash did.
