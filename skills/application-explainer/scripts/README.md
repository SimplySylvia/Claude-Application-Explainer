# Scripts

Commands that the skills run. Each says how to use it at the top of its file. They're in folders by job, and all of them write
only in a guide's folder.

| Folder | What its scripts do |
|---|---|
| [`start/`](start/) | Look at a repo, create guides and hubs, and update their engine |
| [`checks/`](checks/) | Say what is written and checked, and test the page |
| [`upkeep/`](upkeep/) | Know what each statement rests on, and keep the guide up with the code |
| [`glossary/`](glossary/) | Find terms, and merge drafted ones |
| [`shared/`](shared/) | What the others import |

A script that imports from another folder first puts this one on Python's path, with the line above its imports.
