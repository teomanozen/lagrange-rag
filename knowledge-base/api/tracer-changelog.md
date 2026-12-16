---
title: Tracer API Changelog
date: 2070-04-02
type: api
---

# Tracer API Changelog

# Tracer API Changelog

## Version history

| Version | Released | Status | Shutdown date | Base URL |
|---|---:|---|---:|---|
| v1 | 2064 | shut down | 2070-03-31 | `https://api.lagrange.space/tracer/v1` |
| v2 | 2069-06-01 | current | — | `https://api.lagrange.space/tracer/v2` |

## Rate limit history

| Valid from | Limit | Source |
|---|---|---|
| 2069-06-01 | 300 requests per minute | Tracer API v2 reference (2069) |
| 2070-02-01 | 600 requests per minute | Tracer changelog |

## Notes

- Tracer API v2 uses an API key in the X-Lagrange-Key header.
- The current v2 rate limit is 600 requests per minute.
- The rate limit was raised to 600 on 2070-02-01.
- Tracer API v1 was shut down on 2070-03-31.
