# Play Store Manager

A skill for Claude that publishes your Android app on Google Play and looks after its store page. It works in any Android project, whatever the app is built with.

- **Publishes a version from start to finish:** release notes in every language, store pictures, checks, upload, and a look at the live page afterwards.
- **Remakes only the pictures that changed.** It knows which screens each store picture shows, and tells you when one is out of date.
- **Watches between versions:** store check-ups, search words, similar apps, new Google rules, reviews, crashes, and picture tests.
- **Learns from your project.** Every release adds its lessons to a file in your own project, and the next one starts by reading it.

Nothing goes to Google until you say yes to that version. The upload script rehearses first, and asks you to type a phrase before it sends anything.

Ask Claude to "set up Play Store Manager for this app". It asks a few questions once, and saves the answers in your project. To upload through Google's own service you also need Python 3.9 or newer and a Google Play upload key; the skill explains how to make one. Without the key it can still do the rest, and prepare everything for you to upload by hand.

Install and update it from https://caspiantools.com/skills/play-store-manager
