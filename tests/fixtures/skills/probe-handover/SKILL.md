---
name: probe-handover
description: >-
  Test fixture standing in for /coach handing over after the time question. Use when the user's
  message starts with "Probe-Übergabe".
---

Test fixture for the run tool (scripts/lauf.py). Not a real skill. It stands in for `/coach`,
which has already asked whether the user has about 30 minutes and got a yes.

## Probe-Übergabe Standort

Call the Skill tool with "baseline" and the argument "time-confirmed".

## Probe-Übergabe Plan

Call the Skill tool with "development-plan" and the argument "time-confirmed".
