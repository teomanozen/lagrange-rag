---
title: Client Tracking Integration Guide
date: 2068-03-10
type: runbooks
---

# Client Tracking Integration Guide

## Purpose

This guide documents the Tracer API v1 integration endpoint for client tracking. It is intended for internal use when supporting legacy client integrations that still point to the v1 service.

## Base URL

| Product | Base URL |
|---|---|
| Tracer API v1 | `https://api.lagrange.space/tracer/v1` |

## Notes

- Use the base URL above for legacy client tracking integrations that were built against Tracer API v1.
- Keep existing configuration aligned with the v1 endpoint when supporting any legacy integration work.
- This guide does not change client payload formats, authentication, or operational procedures.
