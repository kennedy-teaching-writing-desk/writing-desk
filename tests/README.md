# Writing Desk tests

These scripts open the Writing Desk in a headless Chrome browser, use it the way an
instructor or student would, and check the results (screens, saved drafts, PDFs).
They test the files in this repository, so run them after any change and before
publishing a new version.

## Running them

You need Python 3 and Playwright with its Chromium browser (one-time setup):

    pip install playwright
    python3 -m playwright install chromium

Then, from the top folder of the repository:

    python3 tests/run_tests.py              # every suite (takes about 3 minutes)
    python3 tests/run_tests.py fonts ribbon # only the suites named

Each suite prints PASS or FAIL with the first problem line. Full output for each
suite, and any PDFs it downloaded, go to `tests/out/`. That folder is not committed
and is safe to delete.

The runner starts three small local web servers on ports 8790, 8791 and 8792 while
it runs. Port 8791 serves the page with the sample class in
`fixtures/sample-config.json`, so the tests never need a real class.

No test talks to GitHub: the publishing suite answers GitHub's requests itself.

## What each suite covers

| Suite | Checks |
| --- | --- |
| assignment_links | Links that open one assignment, with or without a class link, and across saved classes |
| assignment_pane | The assignment pane and prompt shown beside the writing |
| assignment_sheet | Linked assignment sheets (Google Doc links) and their safety checks |
| attacks | Hostile pasted text, links and file contents are cleaned or refused |
| citation_styles | MLA, APA and Chicago first pages and headers; the live page count matches the PDF |
| class_settings | Instructor class settings save, load and reach the student page |
| due_dates | Due dates use the server's date, not a student's device clock |
| endnotes | Footnotes and endnotes, and switching between them |
| focus_mode | Focus mode gives the page more room and the toolbar still works |
| fonts | Screen and PDF fonts, including the reading-friendly fonts |
| formatted_prompts | Bold, italics, lists and paragraphs in assignment prompts |
| github_publish | Publishing a class to GitHub with a token (simulated GitHub) |
| hanging_indent | Hanging indents in Works Cited, on screen and in the PDF |
| legacy_drafts | Drafts saved by older versions still open |
| link_without_passcode | Class links leave the instructor passcode out |
| notes_below_page | Notes show as numbers in the text and are typed below the page, under the same rules |
| multi_class | Several classes on one site |
| pdf_regression | The same draft makes the same PDF as before |
| prompt_colors | The prompt box is readable in light, dark and high-contrast themes |
| read_aloud | Read aloud reads the selection or from the cursor, and changes nothing on the page |
| remote_class_file | Class files from a link: unsafe fields and links are dropped |
| ribbon | The Home, Insert, Layout, Review and View tabs |
| ribbon_security | Pasting and formatting through the ribbon stays safe |
| security | Hostile pages and links: framing, passcode prompts, data leaks |
| storage_reminder | The save-to-file reminder, storage protection, and Remove my work |
| word_limits | Word limits in setup, on the page, in the PDF and in the checker; the checker's CSV file |

## Adding a suite

Copy an existing suite, keep its first two lines (they set `HERE` and `OUT`), save
files under `OUT`, and print `(bad if True): True` or `ERR [...]` for a problem;
the runner treats those, a crash, or a nonzero exit as a failure.
