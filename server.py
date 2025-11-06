from __future__ import annotations
from flask import Flask, request, render_template_string
import random
import string

###############################################################################
# 1. CONFIGURATION
###############################################################################

# Shared group password for the webpage (change this!)
GROUP_PASSWORD = "BalticPine-4072"

# Codebook version tag (bump when you rotate)
VERSION = "v2"

# Deterministic seed for the codebook (change to rotate the *numbers*)
# TIP: pick something memorable-but-secret for your group. Changing this rotates all codes.
CODEBOOK_SEED = "Vygandas-Group-Seed-2025-11-06"

# Character set covered by the codebook
CHARSET = (
    string.ascii_uppercase +   # A–Z
    string.ascii_lowercase +   # a–z
    string.digits +            # 0–9
    " " +                      # space
    ".,?!:;-"                  # punctuation
)

###############################################################################
# 2. BUILD CODEBOOK (deterministic, secret-seeded)
###############################################################################

def build_codebook(seed: str):
    rng = random.Random(seed)
    # Sample 70 unique 4-digit codes (1000–9999) deterministically from the seed
    pool = rng.sample(range(1000, 10000), len(CHARSET))
    codes = [str(n) for n in pool]
    symbol_to_code = {ch: code for ch, code in zip(CHARSET, codes)}
    code_to_symbol = {code: ch for ch, code in symbol_to_code.items()}
    return symbol_to_code, code_to_symbol

SYMBOL_TO_CODE, CODE_TO_SYMBOL = build_codebook(CODEBOOK_SEED)

###############################################################################
# 3. ENCODE / DECODE
###############################################################################

def encode_text(msg: str, sep_choice: str) -> str:
    sep_choice = (sep_choice or "").strip().lower()
    sep = " " if sep_choice in ("", "space", "s") else ","
    nums = []
    for ch in msg:
        if ch not in SYMBOL_TO_CODE:
            raise ValueError(f"Character {repr(ch)} not in codebook.")
        nums.append(SYMBOL_TO_CODE[ch])
    return f"{VERSION}|{sep.join(nums)}"

def decode_payload(payload: str) -> str:
    try:
        v, body = payload.split("|", 1)
    except ValueError:
        raise ValueError("Payload must look like 'vX|1234 5678 ...' (or comma-separated)")
    if v != VERSION:
        raise ValueError(f"Wrong version '{v}'. Expected '{VERSION}'.")
    sep = "," if ("," in body and " " not in body) else " "
    out = []
    for token in filter(None, body.strip().split(sep)):
        if token not in CODE_TO_SYMBOL:
            raise ValueError(f"Unknown code number: {token}")
        out.append(CODE_TO_SYMBOL[token])
    return "".join(out)

###############################################################################
# 4. WEB PAGE (mobile-friendly UI)
###############################################################################

PAGE = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Group Encoder</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font-family:system-ui,-apple-system,BlinkMacSystemFont,Arial,sans-serif;max-width:600px;margin:1rem auto;padding:0 1rem 4rem;background:#f5f7fa;color:#111}
.card{background:#fff;border-radius:12px;box-shadow:0 8px 20px rgba(0,0,0,.05);padding:1rem 1.2rem;margin-bottom:1rem}
h1{font-size:1.2rem;font-weight:600;margin:0 0 .25rem}
.small{color:#666;font-size:.8rem;line-height:1.3;margin-bottom:.5rem}
label{font-size:.9rem;font-weight:600;margin-top:.75rem;display:block}
textarea,input[type=password],input[type=text]{width:100%;box-sizing:border-box;padding:.6rem .7rem;border-radius:8px;border:1px solid #ccc;font-family:inherit;font-size:.9rem;line-height:1.4}
button{appearance:none;border:0;border-radius:8px;padding:.6rem .9rem;font-size:.9rem;font-weight:600;cursor:pointer;color:#fff;background:#2563eb;margin-top:.75rem;width:100%}
.resultbox{margin-top:.75rem;font-size:.8rem}
.resultbox textarea{font-size:.8rem;min-height:4rem;background:#f9fafb}
.err{color:#b91c1c;font-size:.85rem;margin:.5rem 0;font-weight:600}
.ok{color:#065f46;font-size:.85rem;margin:.5rem 0;font-weight:600}
.footer{text-align:center;color:#888;font-size:.7rem;margin-top:2rem;line-height:1.3}
</style>
</head>
<body>
<div class="card">
  <h1>Group Encoder ({{version}})</h1>
  <div class="small">Enter the password, choose <b>encode</b> or <b>decode</b>. Nothing is stored server-side.</div>
  {% if error %}<div class="err">{{error}}</div>{% endif %}
  {% if ok %}<div class="ok">{{ok}}</div>{% endif %}
  <form method="post">
    <label for="pw">Group password</label>
    <input type="password" id="pw" name="pw" placeholder="••••••">
    <label for="mode">Action</label>
    <input type="text" id="mode" name="mode" placeholder="encode or decode" value="{{mode or ''}}">
    <label for="text_in">Your text / payload</label>
    <textarea id="text_in" name="text_in" rows="4" placeholder="ENCODE: type normal text
DECODE: paste something like v2|1234 5678 ...">{{text_in or ''}}</textarea>
    <label for="sep">Separator (encode only)</label>
    <input type="text" id="sep" name="sep" placeholder="space or comma (default: space)" value="{{sep or ''}}">
    <button type="submit">Submit</button>
  </form>
  {% if result %}
  <div class="resultbox">
    <div class="small"><strong>Result:</strong></div>
    <textarea readonly rows="4">{{result}}</textarea>
  </div>
  {% endif %}
</div>
<div class="footer">
  <div>Version: {{version}}</div>
  <div>Rotate by changing CODEBOOK_SEED and/or VERSION.</div>
</div>
</body>
</html>
"""

###############################################################################
# 5. FLASK APP
###############################################################################

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def home():
    error = None
    ok = None
    result = None
    mode = ""
    text_in = ""
    sep = ""

    if request.method == "POST":
        pw = (request.form.get("pw") or "").strip()
        mode = (request.form.get("mode") or "").strip().lower()
        text_in = request.form.get("text_in") or ""
        sep = request.form.get("sep") or ""

        if pw != GROUP_PASSWORD:
            error = "Wrong password."
        else:
            try:
                if mode == "encode":
                    result = encode_text(text_in, sep)
                    ok = "Encoded successfully."
                elif mode == "decode":
                    result = decode_payload(text_in)
                    ok = "Decoded successfully."
                else:
                    error = "Mode must be 'encode' or 'decode'."
            except Exception as e:
                error = str(e)

    return render_template_string(
        PAGE,
        version=VERSION,
        error=error,
        ok=ok,
        result=result,
        mode=mode,
        text_in=text_in,
        sep=sep
    )

# Local test
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
