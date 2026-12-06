---
product: SendHaste
title: "SendHaste 2.120.1 — Spam refusals counted as blocks on the Bounces page"
date: 2026-12-06
type: fix
social: false
draft: false
---

When a receiving server refuses your email as spam, or lists the sending server as a suspicious source, the Bounces page now counts it as blocked instead of "Refused by the recipient's server".
Such a bounce also no longer marks the recipient's address as undeliverable, since the address itself isn't the problem.
