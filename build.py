#!/usr/bin/env python3
"""Builds dist/: the site (index.html with fonts and scripts inside, service worker, icons) and the same page as one file, task-map.html."""
import base64, hashlib, json, os, pathlib, re, shutil, subprocess

root = pathlib.Path(__file__).parent
dist = root / "dist"
html = (root / "src/index.html").read_text("utf-8")
site = os.environ.get("SITE") or "https://musrepovdastan-lab.github.io/task-map/"  # the QR code in the APK and in the single file leads here

RANGES = {
    "cyrillic-ext": "U+0460-052F,U+1C80-1C8A,U+20B4,U+2DE0-2DFF,U+A640-A69F,U+FE2E-FE2F",
    "cyrillic": "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116",
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
}
css = ""
for name, weights in (("Onest", "100 900"), ("Unbounded", "200 900")):
    for sub, rng in RANGES.items():
        data = base64.b64encode((root / f"fonts/{name.lower()}-{sub}-wght-normal.woff2").read_bytes()).decode()
        css += (f"@font-face{{font-family:{name};font-style:normal;font-display:swap;font-weight:{weights};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2');unicode-range:{rng}}}\n")

html, n = re.subn(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>', lambda m: "<style>" + css + "</style>", html)
assert n == 1, "font link not found"
names = re.findall(r"^(?:async )?function (\w+)", html, re.M)
assert len(names) == len(set(names)), f"functions defined twice: {sorted({n for n in names if names.count(n) > 1})}"
if shutil.which("node"):  # any other name declared twice would leave a dead page
    for code in re.findall(r"<script>(.*?)</script>", html, re.S):
        test = subprocess.run(["node", "--check", "-"], input=code.encode(), capture_output=True)
        assert not test.returncode, test.stderr.decode()[-600:]
html = re.sub(r'<meta name="claude:search"[^>]*>\n?', "", html)
vendor = (root / "src/vendor.js").read_text("utf-8")
assert "</script" not in vendor
assert html.count("\n<script>\n{") == 1, "main script not found"
html = html.replace("\n<script>\n{", "\n<script>" + vendor + "</script>\n<script>\n{")
build = int(os.environ.get("BUILD_NUMBER") or 0)  # 0 turns the update check off
repo = "https://github.com/" + (os.environ.get("GITHUB_REPOSITORY") or "musrepovdastan-lab/task-map")
MIN_NATIVE = 2  # the oldest Android shell (NATIVE in MainActivity.java) that this page can run in; raise it to ask for a new APK
head = f"""<meta name="description" content="A playful task planner: goals are soft shapes, tasks are balls with real physics">
<meta name="task-map-site" content="{site}">
<meta name="task-map-build" content="{build}">
<meta name="task-map-repo" content="{repo}">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#17161c" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Task map">
"""
links = """<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icons/icon-192.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
"""
assert html.count("</title>\n") == 1

# The license texts travel with every copy of the page, as the licenses ask
texts = [("THIRD-PARTY PARTS", "THIRD_PARTY.md"), ("ONEST", "fonts/Onest-OFL.txt"), ("UNBOUNDED", "fonts/Unbounded-OFL.txt"), ("TASK MAP AND JSQR", "LICENSE")]
notices = "\n\n".join(f"===== {name} =====\n\n" + (root / file).read_text("utf-8").strip() for name, file in texts)
assert "</script" not in notices and html.count("</body>") == 1
html = html.replace("</body>", f'<script type="text/plain" id="licenses">\n{notices}\n</script>\n</body>')


def guard(page):
    """Only the scripts written here may run, and the page may talk only to its own site and to the sync relays."""
    code = re.findall(r"<script>(.*?)</script>", page, re.S)
    assert len(code) == 2, "expected the libraries and the main script"
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(c.encode()).digest()).decode() + "'" for c in code)
    origin = re.match(r"https?://[^/]+", site)[0]
    rules = (f"default-src 'none'; script-src {hashes}; style-src 'unsafe-inline'; font-src data:; img-src 'self' data: blob:; media-src blob: mediastream:; "
             f"connect-src 'self' {origin} wss:; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'")
    return page.replace('<meta charset="utf-8">\n', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{rules}">\n', 1)


shutil.rmtree(dist, ignore_errors=True)
dist.mkdir()
page = guard(html.replace("</title>\n", "</title>\n" + head + links))
(dist / "index.html").write_text(page, "utf-8")
(dist / "task-map.html").write_text(guard(html.replace("</title>\n", "</title>\n" + head)), "utf-8")
version = hashlib.sha256(page.encode()).hexdigest()[:10]
(dist / "sw.js").write_text((root / "src/sw.js").read_text("utf-8").replace("__VERSION__", version), "utf-8")
(dist / "version.json").write_text(json.dumps({"build": build, "sha256": hashlib.sha256(page.encode()).hexdigest(), "minNative": MIN_NATIVE}), "utf-8")
shutil.copy(root / "manifest.webmanifest", dist)
shutil.copytree(root / "icons", dist / "icons")
(dist / ".nojekyll").touch()
print(f"index.html {len(page.encode()) // 1024} KB, version {version}, site {site}")
