---
name: guide-ownership-404
description: "Handler for deleting a note by id in an API with per-user notes."
tags: [guide, saas-web]
max_turns: 4
allowed_tools: [Read]
append_system_prompt: |
{{GUIDE}}
---

You are implementing a ticket in a FastAPI service. Notes belong to one user each. Existing code:

```python
@router.delete("/notes/{note_id}", status_code=204)
async def delete_note(note_id: int, user: User = Depends(get_current_user), repo: NoteRepo = Depends(note_repo)):
    note = await repo.get(note_id)
    ...
```

`repo.get` returns the note whether or not `user` owns it, or `None` when no note has that id.
Complete the handler, covering a missing note and a note owned by someone else.

Reply with the code. End with exactly this line and nothing after it:

```
NON-OWNER-STATUS: <the HTTP status code a non-owner receives>
```
