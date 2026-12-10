"""The three agent tools: list_files, read_file (paged), run_python (sandboxed subprocess)."""
import json, os, subprocess, sys, tempfile

MAX_CHARS = 30000
DEFAULT_LINES, MAX_LINES = 200, 400
PY_TIMEOUT = 10

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "list_files",
        "description": "List the 10-K excerpt files available for this task, with their line counts.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": f"Read lines of one file. Returns at most {MAX_LINES} lines and {MAX_CHARS} characters per call; use offset to page.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "File name as shown by list_files"},
            "offset": {"type": "integer", "description": "First line to return, starting at 1 (default 1)"},
            "limit": {"type": "integer", "description": f"Number of lines (default {DEFAULT_LINES}, max {MAX_LINES})"}},
            "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "run_python",
        "description": f"Run a Python 3 snippet and return its stdout/stderr. Use print() to see results. No network, no file access, {PY_TIMEOUT}s timeout, standard library only.",
        "parameters": {"type": "object", "properties": {
            "code": {"type": "string", "description": "Python source code"}},
            "required": ["code"]}}},
]

# macOS sandbox: deny network and any file write outside a private temp dir.
SANDBOX = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(deny file-read* (subpath "/Users") (subpath "/Volumes"))
(allow file-write* (subpath "{tmp}") (literal "/dev/null") (literal "/dev/stdout") (literal "/dev/stderr"))
"""


class Workspace:
    def __init__(self, folder, exts=(".md",), py_files=False, py_timeout=PY_TIMEOUT, out_dir=None):
        """out_dir: deliverables (.xlsx/.pptx) the agent writes in run_python are kept here between calls."""
        self.out_dir = out_dir
        """py_files=True: copy the task files into run_python's working dir and allow Pillow/numpy (chart pilot)."""
        self.folder, self.exts, self.py_files, self.py_timeout = os.path.abspath(folder), tuple(exts), py_files, py_timeout

    def files(self):
        return sorted(f for f in os.listdir(self.folder) if f.endswith(self.exts))

    def schemas(self):
        if not self.py_files:
            return TOOL_SCHEMAS
        s = json.loads(json.dumps(TOOL_SCHEMAS))
        s[0]["function"]["description"] = "List the files available for this task (text files and binary files such as images or workbooks)."
        s[1]["function"]["description"] = s[1]["function"]["description"].replace("one file", "one text file (not images)")
        s[2]["function"]["description"] = (f"Run a Python 3 snippet and return its stdout/stderr. The task files are in the current working directory. "
                                           f"Pillow, numpy, pandas, openpyxl, xlsxwriter, python-pptx and formulas are available. No network, {self.py_timeout}s timeout.")
        return s

    def call(self, name, args):
        """Return (text, is_error)."""
        try:
            if name == "list_files":
                out = []
                for f in self.files():
                    fp = os.path.join(self.folder, f)
                    out.append(f"{f}  ({os.path.getsize(fp)} bytes, binary)" if not f.endswith(TEXT_EXTS)
                               else f"{f}  ({sum(1 for _ in open(fp))} lines)")
                return "\n".join(out), False
            if name == "read_file":
                return self.read_file(**args)
            if name == "run_python":
                if self.py_files:
                    return run_python(args.get("code", ""), [os.path.join(self.folder, f) for f in self.files()], libs=True, timeout=self.py_timeout, out_dir=self.out_dir)
                return run_python(args.get("code", ""))
            return f"Error: unknown tool {name}", True
        except TypeError as e:
            return f"Error: bad arguments for {name}: {e}", True

    def read_file(self, path, offset=1, limit=DEFAULT_LINES):
        name = os.path.basename(str(path))
        if name in self.files() and not name.endswith(TEXT_EXTS):
            return f"Error: '{name}' is a binary file; open it inside run_python instead.", True
        if name not in self.files():
            return f"Error: no such file '{path}'. Available: {', '.join(self.files())}", True
        try:
            offset, limit = max(1, int(offset or 1)), min(MAX_LINES, max(1, int(limit or DEFAULT_LINES)))
        except (TypeError, ValueError):
            return "Error: offset and limit must be integers", True
        lines = open(os.path.join(self.folder, name)).read().split("\n")
        total = len(lines)
        if offset > total:
            return f"Error: offset {offset} is past the end ({total} lines)", True
        chunk, chars, end = [], 0, offset - 1
        for i in range(offset - 1, min(total, offset - 1 + limit)):
            line = f"{i + 1}: {lines[i]}"
            if chars + len(line) > MAX_CHARS and chunk:
                break
            chunk.append(line[:MAX_CHARS])
            chars += len(line) + 1
            end = i + 1
        footer = f"\n[lines {offset}-{end} of {total}" + ("; more below, call again with offset=%d]" % (end + 1) if end < total else "; end of file]")
        return "\n".join(chunk) + footer, False


OUT_EXTS = (".xlsx", ".pptx")
TEXT_EXTS = (".md", ".csv", ".json")


def run_python(code, files=(), libs=False, timeout=PY_TIMEOUT, out_dir=None):
    import shutil, sysconfig
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        for f in files:
            shutil.copy(f, tmp)
        if out_dir and os.path.isdir(out_dir):
            for f in os.listdir(out_dir):
                shutil.copy(os.path.join(out_dir, f), tmp)
        inputs = set(os.listdir(tmp))
        site = os.path.realpath(sysconfig.get_paths()["purelib"])  # project venv site-packages (Pillow, numpy)
        src = os.path.join(tmp, "snippet.py")
        open(src, "w").write((f"import sys; sys.path.insert(0, {site!r})\n" if libs else "") + code)
        py = os.path.realpath(sys.executable)  # base interpreter outside the project folder
        cmd = [py, "-I", src]
        if sys.platform == "darwin" and os.path.exists("/usr/bin/sandbox-exec"):
            prof = SANDBOX.format(tmp=tmp) + (f'(allow file-read* (subpath "{site}"))\n' if libs else "")
            cmd = ["/usr/bin/sandbox-exec", "-p", prof] + cmd
        try:
            p = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=timeout,
                               env={"PATH": "/usr/bin:/bin", "HOME": tmp})
        except subprocess.TimeoutExpired:
            return f"Error: timed out after {timeout}s", True
        out = (p.stdout + (("\n[stderr]\n" + p.stderr) if p.stderr else ""))[:MAX_CHARS]
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            for f in os.listdir(tmp):
                if f.endswith(OUT_EXTS) and (f not in inputs or os.path.getmtime(os.path.join(tmp, f)) > 0):
                    shutil.copy(os.path.join(tmp, f), out_dir)
        return out or "(no output)", p.returncode != 0


if __name__ == "__main__":
    ws = Workspace(sys.argv[1] if len(sys.argv) > 1 else "data/task_files/LMAT")
    print(ws.call("list_files", {})[0])
    print(ws.call("read_file", {"path": "02_debt_footnote.md", "offset": 1, "limit": 3})[0][:400])
    print(run_python("print(1000/8.3676)"))
    print(run_python("import urllib.request;urllib.request.urlopen('https://example.com',timeout=3)")[1], "(network blocked = True)")
    print(run_python("open('/Users/Shared/x_test.txt','w').write('x')")[1], "(write blocked = True)")
    print(run_python("while True: pass"))
