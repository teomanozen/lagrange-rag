---
title: INC-2070-014 Mars Freight Delay Due to Sol/UTC Conversion Bug
date: 2070-08-26
type: incidents
---

# INC-2070-014 Mars Freight Delay Due to Sol/UTC Conversion Bug

## Summary

**INC-2070-014** is a **SEV-2** incident in which **Pathfinder** mis-scheduled the arrival burn for an Ares Habitat Consortium container, delaying delivery by 9 days.

## Timeline

| Date | Event |
|---|---|
| 2070-08-19 | Incident occurred. Pathfinder mis-scheduled the arrival burn for an Ares Habitat Consortium container. |
| 2070-08-26 | Incident document dated. |

## Impact

The delivery of the affected container was delayed by 9 days.

## Root cause

Pathfinder converted Mars sols to UTC using a 24-hour sol instead of 24h 39m 35s.

## Action items

- Review the Pathfinder sol-to-UTC conversion logic.
- Verify route and burn planning calculations for Mars Freight scheduling.
- Confirm the corrected planning behavior with **Leo Brandt** and **Lena Morozova**.
