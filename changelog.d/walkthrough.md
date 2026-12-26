### Fixed

- **A problem that a commit fixes doesn't stay on the guide's list unnoticed.** After a commit or a merged pull request, Claude now says that a listed problem's code changed, and offers to look at it. It only showed in `update.py` before.
- **`ask-the-guide` says which part of a question the guide has nothing on.** Asked about an order and an email, it listed statements about orders and left out that none is about email.
- **A search of the whole repo isn't called gone.** `update.py` said so about every statement that rests on one.
