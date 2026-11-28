---
name: skill-parameter-audit
description: Instructions for checking explicitly specified parameters and fields in files.
disable-model-invocation: true
---

## Introduction

Specifying parameters that are just their defaults, without good reason, introduces several problems:

1. **Reduced readability.** Developers have to mentally distinguish intentional configuration decisions from redundant defaults.
2. **False intentionality.** Developers might assume a parameter was intentionally set for an important reason, when it wasn't. It makes intentional decisions indistinguishable from unintentional ones.
3. **Maintenance burden.** When upgrading dependencies, developers may have to maintain parameters that they never actually cared about.

It is best practice to omit parameters, unless explicitly specifying them communicates something meaningful. Configurations should communicate the decisions developers have made / be a declaration of project intent, rather than reproducing the defaults. Configuration shouldn't describe everything a tool does, but describe what the project requires the tool to do.

## Task

Check the specified parameters, fields, and options in the given file or files. Removes parameters and keep only values that have active effect and state real project requirements.

> The goal isn't to have the smallest possible configuration file, nor the most explicit one. It's to maximise the signal-to-noise ratio. Omitting a field is itself a configuration decision: you're delegating that decision to the tool.

## Conditions

Keep a parameter if and only if it meets both the following conditions:

1. **Intentional value.** The project requires this exact value - it states a real requirement of the project. Even if it happens to coincide with the default, it is a setting the developer explicitly would have chosen if the developer had to set it themselves. There is a _real_ reason for the project to own that decision, and to not pass that ownership to the default. Only explicily configure values that represent intentional project requirements. Omit defaults that we are comfortable delegating to the underlying tool.
2. **Active effect.** The parameter has a real effect on the project, such that changing it would have tangible consequence -- not just a hypothetical one.

## Procedure

1. Confirm the target file or files. If none are given, ask the user.
2. Read each target file and list each explicitly specified parameter.
3. Verify the actual default for each parameter using installed types, schemas, or official docs. Do not guess defaults.
4. Mark each parameter against the conditions:
   - **Keep:** Meets both conditions.
   - **Remove:** Fails a condition.
   - **Confirm:** Evidence is missing (for example, an unverified default or a possible external contract).
5. Report the results per file in a short table:
   `Parameter | Value | Default | Action | Reason`
6. Do not edit files unless the user asks you to apply the changes.
