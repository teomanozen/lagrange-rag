---
title: Tracer API v2 Reference
date: 2069-06-01
type: api
---

# Tracer API v2 Reference

## Base URL

The base URL for Tracer API v2 is:

`https://api.lagrange.space/tracer/v2`

## Authentication

Tracer API v2 uses an API key in the `X-Lagrange-Key` header.

Clients must include a valid key on each request.

## Rate limits

As of 2069-06-01, the Tracer API v2 rate limit is **300 requests per minute**.

## Endpoints

This reference covers Tracer API v2 as the current shipment tracking API for clients.

Use the v2 base URL for all tracking requests. Endpoint paths are not listed in the available product facts.

## Errors

The known client-impacting failure mode recorded for Tracer is a tracking outage after the v1 shutdown, which occurred when a client was never migrated to Tracer v2.

For operational handling, review migration status carefully before deprecating or replacing client access to v1.

## Migrating from v1

Tracer API v1 was released in 2064 and is now shut down.

Tracer API v2 was released on 2069-06-01 and is the current version.

The documented migration-related note is that Nadia Haddad led the Tracer v1 to v2 migration.

A client that remained on v1 at shutdown experienced a tracking outage after v1 was shut down.
