# Wayne and Grant's: notes for Claude Code

A phone-first audio recorder and editor. The owner uses it on an iPhone to make one long MP3 to upload into Suno. The whole point is that it is stupidly simple, so do not add tools, menus or settings unless asked.

## What is here
- `index.html`: the whole app (HTML, CSS and plain JavaScript). No framework and no build step.
- `mp3-worker.js` and `lame.js`: make the MP3 off the main thread. `lame.js` is a third-party library, so leave it alone.
- `manifest.webmanifest`, `icon-*.png`, `sw.js`: let it be added to the Home Screen and open offline.
- `tests/phone_test.py`: runs the app in a simulated phone. Needs Python, `pip install playwright` and `playwright install chromium`.

## How it works
- The app is called Wayne and Grant's. The repo, web address and IndexedDB are still called `one-long-take`: renaming those would break the link or lose recordings.
- On the strip, one finger moves the pin (slide sideways, or touch and hold and then go anywhere), a quick swipe up or down scrolls, and two fingers select what is between them. Zoom is the + and − buttons only.
- Audio is never changed. The strip is a list of pieces `{s: source id, a, b}`, and every edit makes a new list, which is why undo is cheap.
- Work is saved in IndexedDB (`one-long-take`). Keep the store names and shapes, or convert old data, so nobody loses a recording.
- Buttons that cannot do anything are hidden, not greyed out (`paint()`).

## Hosting: GitHub Pages
It is a static site served from the root of `main`. All paths must stay relative, because the address is `https://<user>.github.io/one-long-take/`. The page needs HTTPS for the microphone, and Pages provides that.

First-time setup:
1. Check `git` and `gh` are installed, and install them if not. If `gh auth status` fails, have the owner run `gh auth login --web` and finish the sign-in in their browser.
2. Create the repo and push: `git init -b main`, commit, then `gh repo create one-long-take --public --source=. --push`. If the name is taken, stop and ask.
3. Turn on Pages: `gh api -X POST repos/{owner}/one-long-take/pages -f "source[branch]=main" -f "source[path]=/"`.
4. Wait until `gh api repos/{owner}/one-long-take/pages/builds/latest` says `built`, then load the live address and check that `index.html`, `lame.js`, `mp3-worker.js` and `sw.js` all return 200.
5. Give the owner the link and tell them: open it in Safari, tap Share, then Add to Home Screen, before recording anything they care about. The Home Screen app has its own storage.

Later changes: raise the number in `CACHE` at the top of `sw.js`, run the test, commit and push. The phone picks it up the next time the app opens with a connection.

## Not yet checked
It has only been tested in simulated Chrome. On a real iPhone, check first: microphone permission from the Home Screen app, playback with silent mode on, pausing and resuming a take, locking the phone mid-recording, and Save MP3 opening the share menu.
