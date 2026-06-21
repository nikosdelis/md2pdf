#!/usr/bin/env python3
"""md2pdf - tiny local web app to turn Markdown into a PDF.

Run:  python3 app.py
Then your browser opens. Paste markdown or drop a .md file, click "Download PDF",
and choose "Save as PDF" in the print dialog.

Stdlib only. No installs. Works offline.
"""
import http.server
import socketserver
import threading
import webbrowser

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>document</title>
<style>
  :root { --bg:#f6f7f9; --panel:#fff; --border:#e1e4e8; --accent:#2563eb; --text:#1f2328; }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: var(--text); background: var(--bg); display: flex; flex-direction: column; }

  header { display: flex; align-items: center; gap: 12px; padding: 10px 16px; background: var(--panel); border-bottom: 1px solid var(--border); flex: 0 0 auto; }
  header h1 { font-size: 15px; margin: 0; font-weight: 600; }
  header .spacer { flex: 1; }
  header label { font-size: 13px; color: #57606a; }
  header input[type=text] { font-size: 13px; padding: 5px 8px; border: 1px solid var(--border); border-radius: 6px; width: 160px; }
  header button { font-size: 13px; font-weight: 600; padding: 7px 14px; border: 0; border-radius: 6px; background: var(--accent); color: #fff; cursor: pointer; }
  header button:hover { background: #1d4ed8; }
  header .hint { font-size: 12px; color: #8b949e; }

  main { flex: 1 1 auto; display: flex; min-height: 0; }
  .pane { flex: 1 1 50%; min-width: 0; display: flex; flex-direction: column; }
  .pane.editor { border-right: 1px solid var(--border); }
  .pane > .pane-title { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: #8b949e; padding: 8px 16px; background: var(--panel); border-bottom: 1px solid var(--border); }
  textarea { flex: 1; width: 100%; border: 0; resize: none; padding: 16px; font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace; font-size: 13px; line-height: 1.55; outline: none; }
  .preview-scroll { flex: 1; overflow: auto; background: var(--panel); }

  /* drop overlay */
  #drop { position: fixed; inset: 0; background: rgba(37,99,235,.12); border: 4px dashed var(--accent); display: none; align-items: center; justify-content: center; font-size: 22px; font-weight: 600; color: var(--accent); z-index: 50; pointer-events: none; }
  body.dragging #drop { display: flex; }

  /* rendered markdown styles (also used for print) */
  .markdown-body { max-width: 820px; margin: 0 auto; padding: 32px 40px; line-height: 1.6; font-size: 15px; color: #1f2328; }
  .markdown-body:empty::before { content: "Preview appears here \2014 paste markdown on the left or drop a .md file."; color: #b0b6bd; }
  .markdown-body h1, .markdown-body h2 { border-bottom: 1px solid #eaecef; padding-bottom: .3em; }
  .markdown-body h1 { font-size: 1.9em; margin: .4em 0 .6em; }
  .markdown-body h2 { font-size: 1.5em; margin: 1.3em 0 .5em; }
  .markdown-body h3 { font-size: 1.25em; margin: 1.2em 0 .4em; }
  .markdown-body h4 { font-size: 1.05em; margin: 1.1em 0 .4em; }
  .markdown-body p { margin: .7em 0; }
  .markdown-body a { color: var(--accent); text-decoration: none; }
  .markdown-body a:hover { text-decoration: underline; }
  .markdown-body code { background: rgba(175,184,193,.2); padding: .2em .4em; border-radius: 4px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: .88em; }
  .markdown-body pre { background: #f6f8fa; padding: 14px 16px; border-radius: 6px; overflow: auto; line-height: 1.45; }
  .markdown-body pre code { background: none; padding: 0; font-size: .85em; }
  .markdown-body blockquote { margin: .8em 0; padding: 0 1em; color: #57606a; border-left: 4px solid #d0d7de; }
  .markdown-body ul, .markdown-body ol { padding-left: 1.6em; margin: .6em 0; }
  .markdown-body li { margin: .2em 0; }
  .markdown-body table { border-collapse: collapse; margin: 1em 0; display: block; overflow: auto; }
  .markdown-body th, .markdown-body td { border: 1px solid #d0d7de; padding: 6px 12px; }
  .markdown-body th { background: #f6f8fa; font-weight: 600; }
  .markdown-body img { max-width: 100%; }
  .markdown-body hr { border: 0; border-top: 1px solid #d0d7de; margin: 1.5em 0; }

  @media print {
    @page { margin: 18mm 16mm; }
    html, body { height: auto; background: #fff; }
    header, .pane.editor, .pane-title, #drop { display: none !important; }
    main { display: block; }
    .pane.preview, .preview-scroll, .markdown-body { display: block; overflow: visible; }
    .markdown-body { max-width: none; margin: 0; padding: 0; }
    .markdown-body pre, .markdown-body blockquote, .markdown-body table, .markdown-body img { page-break-inside: avoid; }
    .markdown-body h1, .markdown-body h2, .markdown-body h3 { page-break-after: avoid; }
  }
</style>
</head>
<body>
<header>
  <h1>md &rarr; pdf</h1>
  <span class="hint">paste markdown or drop a .md file</span>
  <span class="spacer"></span>
  <label>name <input id="fname" type="text" value="document"></label>
  <button id="pdf">Download PDF</button>
</header>
<main>
  <section class="pane editor">
    <div class="pane-title">Markdown</div>
    <textarea id="src" placeholder="# Hello&#10;&#10;Type or paste Markdown here..."></textarea>
  </section>
  <section class="pane preview">
    <div class="pane-title">Preview</div>
    <div class="preview-scroll"><div id="out" class="markdown-body"></div></div>
  </section>
</main>
<div id="drop">Drop .md file to load</div>

<!-- Optional: better fidelity when online. Offline -> builtin parser is used. -->
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js" onerror="window.__noMarked=1"></script>
<script>
"use strict";
// Sentinel chars for placeholders (Private Use Area: safe in JS/HTML, never in text).
var C0 = "", C1 = "", B0 = "", B1 = "";

var ta = document.getElementById('src');
var out = document.getElementById('out');
var fname = document.getElementById('fname');

function escapeHtml(s){ return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }

function inline(s){
  var codes = [];
  s = s.replace(/`([^`]+)`/g, function(m,c){ codes.push('<code>'+c+'</code>'); return C0 + (codes.length-1) + C1; });
  s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)[^)]*\)/g, '<img alt="$1" src="$2">');
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)[^)]*\)/g, '<a href="$2">$1</a>');
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/__([^_]+)__/g, '<strong>$1</strong>');
  s = s.replace(/\*([^*\s][^*]*?)\*/g, '<em>$1</em>').replace(/(^|[\s(])_([^_]+)_/g, '$1<em>$2</em>');
  s = s.replace(/~~([^~]+)~~/g, '<del>$1</del>');
  s = s.replace(/ {2,}\n/g, '<br>\n').replace(/\n/g, ' ');
  s = s.replace(new RegExp(C0 + '(\\d+)' + C1, 'g'), function(m,n){ return codes[n]; });
  return s;
}

function splitRow(l){ return l.trim().replace(/^\|/,'').replace(/\|$/,'').split('|').map(function(s){ return s.trim(); }); }
function isTableSep(l){ return /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|?\s*$/.test(l); }

function renderList(block){
  var indents = block.map(function(l){ return l.match(/^\s*/)[0].length; });
  var minIndent = Math.min.apply(null, indents);
  var itemRe = new RegExp('^\\s{' + minIndent + '}([-*+]|\\d+\\.)\\s+(.*)$');
  var ordered = new RegExp('^\\s{' + minIndent + '}\\d+\\.\\s').test(block[0]);
  var items = [], cur = null, kids = [];
  function push(){ if(cur !== null){ items.push(inline(escapeHtml(cur)) + (kids.length ? renderList(kids) : '')); } }
  for(var k=0; k<block.length; k++){
    var l = block[k];
    var m = l.match(itemRe);
    if(m){ push(); cur = m[2]; kids = []; }
    else if(cur !== null){
      if(/^\s*([-*+]|\d+\.)\s+/.test(l)) kids.push(l);
      else cur += '\n' + l.trim();
    }
  }
  push();
  var tag = ordered ? 'ol' : 'ul';
  return '<' + tag + '>' + items.map(function(x){ return '<li>' + x + '</li>'; }).join('') + '</' + tag + '>';
}

function mdToHtml(src){
  src = src.replace(/\r\n?/g, '\n');
  var blocks = [];
  src = src.replace(/```([^\n]*)\n([\s\S]*?)```/g, function(m, lang, code){
    blocks.push('<pre><code>' + escapeHtml(code.replace(/\n$/, '')) + '</code></pre>');
    return B0 + (blocks.length-1) + B1;
  });
  var phRe = new RegExp('^' + B0 + '(\\d+)' + B1 + '$');
  var lines = src.split('\n');
  var html = '', i = 0;
  while(i < lines.length){
    var line = lines[i];
    var ph = line.trim().match(phRe);
    if(ph){ html += blocks[ph[1]]; i++; continue; }
    if(/^\s*$/.test(line)){ i++; continue; }
    var h = line.match(/^(#{1,6})\s+(.*?)\s*#*$/);
    if(h){ var n = h[1].length; html += '<h'+n+'>' + inline(escapeHtml(h[2])) + '</h'+n+'>'; i++; continue; }
    if(/^\s*([-*_])\s*(\1\s*){2,}$/.test(line)){ html += '<hr>'; i++; continue; }
    if(/^\s*>/.test(line)){
      var buf = [];
      while(i < lines.length && /^\s*>/.test(lines[i])){ buf.push(lines[i].replace(/^\s*>\s?/, '')); i++; }
      html += '<blockquote>' + mdToHtml(buf.join('\n')) + '</blockquote>'; continue;
    }
    if(line.indexOf('|') >= 0 && i+1 < lines.length && isTableSep(lines[i+1])){
      var header = splitRow(line);
      var aligns = splitRow(lines[i+1]).map(function(c){ var L=c.charAt(0)===':', R=c.charAt(c.length-1)===':'; return (L&&R)?'center':R?'right':L?'left':''; });
      i += 2;
      var rows = [];
      while(i < lines.length && lines[i].indexOf('|') >= 0 && !/^\s*$/.test(lines[i])){ rows.push(splitRow(lines[i])); i++; }
      var cell = function(c, j, tag){ return '<'+tag + (aligns[j] ? ' style="text-align:'+aligns[j]+'"' : '') + '>' + inline(escapeHtml(c||'')) + '</'+tag+'>'; };
      var th = '<tr>' + header.map(function(c,j){ return cell(c,j,'th'); }).join('') + '</tr>';
      var tb = rows.map(function(r){ return '<tr>' + header.map(function(_,j){ return cell(r[j],j,'td'); }).join('') + '</tr>'; }).join('');
      html += '<table><thead>' + th + '</thead><tbody>' + tb + '</tbody></table>'; continue;
    }
    if(/^(\s*)([-*+]|\d+\.)\s+/.test(line)){
      var lb = [];
      while(i < lines.length && !/^\s*$/.test(lines[i]) &&
            (/^(\s*)([-*+]|\d+\.)\s+/.test(lines[i]) || (/^\s+\S/.test(lines[i]) && lb.length))){
        lb.push(lines[i]); i++;
      }
      html += renderList(lb); continue;
    }
    var pb = [line]; i++;
    while(i < lines.length && !/^\s*$/.test(lines[i]) && !/^(#{1,6})\s/.test(lines[i]) &&
          !/^\s*>/.test(lines[i]) && !/^\s*([-*+]|\d+\.)\s+/.test(lines[i]) &&
          !/^\s*([-*_])\s*(\1\s*){2,}$/.test(lines[i]) && !phRe.test(lines[i].trim())){
      pb.push(lines[i]); i++;
    }
    html += '<p>' + inline(escapeHtml(pb.join('\n'))) + '</p>';
  }
  return html;
}

function render(){
  var src = ta.value;
  var h;
  if(window.marked && !window.__noMarked){
    try { h = window.marked.parse(src); } catch(e){ h = mdToHtml(src); }
  } else { h = mdToHtml(src); }
  out.innerHTML = h;
}

ta.addEventListener('input', render);
fname.addEventListener('input', function(){ document.title = fname.value || 'document'; });

document.getElementById('pdf').addEventListener('click', function(){
  document.title = fname.value || 'document';
  window.print();
});

// drag & drop a file anywhere
var depth = 0;
window.addEventListener('dragenter', function(e){ e.preventDefault(); depth++; document.body.classList.add('dragging'); });
window.addEventListener('dragover', function(e){ e.preventDefault(); });
window.addEventListener('dragleave', function(e){ e.preventDefault(); depth--; if(depth <= 0) document.body.classList.remove('dragging'); });
window.addEventListener('drop', function(e){
  e.preventDefault(); depth = 0; document.body.classList.remove('dragging');
  var f = e.dataTransfer.files[0];
  if(!f) return;
  var r = new FileReader();
  r.onload = function(){
    ta.value = r.result;
    var base = f.name.replace(/\.(md|markdown|txt)$/i, '');
    if(base){ fname.value = base; document.title = base; }
    render();
  };
  r.readAsText(f);
});

render();
</script>
</body>
</html>
"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_response(204)
            self.end_headers()
            return
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def main():
    port = 8000
    httpd = None
    for p in range(8000, 8050):
        try:
            httpd = socketserver.TCPServer(("127.0.0.1", p), Handler)
            port = p
            break
        except OSError:
            continue
    if httpd is None:
        raise SystemExit("No free port in 8000-8049")
    url = "http://127.0.0.1:%d" % port
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    print("md2pdf running at %s  (press Ctrl+C to stop)" % url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
