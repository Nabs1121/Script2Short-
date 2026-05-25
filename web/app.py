#!/usr/bin/env python3
"""Script2Short Web UI - Local Flask Application"""

import json, os, subprocess, sys, threading, time, queue
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
VENV_PYTHON = PROJECT_ROOT / "venv" / "bin" / "python"
PYTHON_BIN = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

from flask import Flask, Response, jsonify, request, send_file, stream_with_context, render_template_string

app = Flask(__name__)
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR = Path("/tmp") / "script2short_web"
TEMP_DIR.mkdir(parents=True, exist_ok=True)
sessions = {}
sessions_lock = threading.Lock()

INDEX_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Script2Short Web UI</title>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#0f0f13;--surface:#1a1a24;--surface2:#252533;--border:#33334d;--text:#e8e8f0;--text-dim:#8888aa;--accent:#6c5ce7;--success:#00ce8a;--error:#ff4757;--font:'Inter',sans-serif}
body{font-family:var(--font);background:var(--bg);color:var(--text);padding:2rem 1rem;display:flex;justify-content:center}
.container{max-width:820px;width:100%}
header{display:flex;align-items:center;gap:1rem;margin-bottom:2rem}
header h1{font-size:1.8rem;background:linear-gradient(135deg,var(--accent),#a29bfe);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:1.5rem;margin-bottom:1.5rem}
.card h2{font-size:1rem;font-weight:600;margin-bottom:1rem;color:var(--text-dim);text-transform:uppercase}
textarea{width:100%;min-height:200px;background:var(--surface2);border:1px solid var(--border);border-radius:8px;color:var(--text);font-family:var(--font);font-size:.95rem;line-height:1.6;padding:1rem;resize:vertical}
textarea:focus{outline:none;border-color:var(--accent)}
.actions{display:flex;gap:.75rem;margin-top:1rem}
.btn{padding:.7rem 1.5rem;border-radius:8px;font-family:var(--font);font-size:.95rem;border:none;cursor:pointer;transition:all .2s}
.btn-primary{background:var(--accent);color:#fff}
.btn-primary:hover:not(:disabled){opacity:.9}
.btn-primary:disabled{opacity:.4;cursor:not-allowed}
.btn-secondary{background:var(--surface2);color:var(--text);border:1px solid var(--border)}
#progress-panel{display:none}
#progress-panel.visible{display:block}
.progress-track{background:var(--surface2);border-radius:20px;height:8px;overflow:hidden;margin-bottom:1rem}
.progress-track .fill{height:100%;width:0%;background:linear-gradient(90deg,var(--accent),#a29bfe);border-radius:20px;transition:width .4s ease}
.progress-steps{list-style:none}
.progress-steps li{display:flex;align-items:center;gap:.75rem;font-size:.9rem;color:var(--text-dim);padding:.3rem 0}
.progress-steps li .icon{width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:.7rem;background:var(--surface2);border:1px solid var(--border)}
.progress-steps li.active .icon{background:var(--accent);border-color:var(--accent);color:#fff;animation:pulse 1.2s infinite}
.progress-steps li.active{color:var(--text)}
.progress-steps li.done .icon{background:var(--success);border-color:var(--success);color:#fff}
.progress-steps li.done{color:var(--success)}
.progress-steps li.error .icon{background:var(--error);border-color:var(--error);color:#fff}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.6}}
.log-area{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:.8rem 1rem;font-family:monospace;font-size:.8rem;color:var(--text-dim);max-height:180px;overflow-y:auto;margin-top:1rem;white-space:pre-wrap}
#result-panel{display:none}
#result-panel.visible{display:block}
.video-wrapper{width:100%;max-width:405px;margin:0 auto;background:#000;border-radius:8px;overflow:hidden}
.video-wrapper video{width:100%;display:block}
.result-actions{display:flex;gap:.75rem;margin-top:1rem;justify-content:center}
.error-banner{background:rgba(255,71,87,.1);border:1px solid var(--error);border-radius:8px;padding:1rem;color:var(--error);margin-top:1rem;display:none}
.error-banner.visible{display:block}
.examples{display:flex;gap:.5rem;flex-wrap:wrap;margin-top:.75rem}
.examples .pill{background:var(--surface2);border:1px solid var(--border);border-radius:20px;padding:.3rem 1rem;font-size:.8rem;cursor:pointer;color:var(--text-dim)}
.examples .pill:hover{border-color:var(--accent);color:var(--text)}
</style>
</head>
<body>
<div class="container">
<header><h1>Script2Short</h1><span style="font-size:.7rem;background:var(--surface2);color:var(--text-dim);padding:.2rem .7rem;border-radius:20px;border:1px solid var(--border)">Web UI</span></header>

<div class="card">
<h2>Script</h2>
<textarea id="script-input" placeholder="Write your script here...&#10;Use --- to separate beats.&#10;&#10;Example:&#10;Did you know that honey never spoils?&#10;---&#10;Focus on quality, not speed."></textarea>
<div class="examples">
<span class="pill" onclick="loadExample('honey')">Honey fact</span>
<span class="pill" onclick="loadExample('ocean')">Ocean facts</span>
<span class="pill" onclick="loadExample('startup')">Startup tip</span>
</div>
<div class="actions">
<button class="btn btn-primary" id="btn-generate" onclick="generate()">Generate Video</button>
<button class="btn btn-secondary" onclick="clearAll()">Clear</button>
</div>
</div>

<div class="card" id="progress-panel">
<h2>Progress</h2>
<div class="progress-track"><div class="fill" id="progress-fill"></div></div>
<ul class="progress-steps" id="progress-steps">
<li data-step="parse"><span class="icon">1</span> Parsing script into beats</li>
<li data-step="voiceover"><span class="icon">2</span> Generating voiceover audio</li>
<li data-step="visuals"><span class="icon">3</span> Fetching matching visuals</li>
<li data-step="assemble"><span class="icon">4</span> Assembling final video</li>
<li data-step="done"><span class="icon">&#10003;</span> Complete</li>
</ul>
<div class="log-area" id="log-area"></div>
<div class="error-banner" id="error-banner"></div>
</div>

<div class="card" id="result-panel">
<h2>Result</h2>
<div class="video-wrapper"><video id="video-preview" controls playsinline></video></div>
<div class="result-actions">
<a class="btn btn-primary" id="download-link" download>Download MP4</a>
<button class="btn btn-secondary" onclick="resetAll()">New Video</button>
</div>
</div>
</div>

<script>
var EXAMPLES = {
honey: "Did you know that honey never spoils?\\nArchaeologists have found edible honey in ancient Egyptian tombs, over 3,000 years old.\\n---\\nModern business owners are catching on to this timeless principle.\\nThey are building companies that last for generations.\\n---\\nHere is the real secret: focus on quality, not speed.\\nCreate something that outlasts you.\\n---\\nThe best time to start was yesterday.\\nThe second best time is right now.",
ocean: "The ocean covers more than 70% of our planet\'s surface.\\nYet we have explored less than 20% of it.\\n---\\nEvery day, scientists discover new species in the deep sea.\\nCreatures that glow in the dark, live under extreme pressure, and defy imagination.\\n---\\nThe ocean produces over half of the world\'s oxygen.\\nEvery breath you take, the ocean helped make possible.\\n---\\nProtecting our oceans means protecting ourselves.\\nStart small: reduce plastic, support sustainable seafood.",
startup: "Most startups fail not because of bad ideas.\\nThey fail because they build something nobody wants.\\n---\\nThe cure is simple: talk to your customers.\\nBefore writing code, before raising money, before building a team.\\n---\\nAsk them what hurts. Find the pain that keeps them up at night.\\nThen build the simplest possible solution.\\n---\\nLaunch fast, listen closely, iterate constantly.\\nThat is the only playbook that works."
};
var es = null;

function loadExample(k) {
var t = document.getElementById('script-input');
if (EXAMPLES[k]) t.value = EXAMPLES[k];
}

function clearAll() {
document.getElementById('script-input').value = '';
resetProgress();
}

function resetProgress() {
document.getElementById('progress-panel').classList.remove('visible');
document.getElementById('progress-fill').style.width = '0%';
var items = document.querySelectorAll('#progress-steps li');
for (var i = 0; i < items.length; i++) { items[i].classList.remove('active','done','error'); }
document.getElementById('log-area').textContent = '';
document.getElementById('error-banner').classList.remove('visible');
}

function resetAll() {
document.getElementById('result-panel').classList.remove('visible');
resetProgress();
document.getElementById('script-input').value = '';
document.getElementById('script-input').focus();
}

function setStep(step, status) {
var li = document.querySelector('#progress-steps li[data-step="'+step+'"]');
if (li) { li.classList.remove('active','done','error'); li.classList.add(status); }
}

function generate() {
var script = document.getElementById('script-input').value.trim();
if (!script) { alert('Enter a script first!'); return; }
resetProgress();
document.getElementById('result-panel').classList.remove('visible');
document.getElementById('progress-panel').classList.add('visible');
document.getElementById('btn-generate').disabled = true;
document.getElementById('btn-generate').textContent = 'Generating...';
setStep('parse','active');
document.getElementById('log-area').textContent += 'Starting pipeline...\\n';
var xhr = new XMLHttpRequest();
xhr.open('POST','/generate',true);
xhr.setRequestHeader('Content-Type','application/x-www-form-urlencoded');
xhr.onload = function() {
if (xhr.status == 200) {
var d = JSON.parse(xhr.responseText);
if (d.error) { showError(d.error); return; }
connectSSE(d.session_id);
} else { showError('Failed to start'); }
};
xhr.onerror = function() { showError('Network error'); };
xhr.send('script='+encodeURIComponent(script));
}

function connectSSE(sid) {
if (es) es.close();
es = new EventSource('/progress/'+sid);
es.onmessage = function(e) {
try {
var msg = JSON.parse(e.data);
if (msg.type == 'heartbeat') return;
if (msg.type == 'log') {
var log = document.getElementById('log-area');
log.textContent += msg.data + '\\n';
log.scrollTop = log.scrollHeight;
var t = msg.data;
if (t.includes('Step 1')||t.includes('Parsing')) { resetStepStates(); setStep('parse','active'); }
if (t.includes('Step 2')||t.includes('voiceover')||t.includes('Generating voice')) { setStep('parse','done'); setStep('voiceover','active'); }
if (t.includes('Step 3')||t.includes('visuals')||t.includes('Fetching')) { setStep('voiceover','done'); setStep('visuals','active'); }
if (t.includes('Step 4')||t.includes('Assembl')) { setStep('visuals','done'); setStep('assemble','active'); }
if (t.includes('Pipeline complete')||t.includes('Done')) { setStep('assemble','done'); setStep('done','active'); }
var f = document.getElementById('progress-fill');
if (t.includes('Step 1')) f.style.width = '25%';
else if (t.includes('Step 2')) f.style.width = '50%';
else if (t.includes('Step 3')) f.style.width = '75%';
else if (t.includes('Step 4')) f.style.width = '90%';
else if (t.includes('Pipeline complete')||t.includes('Done')) f.style.width = '100%';
}
if (msg.type == 'complete') {
setStep('assemble','done'); setStep('done','done');
document.getElementById('progress-fill').style.width = '100%';
showResult(msg.data); closeSSE();
}
if (msg.type == 'error') { setStep('done','error'); showError(msg.data); closeSSE(); }
} catch(ex) {}
};
es.onerror = function() { closeSSE(); };
}

function resetStepStates() {
var items = document.querySelectorAll('#progress-steps li');
for (var i = 0; i < items.length; i++) { items[i].classList.remove('active','done','error'); }
}

function showResult(data) {
document.getElementById('result-panel').classList.add('visible');
var v = document.getElementById('video-preview');
v.src = data.preview_url || '/preview/'+data.filename;
v.load();
var dl = document.getElementById('download-link');
dl.href = data.download_url || '/output/'+data.filename;
dl.download = data.filename || 'video.mp4';
document.getElementById('result-panel').scrollIntoView({behavior:'smooth',block:'start'});
}

function showError(m) {
var b = document.getElementById('error-banner');
b.textContent = typeof m == 'string' ? m : JSON.stringify(m);
b.classList.add('visible');
setStep('done','error');
closeSSE();
}

function closeSSE() {
if (es) { es.close(); es = null; }
document.getElementById('btn-generate').disabled = false;
document.getElementById('btn-generate').textContent = 'Generate Video';
}
</script>
</body>
</html>"""

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route("/generate", methods=["POST"])
def generate():
    script_text = request.form.get("script", "").strip()
    if not script_text:
        return jsonify({"error": "Script text is required"}), 400
    import hashlib
    sid = hashlib.md5(script_text.encode()).hexdigest()[:8] + "_" + str(int(time.time()))
    with sessions_lock:
        sessions[sid] = {"queue": queue.Queue(), "status": "running", "result": None}
    t = threading.Thread(target=_run, args=(sid, script_text), daemon=True)
    t.start()
    return jsonify({"session_id": sid, "status": "started"})

@app.route("/progress/<sid>")
def progress(sid):
    def gen():
        q = None
        with sessions_lock:
            if sid in sessions:
                q = sessions[sid]["queue"]
        if q is None:
            yield "data: %s\n\n" % json.dumps({"type": "error", "data": "Session not found"})
            return
        while True:
            try:
                msg = q.get(timeout=2.0)
                if msg.get("type") == "close":
                    break
                yield "data: %s\n\n" % json.dumps(msg)
                if msg.get("type") in ("complete", "error"):
                    continue
            except queue.Empty:
                yield "data: %s\n\n" % json.dumps({"type": "heartbeat"})
        with sessions_lock:
            res = sessions.get(sid, {}).get("result")
        if res:
            yield "data: %s\n\n" % json.dumps({"type": "final", "data": res})
        yield "data: %s\n\n" % json.dumps({"type": "close"})
    return Response(stream_with_context(gen()), mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"})

@app.route("/output/<filename>")
def serve_output(filename):
    from werkzeug.utils import secure_filename
    safe = secure_filename(filename)
    fp = OUTPUT_DIR / safe
    if fp.exists():
        return send_file(str(fp), mimetype="video/mp4", as_attachment=True)
    return jsonify({"error": "File not found"}), 404

@app.route("/preview/<filename>")
def preview(filename):
    from werkzeug.utils import secure_filename
    safe = secure_filename(filename)
    fp = OUTPUT_DIR / safe
    if fp.exists():
        return send_file(str(fp), mimetype="video/mp4")
    return jsonify({"error": "File not found"}), 404

def _run(sid, script_text):
    q = None
    with sessions_lock:
        if sid not in sessions:
            return
        q = sessions[sid]["queue"]
    try:
        sp = TEMP_DIR / ("%s.txt" % sid)
        sp.write_text(script_text, encoding="utf-8")
        cmd = [PYTHON_BIN, str(PROJECT_ROOT / "run.py"), "--script", str(sp), "--no-cache"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                cwd=str(PROJECT_ROOT), text=True, bufsize=1)
        for line in iter(proc.stdout.readline, ""):
            line = line.rstrip("\n")
            if line:
                q.put({"type": "log", "data": line})
        proc.stdout.close()
        rc = proc.wait()
        if rc != 0:
            q.put({"type": "error", "data": "Pipeline failed (exit code %d)" % rc})
            q.put({"type": "close"})
            return
        files = sorted(OUTPUT_DIR.glob("*.mp4"), key=os.path.getmtime, reverse=True)
        if not files:
            q.put({"type": "error", "data": "No MP4 output produced"})
            q.put({"type": "close"})
            return
        f = files[0]
        result = {"filename": f.name, "preview_url": "/preview/"+f.name, "download_url": "/output/"+f.name, "path": str(f)}
        with sessions_lock:
            if sid in sessions:
                sessions[sid]["result"] = result
                sessions[sid]["status"] = "complete"
        q.put({"type": "complete", "data": result})
        q.put({"type": "close"})
    except Exception as e:
        import traceback
        q.put({"type": "error", "data": "%s: %s" % (type(e).__name__, e)})
        q.put({"type": "close"})
    finally:
        tp = TEMP_DIR / ("%s.txt" % sid)
        if tp.exists():
            try: tp.unlink()
            except: pass

if __name__ == "__main__":
    import webbrowser
    port = int(os.getenv("PORT", "5050"))
    def _open(): time.sleep(1.5); webbrowser.open("http://localhost:%d" % port)
    threading.Thread(target=_open, daemon=True).start()
    print("Script2Short Web UI - http://localhost:%d" % port)
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
