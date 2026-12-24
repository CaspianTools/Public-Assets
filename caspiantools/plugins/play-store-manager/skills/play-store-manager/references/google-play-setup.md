# Google Play set-up

The owner does these steps, or you do them in their signed-in browser with their yes for each one. Google renames its buttons often: follow the meaning when a label differs, and note the new one in `play-store/lessons.md`.

## A key for the upload script

1. In [Google Cloud](https://console.cloud.google.com), choose or create a project and turn on **Google Play Android Developer API**.
2. In IAM & Admin, Service accounts, create one, for example `play-upload`. It needs no Google Cloud role.
3. Open it, then Keys, Add key, Create new key, JSON. Save the file **outside every project folder**, for example in a `keys` folder in the user's home. The script refuses a key inside a Git project.
4. In [Play Console](https://play.google.com/console), Users and permissions, invite the service account's email address. Give it this app only, with these two permissions:
   - **Manage store presence**, for texts and pictures.
   - **Release to production, exclude devices, and use Play App Signing**, for the bundle and the release. For test tracks alone, **Release apps to testing tracks** is enough.
5. On the computer that publishes: `python -m pip install google-api-python-client google-auth`.
6. Run `play_publish.py --key <path> --pull`. If Google answers 403, a permission is missing or needs a few more minutes.

If a key ever lands in Git or a chat, delete it in Google Cloud and make a new one. Removing the file is not enough.

## An app that was never on Play

The script can't create an app. The owner does the first round in Play Console:

1. Create the app: name, default language, app or game, free or paid. A free app can't become paid later.
2. Fill in everything under App content: privacy policy, ads, app access, content rating, target audience, Data safety. Prepare the answers from the code, and let the owner confirm them, because they are legal statements.
3. Upload the first bundle to internal testing by hand. The package name is permanent from then on.
4. Personal developer accounts created after 13 November 2023 first need a closed test with at least 12 testers who stay in for 14 days in a row, then apply for production. Check https://support.google.com/googleplay/android-developer/answer/14151465 for today's rule.

After that, every version goes through the skill's normal steps.
