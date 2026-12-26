### Changed

- **The Docs section can be seen before you say yes.** When Claude writes a pull request description, it now shows it whole, with the Docs section at its end, and then asks about the wording. Before, that section only came after the yes, so a description you asked to see didn't mention the guide.
- **Updates stop less often for a permission.** The skills run one command at a time, with full paths. They also use what you already said about who can read the repo.
- **A wrong statement that nothing marked can be reworded in the same update.** `update.py wrong <id>` takes any statement now, not only those whose code changed. In a pull request, its new wording waits for the merge with the rest.
- **The Docs section says only what was checked.** It ended with "Everything else in it still holds", which a script can't know. It says now that the check found nothing else.
