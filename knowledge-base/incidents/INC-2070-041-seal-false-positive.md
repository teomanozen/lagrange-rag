---
title: INC-2070-041: Seal quarantine false positive delays Tycho Pharmaceuticals cargo
date: 2070-11-19
type: incidents
---

# INC-2070-041: Seal quarantine false positive delays Tycho Pharmaceuticals cargo

## Summary

Incident **INC-2070-041** was recorded on 2070-11-12 and classified as **SEV-3**. Seal flagged a cold-chain shipment for Tycho Pharmaceuticals as biologically contaminated, and the shipment was held for 2 days.

The incident involved **Lena Moretti** and **Grace Obi**.

## Timeline

| Date | Event |
|---|---|
| 2070-11-12 | Seal flagged the shipment as biologically contaminated. |
| 2070-11-12 to 2070-11-14 | The shipment was held for 2 days. |

## Impact

The immediate operational impact was a 2-day hold on the Tycho Pharmaceuticals cold-chain shipment. The false positive created unnecessary delay in the quarantine workflow.

## Root cause

Seal was using an outdated **pathogen** signature list.

## Action items

- Update the Seal pathogen signature list.
- Verify quarantine signature data is current before release.
- Review the check path for cold-chain shipments to reduce repeat false positives.
