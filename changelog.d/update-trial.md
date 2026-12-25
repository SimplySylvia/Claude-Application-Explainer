### Changed

- **A commit marks fewer statements for nothing.** A glossary row for a general term, such as "Job queue", names a file only to say where to look. It's read again only when that file is gone, and gets the new name when it was renamed. A row about something in the code is still checked.
- **"Still true" says which lines the statement rests on now,** so a wrong guess shows.

### Fixed

- **A fixed problem doesn't stay on the receipt unnoticed.** The check after a commit follows the lines behind each problem under "Worth a look", and says when they changed.
- **A search follows a file that was renamed.** "Nothing calls this" kept looking in the old file, found nothing there, and passed.
- **More of what a renamed file breaks is found:** a statement about the folder it left, and a heading or table group with its old name.
- **`update.py true` changes everything it was given, or nothing.** When one statement of several couldn't be done, it stopped halfway, and the guide was left with changes that weren't recorded or committed.
- **An empty draft is refused.** It used to count as taking the statement out.
