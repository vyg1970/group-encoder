from __future__ import annotations
from flask import Flask, request, render_template_string
import json

###############################################################################
# 1. CONFIGURATION
###############################################################################

# Shared group password – everyone must enter this on the web page
GROUP_PASSWORD = "EagleMountain2025"   # ← change this if you want a different secret

# Secret numeric codebook (full JSON table)
# This covers:
# - Uppercase A–Z
# - Lowercase a–z
# - Digits 0–9
# - Space + punctuation: . , ? ! : ; -
#
# Version is "v1". When you want to rotate to a new mapping later,
# you'd generate a new table (v2), update CODEBOOK_JSON, and tell the group
# "we now use v2".
CODEBOOK_JSON = r"""
{"version":"v1","symbol_to_code":{"A":"7820","B":"8334","C":"5829","D":"6419","E":"5836","F":"1475","G":"3205","H":"9891","I":"1672","J":"3610","K":"2926","L":"8134","M":"8867","N":"7488","O":"8463","P":"3984","Q":"3716","R":"4749","S":"5458","T":"6604","U":"1287","V":"9218","W":"9501","X":"4290","Y":"2434","Z":"4775","a":"1907","b":"6229","c":"4785","d":"8425","e":"6176","f":"1279","g":"6567","h":"8262","i":"7806","j":"7951","k":"9950","l":"4564","m":"5471","n":"1409","o":"8870","p":"2187","q":"4276","r":"1170","s":"9158","t":"6400","u":"4762","v":"1482","w":"5450","x":"1891","y":"4066","z":"2149","0":"1920","1":"6623","2":"7081","3":"9465","4":"3431","5":"4466","6":"8930","7":"2789","8":"6000","9":"9114"," ":"7007",".":"1775",",":"5322","?":"6453","!":"3799",":":"3115",";":"9027","-":"5544"},"code_to_symbol":{"7820":"A","8334":"B","5829":"C","6419":"D","5836":"E","1475":"F","3205":"G","9891":"H","1672":"I","3610":"J","2926":"K","8134":"L","8867":"M","7488":"N","8463":"O","3984":"P","3716":"Q","4749":"R","5458":"S","6604":"T","1287":"U","9218":"V","9501":"W","4290":"X","2434":"Y","4775":"Z","1907":"a","6229":"b","4785":"c","8425":"d","6176":"e","1279":"f","6567":"g","8262":"h","7806":"i","7951":"j","9950":"k","4564":"l","5471":"m","1409":"n","8870":"o","2187":"p","4276":"q","1170":"r","9158":"s","6400":"t","4762":"u","1482":"v","5450":"w","1891":"x","4066":"y","2149":"z","1920":"0","6623":"1","7081":"2","9465":"3","3431":"4","4466":"5","8930":"6","2789":"7","6000":"8","9114":"9","7007":" ","1775":".","5322":",","6453":"?","3799":"!","3115":":","9027":";","5544":"-"}}
"""

###############################################################################
# 2. LOAD CODEBOOK INTO MEMORY
###############################################################################

data = json.loads(CODEBOOK_JSON.strip())
VERSION = data["version"]
SYMBOL_TO_CODE = {k: str(v) for k, v in data["symbol_to_code"].items()}
CODE_TO_SYMBOL = {k: str(v) for k, v in data["code_to_symbol"].items()}

###############################################################################
# 3. ENCODE / DECODE FUNCTIONS
###############################################################################

def encode_text(msg: str, sep_choice: str) -> str:
    """
    msg        : plaintext like "Meet me at 20:00!"
    sep_choice : user chooses "space" or "comma" for separating codes
    returns    : v1|8867 6176 6176 ...  (or comma-separated)
    """
    sep_choice = sep_choice.strip().lower()
    if sep_choice in ("", "space", "s"):
        sep = " "
    elif sep_choice in ("comma", "c", ","):
        sep = ","
    else:
        # default
        sep = " "

    nums = []
    for ch in msg:
        if ch not in SYMBOL_TO_CODE:
            raise ValueError(f"Character {repr(ch)} not in codebook.")
        nums.append(SYMBOL_TO_CODE[ch])

    return f"{VERSION}|{sep.join(nums)}"


