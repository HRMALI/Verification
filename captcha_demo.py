"""Offline CAPTCHA demonstration. Run with python3 captcha_demo.py."""
from http.cookies import SimpleCookie
from urllib.parse import parse_qs
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets
import webbrowser

# 20 prefixes x 10 endings = 200 fixed six-character codes.
PREFIXES = "K7M R4X H9P V3N D6W T8A F2Y J5C A9K C4H M6R N7D P2F W8J X5T Y3V E6U U4E G7L L9G".split()
ENDINGS = "3XP 7KA 4DM 9HR 2VT 6NC 5WY 8JF 3UG 7EL".split()
CODES = [p + e for p in PREFIXES for e in ENDINGS]

PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CAPTCHA verification</title>
<style>
* {box-sizing:border-box}
body {margin:0;min-height:100vh;display:grid;place-items:center;background:#f1f5fc;
      font:16px system-ui,sans-serif;color:#192944}
main {width:min(400px,94vw);padding:clamp(18px,6vw,32px);background:white;
      border-radius:22px;box-shadow:0 12px 42px #21365814;text-align:center}
@media (prefers-reduced-motion:no-preference) {
  main {animation:appear .22s ease-out}
  @keyframes appear {from {opacity:0;transform:translateY(6px)}}
}
h1 {font-size:22px;margin:0 0 8px}
p {margin:0 0 22px;font-size:14px;color:#50617a}
.challenge {display:flex;align-items:center;padding:8px;background:#edf4ff;
            border-radius:12px;margin-bottom:16px}
.code {flex:1;display:flex;justify-content:space-evenly;align-items:center;height:76px;
       background:radial-gradient(#c1d2ec 1px,transparent 1px) 0 0/8px 8px;
       font:bold clamp(22px,8vw,36px) monospace;user-select:none;color:#193d78}
.code span:nth-child(odd) {transform:rotate(-10deg) translateY(3px)}
.code span:nth-child(even) {transform:rotate(8deg) translateY(-3px);color:#176566}
input {width:100%;height:48px;border:1px solid #b8c6da;border-radius:10px;
       padding:0 12px;font:inherit;text-align:center}
:focus-visible {outline:3px solid #729ffa;outline-offset:2px}
button,a {display:grid;place-items:center;text-decoration:none;border:0;
          border-radius:10px;background:#2858cb;color:white;height:48px;width:100%;
          font:600 16px system-ui;cursor:pointer;margin-top:18px}
button:disabled {background:#e3e9f3;color:#536480;cursor:default}
button:enabled:hover,a:hover {background:#2048ab}
.refresh {width:42px;height:42px;margin:0;background:white;color:#2858cb;font-size:26px}
.refresh:hover {background:#dae7ff}
.icon {display:grid;place-items:center;border-radius:50%;width:82px;height:82px;
       margin:6px auto 22px;color:white;font:bold 42px system-ui}
.ok {background:#12834e;box-shadow:0 0 0 7px #ddf8eb}
.fail {background:#ce3245;box-shadow:0 0 0 7px #ffe6eb}
</style>
<main>CONTENT</main>
</html>"""

FORM = """
<h1>CAPTCHA verification</h1>
<p>Enter the six characters exactly as shown.</p>
<div class="challenge">
  <div class="code">LETTERS</div>
  <a class="refresh" href="/" aria-label="Refresh CAPTCHA" title="Refresh CAPTCHA">↻</a>
</div>
<form method="post" action="/verify">
  <input type="hidden" name="index" value="INDEX">
  <input name="answer" aria-label="Enter CAPTCHA" placeholder="Enter CAPTCHA"
         autocomplete="off" spellcheck="false" minlength="6" maxlength="6" required autofocus>
  <button disabled>Verify</button>
</form>
<script>
const field = document.querySelector('[name=answer]');
const verify = document.querySelector('button');
function update() { verify.disabled = field.value.length !== 6; }
field.addEventListener('input', update);
window.addEventListener('pageshow', update);
update();
</script>"""

SUCCESS = """
<div class="icon ok" aria-hidden="true">✓</div>
<h1>Verification Successful</h1>
<a href="/">New CAPTCHA</a>"""

FAILURE = """
<div class="icon fail" aria-hidden="true">✕</div>
<h1>Verification Failed</h1>
<a href="/">Retry</a>"""


class Demo(BaseHTTPRequestHandler):
    def page(self, content, index=None):
        data = PAGE.replace("CONTENT", content).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if index is not None:
            self.send_header("Set-Cookie", f"last_code={index}; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        previous = cookies["last_code"].value if "last_code" in cookies else None
        choices = [i for i in range(len(CODES)) if str(i) != previous]
        index = secrets.choice(choices)
        letters = "".join(f"<span>{c}</span>" for c in CODES[index])
        self.page(FORM.replace("LETTERS", letters).replace("INDEX", str(index)), index)

    def do_POST(self):
        if self.path != "/verify":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 128:
                raise ValueError
            fields = parse_qs(self.rfile.read(size).decode())
            index = int(fields["index"][0])
            valid = 0 <= index < len(CODES) and fields["answer"] == [CODES[index]]
        except (KeyError, ValueError):
            valid = False
        self.page(SUCCESS if valid else FAILURE)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Demo) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Open {url}  |  Press Ctrl+C to stop.")
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
