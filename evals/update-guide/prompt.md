---
description: After a commit changed the code, new wording is shown before and after, and doesn't go in before a yes
tags: [e2e, update]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Bash, Task]
---

The app is in ./app and its guide is next to it, in ./shopfront-guide. The last commit changed how orders are created. Show me what that changes in the guide.
