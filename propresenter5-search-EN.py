from flask import Flask, render_template_string, request, jsonify
from markupsafe import Markup
import os, xml.etree.ElementTree as ET, base64, re, platform, subprocess

app = Flask(__name__)

# 🗂 Folder with all .pro5 files (recursive)
BASE_FOLDER = os.path.join(os.getcwd(), "songs")

# -------------------------------
# 🧹 Utility: Clean RTF to plain text
# -------------------------------
def clean_rtf(rtf_text):
    text = re.sub(r"\\[a-zA-Z]+\d* ?", " ", rtf_text)
    text = re.sub(r"[{};]", " ", text)
    text = re.sub(r"(Times New Roman|Georgia|Calibri|Pallavar|Lucida Grande|Arial|Helvetica)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[-]?\d+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

# -------------------------------
# 🧾 Extract readable lyrics from ProPresenter5 (.pro5)
# -------------------------------
def extract_text_from_pro5(file_path):
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        text_blocks = []
        for elem in root.iter():
            if "RTFData" in elem.attrib:
                raw = base64.b64decode(elem.attrib["RTFData"]).decode("utf-8", errors="ignore")
                cleaned = clean_rtf(raw)
                if cleaned:
                    text_blocks.append(cleaned)
        return " ".join(text_blocks)
    except Exception as e:
        print(f"❌ Error reading {file_path}: {e}")
        return ""

# -------------------------------
# 💾 Cache all songs
# -------------------------------
SONG_CACHE = []

def load_all_songs():
    SONG_CACHE.clear()
    for root, _, files in os.walk(BASE_FOLDER):
        for file in files:
            if file.endswith(".pro5"):
                path = os.path.join(root, file)
                text = extract_text_from_pro5(path)
                if text:
                    SONG_CACHE.append({
                        "title": file,
                        "path": path,
                        "text": text
                    })
                    print(f"🎵 {file} → {len(text)} chars extracted")
    print(f"✅ Loaded {len(SONG_CACHE)} songs.")

# -------------------------------
# 🖥️ Open file in Finder / Explorer
# -------------------------------
def open_file(filepath):
    system = platform.system()
    try:
        print(f"🗂 Opening file for system={system}: {filepath}")
        if system == "Darwin":  # macOS
            subprocess.Popen(["open", "-R", filepath])
        elif system == "Windows":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(filepath)])
        elif system == "Linux":
            subprocess.Popen(["xdg-open", os.path.dirname(filepath)])
        else:
            print("Unsupported OS:", system)
    except Exception as e:
        print("Error opening file:", e)

@app.route("/open_file", methods=["POST"])
def open_file_route():
    payload = request.get_json(silent=True) or {}
    filepath = payload.get("path")
    print("🔍 Open request for:", filepath)
    if filepath and os.path.exists(filepath):
        open_file(filepath)
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "File not found"}), 404

