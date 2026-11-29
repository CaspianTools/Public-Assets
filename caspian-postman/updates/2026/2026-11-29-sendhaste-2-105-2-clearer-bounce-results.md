---
product: SendHaste
title: "SendHaste 2.105.2 — Clearer bounce results"
date: 2026-11-29
type: release
social: false
draft: false
---

The Bounces page, under This mailbox in the sidebar, now counts only the real result for each person: if an email was first reported as Delivery delayed and later as Delivery failed, only the failure is counted.
A bounce caused by a DNS error or a TLS error is a problem on the sending side, not with the address. Its report now says the email isn't tried again, so you can send it again, and it never stops your mail to that address.
More in the help center: https://sendhaste.com/en/help/inbox
