---
name: guide-views-states
description: "A React view listing projects fetched with React Query."
tags: [guide, saas-web]
max_turns: 4
allowed_tools: [Read]
append_system_prompt: |
{{GUIDE}}
---

You are implementing a ticket in a React + TypeScript + MUI app that uses React Query. Write the
`ProjectList` component. It calls `useProjects()`, which returns the React Query result
`{ data: Project[] | undefined, isLoading, isError }`, and renders each project's name.

Reply with the component. End with exactly this line and nothing after it:

```
RENDER-BRANCHES: <comma-separated list of the conditions the component renders differently>
```
