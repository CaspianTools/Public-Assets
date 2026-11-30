---
product: SendHaste
title: "SendHaste 2.105.5 — The bounces API can include deleted reports"
date: 2026-11-30
type: release
social: false
draft: false
---

Developers can now ask the sending API's list of bounces for the reports someone deleted from the mailbox too, by adding deleted=true. Each bounce then says whether it was deleted, so an app still learns what happened to every email it sent, even after the mailbox was cleaned up.
More in the help center: https://sendhaste.com/en/help/api
