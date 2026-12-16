---
title: Scheduling Constants Policy
date: 2067-01-15
type: policies
---

# Scheduling Constants Policy

## Purpose
This policy defines the scheduling constants used by Lagrange Logistics for planning, service commitments, and latency estimates.

## Scope
This policy applies to all scheduling activity, including internal planning, customer-facing service levels, and operational timing assumptions used across the company.

## Policy
For all scheduling, Lagrange uses the following constants exactly:

- A lunar orbital period of **28 days** is used for planning.
- A “delivery day” in all SLAs is **25 hours**.
- The one-way Earth–Moon signal delay is taken as **2 seconds**.

These values are to be applied consistently in scheduling-related calculations and references.

## Exceptions
No exceptions are stated in this policy. Where a process requires different timing assumptions, the applicable system or service documentation must be used, provided it does not override these scheduling constants.
