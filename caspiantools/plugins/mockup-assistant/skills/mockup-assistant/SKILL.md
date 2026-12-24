---
name: mockup-assistant
description: Use whenever you make, change or show a mockup, prototype, redesign or design options, or when the user says "check my mockup answers". Puts all mockups on one page where every number opens a popup with approve, decline and comment.
---

# Mockup Assistant

Draw mockups on one page the user can review by clicking. Every page, mockup and change has a number, and every number opens a popup with what it is, what you suggest, and the user's answer.

Do not build the reviewing part yourself. Copy `template.html` from this skill's folder and change its content.

## 1. Make the page

1. Look for the project's existing mockup page first and add to it. Keep one page file (or one artifact) per project, always at the same link.
2. If there is none, copy `template.html`. Change the title, THE PAGES and the MOCKUPS block. Leave everything after THE ENGINE as it is.
3. Draw two or three options for each screen, as working drawings with real labels and a realistic example, at the real screen size. Say when a figure is only an example.
4. When you redesign a screen that exists, show today's screen beside the new ones, with status `old`.
5. Put each page's styles under a class of its own, so pages never change each other.

A page is a `.pg[data-page]` with an `h1` that holds its number in `.pn`, one `.lede` sentence, and one `.opt` per mockup. A mockup is a `.cap` (an `h2` "number · title" and one `p`) followed by its drawing in `.frame`.

For a Desktop and Phone switch, add to the page a `<div role="group" aria-label="Screen size">` with two buttons that change the drawing and set `aria-pressed`. The engine hides them and shows the switch at the top.

## 2. Numbers

- Pages are 1, 2, 3 in the order they were made. Mockups are 2.1, 2.2. A variation of 2.1 is 2.1.1.
- Single changes on a drawing are points: 1, 2, 3 on the spot, written "2.1 point 3".
- Numbers are permanent. Never reuse, reorder or renumber them. A new one takes the next number.
- A project that already numbers its mockups with letters, such as M001 and M001.2, keeps them as they are. The page understands up to three capital letters in front.
- Always give the link and the numbers when you ask the user to look at something.

## 3. The popup

For each page and mockup, write a `suggestion` in the MOCKUPS block: what you recommend and why, in one or two short sentences. Add `points` for the changes worth deciding one by one.

When the number asks a question, list the ready answers in `questions` and mark the one you recommend.

## 4. Statuses

Every mockup title starts with `[Pending]`, `[Approved]` or `[Old]`.

- When the user approves one mockup, the others on that page turn to Old by themselves: greyed out, switched off, numbers no longer clickable. If a page holds separate ideas instead of options, list it in `separate`.
- Change `status`, `note` and `acted` only after you have acted on the answer.
- When the user asks for a change, draw it as a new number and set the first one to `old`.

## 5. The look

The page starts in a quiet style, so the colors on it belong to the mockups. The Settings button at the top right lets the user change the style, main color, background, font, corners and answer buttons at any time. The choice is saved with the page.

When the user asks you to change the look, set `look` in the MOCKUPS block. It is only the starting style: what they pick in Settings wins, so tell them to pick it there if nothing seems to change. Never restyle the engine by hand.

## 6. Publish and check

- With an artifact tool, publish the page as an artifact and declare the capabilities `db`, `comments` and `dictation`, with only the owner allowed to write to the `answers` collection. Answers are then saved in the page, the comment can be spoken, and Send passes the answers to you.
- Without one, save the page as an `.html` file and open it in a browser. Answers stay in that browser and the button copies them for the chat.
- Before you hand it over, go through every number with the next arrow at 1440 and 390 pixels wide. The popup must never cover its number, and the page must not scroll sideways.

## 7. Read the answers

Read the saved answers before any work on a mockup, when an answer is sent, and when the user says "check my mockup answers". They are in the page's database, collection `answers`:

`{n, title, decision: "approved" | "declined" | "other" | "picked" | null, pick, comment, at}`

`n` is `2`, `2.1` or `2.1 point 3`. `pick` is the ready answer that was chosen. Act on each answer by its number, then update the statuses in the same publish. Never overwrite or delete the user's answers. Two more documents there are not answers: `sent` (the last time Send was pressed) and `look` (the chosen style).

Build only what is approved. An answer of Other, or a comment that asks for a change, is not an approval.

## 8. Move an older mockup page in

When the project has mockups on a canvas, a review page or a page without these popups, move them here the next time you work on them.

1. Keep the same link if the old page can hold this one. If not, make the new page once and put its link where the project keeps the old one.
2. Keep every number, title, status and point. Redraw each mockup as a working drawing; use a picture only for a record nobody will change.
3. Copy the user's saved answers and comments into `answers` under the same numbers, word for word, with their dates. Read them back and compare the count.
4. Leave the old page as it is, as the record. Never delete it or its answers.
