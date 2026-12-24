# Between releases

Keep reports short: what changed since last time, what it means, what you recommend. Keep the figures in `play-store/figures.md` (date, version, downloads, rating, number of ratings), so the next run can compare. If nothing changed, say so in one line.

A good rhythm is 1 and 4 every month, and 2 and 3 every three months. Offer to schedule it if the owner's Claude can.

## 1. Store check-up

1. Fetch `https://play.google.com/store/apps/details?id=<package>&hl=en&gl=US`. Note the name, texts, What's new, update date, downloads, rating, number of ratings and pictures per device type. Ratings differ by country, so compare the same country with itself.
2. Fetch it in the app's main languages, plus one that rotates. Check the text is in that language and complete.
3. Compare with the metadata folder, and run `store_images.py` for pictures that no longer match the app.
4. Check that the website and privacy policy links open.
5. Report drops, wrong or old content, and the one fix worth doing first.

## 2. Search words

1. Start with the languages that bring the most users.
2. Find what people type: Play search in that language (`https://play.google.com/store/search?q=<words>&c=apps&hl=<language>&gl=<country>`), the names and short texts of the apps that rank, and the words in reviews. Google doesn't publish search numbers for Play, so call the result an estimate.
3. Note where the app appears for each phrase, or that it doesn't, with date and country.
4. Suggest a name (30 characters) and a short text (80) per language, today's beside the suggestion, with the phrase it aims at. It must read naturally and describe what the app does: no lists of keywords, no other app's name, no "best" or "free". Ask whether the name may change at all before suggesting one.
5. Mark the languages that need a native speaker's look.
6. After the owner's yes, put the change in the metadata folder for the next version. Look at the positions again a month after it is live.

## 3. Similar apps

1. Pick five to eight: the ones that rank for the same phrases, plus any the owner names. Save them in `similarApps` so later runs compare the same list.
2. From each public page: downloads, rating, last update, ads or purchases, first three pictures, main features, and what reviews praise and complain about.
3. Report what most of them have and this app doesn't, the other way round, and which of their users' complaints this app already solves.
4. End with at most three suggestions, each with its evidence. Never copy their text, pictures or name.

## 4. Google's rules

1. Read Google's policy deadlines (https://support.google.com/googleplay/android-developer/table/12921780) and target version page (https://support.google.com/googleplay/android-developer/answer/11926878), then search the Android Developers Blog for newer news. Other blogs are only pointers: confirm each date on a Google page.
2. Compare each rule with the code: permissions, target version, sign-in, foreground services, libraries. Say **affects us**, **doesn't** or **unsure**, and why.
3. For each that does: the date, what happens if it is missed, the work, and what the owner must do in Play Console. Warn 90 days ahead, and again at 30.

## 5. Reviews

1. Read new ones in Play Console, Ratings and reviews. Google's API only returns reviews with text from the last week.
2. Sort them: bug, request, question, praise, abuse. Turn a repeated or serious one into a task, without the reviewer's name.
3. Draft a reply in the reviewer's language, at most 350 characters, with a translation for the owner. Thank them and answer the actual point. Say a fix is live only if it is. Never argue, promise a date, ask for five stars, or ask for personal details in public; point to the contact email.
4. Show all drafts together. Post only those the owner approves.
5. Never buy, trade or reward reviews.

## 6. Crashes

1. In Play Console, Android vitals, read the user-perceived crash and freeze (ANR) rates for the last 28 days, and by version.
2. Above Google's limits the app is shown less. In December 2026 they were 1.09% for crashes and 0.47% for freezes overall, and 8% on a single phone model. Confirm on https://support.google.com/googleplay/android-developer/answer/9844486.
3. Compare the new version with the one before. With few users the numbers jump or are missing: say there isn't enough data and list the crashes themselves.
4. For each new one: version, Android version, device, first lines of the error, how many people. Find the cause in the code.
5. Tell the owner at once if a limit is passed or a new version is clearly worse. During a staged rollout, recommend halting and wait for the yes.

## 7. Picture and text tests

1. Use Store listing experiments in Play Console. Play estimates the visitors and time needed; if it says months, the app is still too small, so don't start.
2. Test one thing at a time, starting with the first two screenshots or the short text. Say beforehand what counts as a win.
3. Show the owner both versions and get a yes before starting.
4. Let it run at least two full weeks, away from a release or an unusual season. "More data needed" is a result so far, not a win.
5. Report Play's range, not only the middle number. Apply a winner only on the owner's yes, and put it in the metadata folder too, or the next release will overwrite it.
