# Your part

*Written 2026-12-19 by Claude, for Austin. This is the hand-back: what only you can
do from here, in the order I would do it.*

*Status, 2026-12-21: published 2026-12-19; the repository is public on GitHub. This page is
the hand-back as it was; the open items are kept up to date in one place,
[`PUBLISH.md`](../PUBLISH.md) under "Still open".*

The code is finished and tested. What is left is everything that needs the
person whose project it is: checking my guesses against your memory, deciding
what happens to it, and telling the story.

## 1. Check it (about 20 minutes)

*You reported on 2026-12-19 that you had checked the work to your satisfaction.*

- [ ] **Look at the result.** Open [`3_latex/document.pdf`](../3_latex/document.pdf).
      Five tables, four pages. Is that what you were trying to build in 2022?
- [ ] **Compile it on a real LaTeX.** I compiled with a TeX I assembled in a temp
      folder, which only has bitmap fonts. Upload the contents of `3_latex/` to
      Overleaf, or on a machine with TeX Live:
      `python autotables.py pdf`
      Expect 4 pages and no errors. If it fails, the last 3,000 characters of the
      log are printed.
- [ ] **Run the tests yourself.**
      `python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest`
      Expect `63 passed`, or `57 passed, 6 skipped` without LaTeX. (A `.venv` I
      made is already in the folder; delete it or use it.)
- [ ] **Read the diff of your own code.** I kept 70% of `latex_tools.py` line for
      line, and every function name.
      `diff -u archive/2022-original/latex_tools.py tools_latex.py | less`
      The question is not "is it correct", the tests cover that. It is "is this
      still mine?" If a change reads like someone else's taste, say so.
- [ ] **Try it on a real spreadsheet.** The sample data is invented. One real
      workbook of yours will find things forty invented rows did not.

## 2. Correct my guesses (done)

I worked from the files alone. These are the places where I inferred something
only you know. Each is marked as an inference where it appears; fix them in
[01-PROJECT-HISTORY.md](01-PROJECT-HISTORY.md) before anything is published.

| My guess | Where | Your answer (2026-12-19) |
|---|---|---|
| Built for writing long technical documents at work, against a private document class | History §1 | **Yes.** Mostly test plans and test reports, in a required house table style. You would have used `booktabs` if you could |
| Written in Spyder on Windows | History §1 | **Spyder, yes.** Windows, probably |
| June 3rd 2022 was the last day of real work | History §2 | **Matches** your memory of the timeline |
| It stopped because it already worked for you, and the rest was polish for other people | History §3 | **Partly.** You meant to polish it and write a post, never did, and another Python + LaTeX project took your attention |
| `color` / `color_remove_text` map *cell text → colour*, the second one blanking the text (for status blocks) | Plan, judgment calls | Seems right; not a clear memory |
| `rotatepage` in your class rotated the page in the PDF viewer | `autotables.sty` | Seems right; not a clear memory |
| Treating a lone `-` as a blank cell was deliberate | `tools_latex.NA_VALUES` | Seems right; not a clear memory |
| The `[H]` on `longtable` was habit rather than something your class gave meaning to | Plan, judgment calls | **Yes, you think.** Habit picked up from a senior colleague's copy-pasted tables |

The history document has been updated with these. Three rows are "seems right"
rather than confirmed, and the documents say so wherever they rely on them.

You don't have the class file any more, so the generated tables cannot be checked
against it. `autotables.sty` is a reconstruction from the comments in your code. It
compiles, and the 2022 tables compile with it, which is as much as can be shown.

## 3. Decide

These are yours, and I have deliberately not done any of them.

- [x] **Version control.** Done on 2026-12-19 at your request. The folder is a git
      repository on branch `main`: the 2022 original is the first commit, the
      completion the second, then the licence and your corrections. There is no
      remote and nothing has been pushed. *(Superseded: pushed to a public GitHub
      repository on 2026-12-19.)*
- [x] **Privacy check before publishing.** Done on 2026-12-19 at your request, in the
      archive as well as the live files:
      your name is out of every code header; the private class name is replaced
      with `myreportclass`; and the Excel workbooks no longer carry an author, the
      path they were last saved to (which named an employer and a work account),
      or printer settings. The git history was recreated so none of it is in any
      commit. A scan of every file, including inside the workbooks, finds no
      trace. Still there by design: your name as git commit author, and "Austin"
      in these documents. The sample data itself is all invented.
- [x] **A licence.** MIT, added on 2026-12-19 at your request. The copyright line
      in `LICENSE` uses your first name only; change it if you want your full name.
- [x] **A name.** `xl2longtable`, chosen on 2026-12-19. The runner and the LaTeX
      package keep their names (`autotables.py`, `autotables.sty`).
- [x] **A home, for now.** Moved on 2026-12-19 to
      `projects/000 - preparing to publish/xl2longtable`, to wait there with other
      finished projects and be published as a batch. [`PUBLISH.md`](../PUBLISH.md)
      at the root lists what is still open and what the batch step needs to know.
      *(Superseded: that holding folder is gone; the project now lives in
      `2026-claude-experiments/xl2longtable`.)*
- [x] **Where it goes:** both, decided 2026-12-19. The code is public on GitHub and the
      project has a page at https://earth2austin.com/projects/xl2longtable.html.

## 4. Write the parts of the story that are yours

The essay draft is a full draft. (It was `04-BLOG-DRAFT.md` in this folder; on
2026-12-19 it moved to the website's own folder as an unpublished draft, so that the
public repository does not carry an unfinished essay with gaps in it. Since
2026-12-20 it is part of the project page itself, in parts only the website's
local preview shows.) I wrote everything I could
vouch for: what was in the folder, what I did, what went wrong. I left marked
gaps for everything I could not know, and I have not put feelings or memories in
your mouth. The gaps are the post. Mostly they are:

- Why you started this, and what the tables were for.
- What it was like to stop, and to have a folder called "on hold".
- What you expected when you typed the prompt, and what you thought when you
  opened the result.
- Whether it is still your project. You are the only one who can answer that, and
  it is the question a reader will most want answered.

## What I did not touch

- Nothing outside this folder was modified. No system packages were installed.
- During the first session no git commands were run. The repository was created
  afterwards, when you asked for it. Nothing has been uploaded, published or sent
  anywhere.
- Two things were downloaded: the Python packages in `.venv/` (pandas, openpyxl,
  pytest, from PyPI), and Ubuntu's TeX Live packages, into a temporary folder
  outside the project, used only to compile the sample document.
- `archive/2022-original/` is your project as I found it, apart from the
  redactions above. A test checks its checksums on every run.
