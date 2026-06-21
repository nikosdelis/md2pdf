# md2pdf

A tiny, local web app that turns **Markdown into a PDF**. Paste markdown or drop a
`.md` file, see a live preview, and download a PDF.

- **One command to run** — `python3 app.py`
- **Zero dependencies** — Python standard library only (no `pip`, no `npm`)
- **Works offline** — markdown parser is bundled in the page
- **No data leaves your machine** — everything runs locally in your browser

## Run

```sh
python3 app.py
```

Your browser opens automatically at `http://127.0.0.1:8000`. Press `Ctrl+C` to stop.

> Requires Python 3 — preinstalled on macOS and most Linux distributions.

## Use

1. **Paste** Markdown into the left pane, **or drop a `.md` file** anywhere on the window.
2. The right pane shows a live preview.
3. Set the file name, click **Download PDF**, and choose **"Save as PDF"** in the
   print dialog.

The PDF is produced by your browser's built-in print-to-PDF — that's what keeps this
tool dependency-free. Every modern browser on macOS and Linux supports it.

## Supported Markdown

Headings, **bold**, *italic*, ~~strikethrough~~, `inline code`, fenced code blocks,
links, images, ordered/unordered lists (nested), blockquotes, tables, and horizontal
rules.

When online, the app uses [marked](https://marked.js.org/) (loaded from a CDN) for the
best fidelity. Offline, it falls back to a compact built-in parser.

## How it works

`app.py` is a single file: a standard-library HTTP server that serves one
self-contained HTML page. Markdown is rendered to HTML in the browser; the PDF comes
from the browser's print dialog. No build step, no external services.

## License

[MIT](LICENSE)
