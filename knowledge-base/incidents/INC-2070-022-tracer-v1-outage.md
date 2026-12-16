---
title: INC-2070-022: Earthrise Couriers tracking outage after Tracer v1 shutdown
date: 2070-04-05
type: incidents
---

# INC-2070-022: Earthrise Couriers tracking outage after Tracer v1 shutdown

## Summary
Incident **INC-2070-022** was a **SEV-3** tracking outage affecting Earthrise Couriers after the shutdown of Tracer API v1. Tracking pages went blank because the client had not been migrated to Tracer v2 before v1 was decommissioned.

## Timeline
| Date | Event |
|---|---|
| 2070-03-31 | Tracer API v1 was shut down. |
| 2070-04-01 | Earthrise Couriers' tracking pages went blank the day after v1 was shut down. |
| 2070-04-05 | Incident documentation date. |

## Impact
Earthrise Couriers lost access to shipment tracking pages during the outage window. The incident involved the Tracer system and affected the Customer Success and Platform Engineering teams. People associated with the incident were **Nadia Haddad** and **Grace Obi**.

## Root cause
The client was never migrated to Tracer v2. Deprecation emails were sent to an inactive address, so the migration was not completed before v1 shutdown.

## Action items
- Ensure client migrations to Tracer v2 are tracked through completion.
- Verify contact addresses before sending deprecation notices.
- Confirm shutdown readiness before retiring legacy API versions.