# -------------------------------
# 🎨 HTML Template (Revamped UI - Dark Mode/High-Contrast)
# -------------------------------
TEMPLATE = """
<html>
<head>
  <title>🎵 ProPresenter Song Search</title>
  <style>
    /* 
     * 🎨 High-Contrast Dark Mode Design System 
     * Console/Terminal-Inspired 
     */
    :root {
      --color-bg-dark: #1a2329;
      --color-bg-card: #1e1e1e;
      --color-accent: #00e5e6;
      --color-text-main: #f0f0f0;
      --color-text-muted: #84a98c;
      --color-highlight: #fffd3b;
      --color-border: #333333;
      --font-mono: "SFMono-Regular", Consolas, "Liberation Mono", Courier, monospace;
      --border-radius: 4px;
    }

    body { 
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; 
        margin: 0; 
        padding: 40px 20px;
        background: var(--color-bg-dark); 
        color: var(--color-text-main);
        display: flex;
        flex-direction: column;
        align-items: center;
    }
    .container {
        width: 100%;
        max-width: 900px; /* Slightly wider container */
    }
    
    /* 🔎 Header & Search Bar */
    h2 { 
        text-align: center; 
        color: var(--color-accent);
        margin-bottom: 30px; 
        font-size: 2em;
        letter-spacing: 1px;
    }
    form {
        display: flex;
        gap: 10px;
        margin-bottom: 40px;
        border: 2px solid var(--color-accent);
        border-radius: var(--border-radius);
        padding: 5px; /* Visual padding for the command line look */
    }
    input[name="q"] { 
        flex-grow: 1;
        padding: 12px 15px;
        border: none;
        background: var(--color-bg-dark); 
        color: var(--color-text-main);
        font-size: 16px;
    }
    input[name="q"]:focus {
        outline: none;
    }
    
    /* 🖱️ Buttons */
    button { 
        padding: 10px 20px; 
        cursor: pointer; 
        border: none;
        border-radius: var(--border-radius);
        background: var(--color-accent);
        color: var(--color-bg-dark);
        font-weight: bold;
        transition: background-color 0.1s, transform 0.1s;
        white-space: nowrap;
        text-transform: uppercase;
    }
    button:hover {
        background: #00b359; /* Slightly darker green */
    }
    
    /* 📄 Results */
    h3 {
        margin-top: 0;
        padding-bottom: 10px;
        border-bottom: 1px dashed var(--color-border);
        font-size: 1.2em;
        font-weight: 500;
        color: var(--color-text-main);
    }
    .song { 
        background: var(--color-bg-card); 
        padding: 20px; 
        margin-top: 15px;
        border-left: 5px solid var(--color-border); /* Focus line */
        border-radius: var(--border-radius); 
        transition: border-left 0.2s;
        
        display: grid;
        grid-template-areas:
            "title button"
            "path path"
            "preview preview";
        grid-template-columns: 1fr auto;
        gap: 8px;
    }
    .song:hover {
        border-left: 5px solid var(--color-accent); /* Hover attention */
    }
    
    .song-title {
        grid-area: title;
        font-size: 1.4em;
        font-weight: 600;
        color: var(--color-accent);
        margin-bottom: 5px;
    }
    .song-path {
        grid-area: path;
        color: var(--color-text-muted); 
        font-size: 0.9em; 
        margin-top: 0; 
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        font-family: var(--font-mono);
    }
    .song-preview {
        grid-area: preview;
        line-height: 1.6;
        margin-top: 10px;
        padding: 10px;
        background: #191919;
        border-radius: var(--border-radius);
        font-family: var(--font-mono);
        font-size: 0.9em;
    }
    
    .open-button {
        grid-area: button;
        padding: 6px 15px;
        font-size: 0.9em;
        color: var(--color-bg-dark);
        background: var(--color-accent);
    }
    
    /* 🔆 Highlighted Text */
    mark { 
        background: var(--color-highlight); 
        color: var(--color-bg-dark); /* Ensure text is readable over yellow */
        padding: 1px 4px; 
        border-radius: 2px; 
        font-weight: bold;
    }
    
    /* 🚫 No Results */
    .no-results {
        text-align: center;
        padding: 30px;
        color: var(--color-text-muted);
        border: 1px solid var(--color-border);
        border-radius: var(--border-radius);
        margin-top: 20px;
        font-family: var(--font-mono);
    }
  </style>
</head>
<body>
  <div class="container">
    <h2>🎵 PROPRESENTER SONG SEARCH</h2>
    <form action="/search">
      <input name="q" placeholder="ENTER SEARCH QUERY..." value="{{query}}" autofocus>
      <button>SEARCH</button>
    </form>

    {% if results is defined %}
      <h3>MATCHES FOR: "{{query}}" ({{results | length}} results)</h3>
      {% if results %}
        {% for r in results %}
          <div class="song">
            <span class="song-title">{{r.title}}</span>
            <button class="open-button" onclick="openFile('{{r.path}}')">🗂 OPEN FOLDER</button>
            <small class="song-path">{{r.path}}</small>
            <p class="song-preview">{{r.preview | safe}}</p>
          </div>
        {% endfor %}
      {% else %}
        <p class="no-results">NO MATCHES FOUND FOR "{{query}}".</p>
      {% endif %}
    {% endif %}
  </div>

  <script>
  async function openFile(path) {
    console.log("Requesting open:", path);
    try {
      const res = await fetch("/open_file", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path })
      });
      const data = await res.json();
      if (!data.ok) alert("⚠️ Could not open file: " + (data.error || "Unknown error"));
    } catch (err) {
      alert("❌ Error: " + err);
    }
  }
  </script>
</body>
</html>
"""

# -------------------------------
# 🔍 Routes
# -------------------------------
@app.route("/")
def index():
    return render_template_string(TEMPLATE, query="", results=[])

@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    results = []

    if q:
        q_lower = q.lower()
        for song in SONG_CACHE:
            text_lower = song["text"].lower()
            if q_lower in text_lower:
                i = text_lower.find(q_lower)
                start, end = max(0, i - 40), i + len(q) + 120
                preview = song["text"][start:end]
                highlighted = re.sub(
                    re.escape(q), f"<mark>{q}</mark>", preview, flags=re.IGNORECASE
                )
                results.append({
                    "title": song["title"],
                    "path": song["path"],
                    "preview": Markup(highlighted + "...")
                })

    return render_template_string(TEMPLATE, results=results, query=q)

# -------------------------------
# 🚀 Run
# -------------------------------
if __name__ == "__main__":
    load_all_songs()
    app.run(debug=True)
