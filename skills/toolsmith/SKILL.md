---
name: toolsmith
description: Build a tool for agents (script, hook, shell function or small MCP server) from an idea or a retrospective pick.
disable-model-invocation: true
---

# Toolsmith

Turn one idea into a tool that future sessions will use. The idea comes from the user or from the **ledger** that `/retrospective` keeps (path in the user's global rules; ask if it is missing).

## Question it

- Does something already do this, or nearly? Extend it before building anew. For a hook, check the ones installed now.
- What future task will use it? If neither you nor the user can name one, say so before building.
- Would instructions do the job better? Then it is a rule or a skill, not a tool.

Choose the simplest kind that works: a script by default, a hook if it must happen every time, a shell function if it must change the current shell, an MCP server only if a script cannot do it.

Agree the name, kind, location and an example call with the user before building.

## Build it

Follow the user's coding style and script rules, and the conventions of the folder it lives in. Agents will run it, so it needs no prompts, short output, clear errors, and a dry run if it changes or deletes anything.

Test it on the case that prompted it and on one that should fail. For a hook, also test what it must let through, and agree what happens if the hook itself breaks.

## Make it used

Draft one firm line that sends agents to it, "For X, use Y, not Z", and put it where they will read it at that moment. Polite pointers get ignored. Hooks do not need one.

Show any change to rules or settings and wait for a yes. Leave commits to the user.

Record it in the ledger, on the entry that prompted it if there is one: what it is for, where it lives, and how to tell whether it gets used. For a hook, also say why it exists. Report anything untested.

## Where it goes

General tools go in the user's scripts folder. For anything else, follow the user's global rules.
