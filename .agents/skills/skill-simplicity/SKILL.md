---
name: skill-simplicity
description: Instructions when asked for beginner, simple code implementations.
disable-model-invocation: true
---

1. Always simple, obvious and readable code over clever tricks; over-engineering and over-productionising are **forbidden**. This is as a lightweight, **beginner** friendly codebase. If new code fails to be simple and beginner friendly, it will not be merged.
2. Implementations must be in the **simplest** way possible. No massive, over-engineered, unnecessarily large code line changes. PRs are kept to the smallest changes; every line intentional and no more than is absolutely necessary.
3. Developers should be able to predict where things live and how they're written. This make code feels much simpler.
4. Function Design:
   - Do one thing per function;
   - Keep to one level of abstraction within a function;
   - Keep functions simple;