def decode_payload(payload: str) -> str:
    """
    payload : something like v1|8867 6176 6176 ...
              or           v1|8867,6176,6176,...
    returns : decoded plaintext
    """
    try:
        v, body = payload.split("|", 1)
    except ValueError:
        raise ValueError("Payload must look like 'vX|1234 5678 ...'")

    if v != VERSION:
        raise ValueError(f"Wrong version '{v}'. Expected '{VERSION}'.")

    # auto separator detect: if we see commas and no spaces, assume commas
    sep = "," if ("," in body and " " not in body) else " "

    chars = []
    for token in filter(None, body.strip().split(sep)):
        if token not in CODE_TO_SYMBOL:
            raise ValueError(f"Unknown code number: {token}")
        chars.append(CODE_TO_SYMBOL[token])

    return "".join(chars)

###############################################################################
# 4. THE WEB PAGE (HTML UI)
###############################################################################

PAGE = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Group Encoder</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{
  font-family:system-ui,-apple-system,BlinkMacSystemFont,Arial,sans-serif;
  max-width:600px;
  margin:1rem auto;
  padding:0 1rem 4rem;
  background:#f5f7fa;
  color:#111;
}
.card{
  background:#fff;
  border-radius:12px;
  box-shadow:0 8px 20px rgba(0,0,0,.05);
  padding:1rem 1.2rem;
  margin-bottom:1rem;
}
h1{
  font-size:1.2rem;
  font-weight:600;
  margin:0 0 .25rem;
}
.small{
  color:#666;
  font-size:.8rem;
  line-height:1.3;
  margin-bottom:.5rem;
}
label{
  font-size:.9rem;
  font-weight:600;
  margin-top:.75rem;
  display:block;
}
textarea,
input[type=password],
input[type=text]{
  width:100%;
  box-sizing:border-box;
  padding:.6rem .7rem;
  border-radius:8px;
  border:1px solid #ccc;
  font-family:inherit;
  font-size:.9rem;
  line-height:1.4;
}
button{
  appearance:none;
  border:0;
  border-radius:8px;
  padding:.6rem .9rem;
  font-size:.9rem;
  font-weight:600;
  cursor:pointer;
  color:#fff;
  background:#2563eb;
  margin-top:.75rem;
  width:100%;
}
.resultbox{
  margin-top:.75rem;
  font-size:.8rem;
}
.resultbox textarea{
  font-size:.8rem;
  min-height:4rem;
  background:#f9fafb;
}
.err{
  color:#b91c1c;
  font-size:.85rem;
  margin:.5rem 0;
  font-weight:600;
}
.ok{
  color:#065f46;
  font-size:.85rem;
  margin:.5rem 0;
  font-weight:600;
}
.footer{
  text-align:center;
  color:#888;
  font-size:.7rem;
  margin-top:2rem;
  line-height:1.3;
}
</style>
</head>
<body>

<div class="card">
  <h1>Group Encoder ({{version}})</h1>
  <div class="small">
    Enter the group password, choose <b>encode</b> or <b>decode</b>,
    and type or paste your message. Nothing is stored server-side.
  </div>

  {% if error %}<div class="err">{{error}}</div>{% endif %}
  {% if ok %}<div class="ok">{{ok}}</div>{% endif %}

  <form method="post">
    <label for="pw">Group password</label>
    <input type="password" id="pw" name="pw" placeholder="••••••">

    <label for="mode">Action</label>
    <input type="text" id="mode" name="mode" placeholder="encode or decode" value="{{mode or ''}}">

    <label for="text_in">Your text / payload</label>
    <textarea id="text_in" name="text_in" rows="4"
      placeholder="If ENCODE: type a normal message
If DECODE: paste something like v1|9891 6176 ...">{{text_in or ''}}</textarea>

    <label for="sep">Separator (encode only)</label>
    <input type="text" id="sep" name="sep" placeholder="space or comma (default space)" value="{{sep or ''}}">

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
  <div>Rotate to a new version and password if someone leaves the group.</div>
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
        pw = request.form.get("pw","").strip()
        mode = request.form.get("mode","").strip().lower()
        text_in = request.form.get("text_in","")
        sep = request.form.get("sep","")

        # password gate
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

###############################################################################
# 6. LOCAL TEST ONLY
###############################################################################

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)