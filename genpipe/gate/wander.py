"""Is this block about to search somewhere nobody pointed at?

    is_wandering(code, cwd, named)   the refusal to send back, or None

The prompt already says not to `find /` and not to go hunting through /project.
A small local model does it anyway: told that a file is missing, it looks for
one, over filesystems shared with everybody else on the cluster, and may come
back with a readset or a design that belongs to a different project. A sentence
in a prompt is an instruction. This is the part that holds.

TWO THINGS ARE REFUSED, and nothing else:

    searching     find, du, tree, ls -R, grep -r, rg, fd, locate, and Python's
                  os.walk, rglob and glob('**'), anywhere outside the working
                  folder
    reading       ~/.bashrc, ~/.bash_profile, ~/.profile and anything in .ssh

Looking is not searching. `ls`, `cat`, `head` and `wc` are never refused for
where they point, because they cost one directory or one file and following a
path somebody handed over is exactly what the model should do.

A recursive search is allowed in the working folder, under a path the person
named, under $GENPIPES_INIS, and in one pipeline's folder of the public test
data. A whole shared root (/scratch, /project, ...) is never allowed, named or
not and working folder or not: "my data is in /scratch" is not a request to walk
all of it.

NOT A SANDBOX, and not the gate. It reads command text, like rules.py, so a path
assembled at run time gets through, and one it cannot resolve is let through on
purpose: refusing `find $OUT` because $OUT is unknown would block ordinary work.
A miss here costs time. Nothing in this file decides what may be submitted.

Standard library only, so it runs in CI.
"""
import os
import re
import shlex

from .rules import _drop_trailing_comment

REFUSED = ("Refused: searching outside the working folder is not allowed. "
           "Use a path the user gave you, or ask them.")
REFUSED_READ = ("Refused: reading shell startup files or .ssh is not allowed. "
                "Use a path the user gave you, or ask them.")

# Shared or system roots. Exact matches are never searchable; see the docstring.
_ROOTS = re.compile(
    r"^/(?:cvmfs|project|projects|scratch|nearline|lustre\w*|home)?$")

# Variables that name a shared place. Used only when the environment does not
# say where they point, so that `find $SCRATCH` is refused on a laptop too.
_SHARED_VARS = {"HOME": "/home/~", "SCRATCH": "/scratch/~",
                "PROJECT": "/project/~", "NEARLINE": "/nearline/~",
                "MUGQIC_INSTALL_HOME": "/cvmfs/soft.mugqic/CentOS6"}

# Where $GENPIPES_INIS is taken to be when it is not set here: `module load`
# sets it in the shell that runs the command, not in this process.
_INIS = "/cvmfs/<inis>"

_TESTDATA = re.compile(r"^/cvmfs/(?:ref\.mugqic|soft\.mugqic/CentOS6)"
                       r"/testdata/[^/]+(?:/|$)")

_STARTUP = {".bashrc", ".bash_profile", ".profile"}

# Words that may sit in front of the command that really runs.
_BEFORE = {"do", "then", "else", "if", "elif", "while", "until", "!", "{",
           "time", "nohup", "env", "command", "exec", "sudo", "xargs", "nice",
           "ionice", "timeout", "stdbuf"}

# Options that take a separate value, so the value is not read as a path.
_TAKES_VALUE = {
    "du": {"-d", "--max-depth", "--exclude", "-t", "--threshold", "-B"},
    "tree": {"-L", "-P", "-I", "-o", "--filelimit"},
    "grep": {"-e", "-f", "-m", "-A", "-B", "-C", "-d", "--include",
             "--exclude", "--exclude-dir"},
    "rg": {"-e", "-f", "-g", "-t", "-T", "-m", "-A", "-B", "-C", "-d",
           "--glob", "--type", "--max-depth"},
    "fd": {"-e", "-t", "-d", "-E", "-x", "-X", "--extension", "--type",
           "--max-depth", "--exclude"},
    "ls": {"-I", "-w"},
}
_SAME_AS = {"egrep": "grep", "fgrep": "grep", "zgrep": "grep", "fdfind": "fd",
            "mlocate": "locate", "plocate": "locate"}


def named_paths(texts):
    """Every path the person wrote, from the text of their own messages."""
    found = []
    for text in texts or ():
        # Tags out first: a panel's answer arrives inside <observation>.
        text = re.sub(r"</?\w+>", " ", str(text or ""))
        for path in re.findall(r"(?:^|(?<=[\s'\"`(=:,]))"
                               r"(?:~|\$\{?\w+\}?)?/[^\s'\"`<>,;)]*", text):
            found.append(path.rstrip(".:?!"))
    return found


def is_wandering(code, cwd=None, named=(), env=None):
    """The refusal to send back to the model, or None to let the block run.

    `cwd` is the working folder, `named` the paths the person gave, `env` the
    environment to read $SCRATCH and the like from (this process's by default).
    """
    if not code:
        return None
    place = _Place(cwd or os.getcwd(), named, os.environ if env is None else env)
    text = _runnable(code)
    reads = False
    for words in _commands(text):
        outside = place.run(words)
        if outside:
            return f"{REFUSED} (`{outside}`)"
        reads = reads or _reads_startup(words)
    outside = place.python(text)
    if outside:
        return f"{REFUSED} (`{outside}`)"
    return REFUSED_READ if reads else None


class _Place:
    """Where the block currently is, and what its variables hold."""

    def __init__(self, cwd, named, env):
        self.env = env
        self.vars = {}
        self.top = self.here = os.path.normpath(cwd)
        self.allowed = [self.top, _INIS]
        if env.get("GENPIPES_INIS"):
            self.allowed.append(os.path.normpath(env["GENPIPES_INIS"]))
        self.allowed += [p for path in named for p in self.resolve(path)]

    # ---- paths

    def expand(self, word):
        """Every value `word` can have. Several only for a `for` loop's variable."""
        out = [word]
        for name in set(re.findall(r"\$\{?(\w+)", word)):
            if name in self.vars:
                values = self.vars[name]
            elif name == "PWD":
                values = [self.here]
            elif self.env.get(name):
                values = [self.env[name]]
            elif name == "GENPIPES_INIS":
                values = [_INIS]
            elif name in _SHARED_VARS:
                values = [_SHARED_VARS[name]]
            else:
                continue
            out = [re.sub(rf"\$(?:{name}\b|\{{{name}[^}}]*\}})", lambda _: v, w)
                   for w in out for v in values]
        return out

    def resolve(self, word):
        """Absolute paths for `word`, or [] when it cannot be known."""
        paths = []
        for value in self.expand(word):
            if value.startswith("~"):
                user, _, rest = value[1:].partition("/")
                home = (f"/home/{user}" if user else
                        self.env.get("HOME") or _SHARED_VARS["HOME"])
                value = f"{home}/{rest}"
            if value.startswith("$"):
                continue
            # A wildcard searches everything in the folder it sits in.
            value = re.split(r"[^/]*[*?\[]", value, maxsplit=1)[0] or "."
            # normpath keeps a leading `//`, which names the same place as `/`.
            path = os.path.normpath(os.path.join(self.here, value))
            paths.append("/" + path.lstrip("/"))
        return paths

    def outside(self, word):
        return any(self._outside(path) for path in self.resolve(word))

    def _outside(self, path):
        if _ROOTS.match(path):
            return True
        if _TESTDATA.match(path):
            return False
        # Both spellings: ~/scratch is a link to /scratch/<user>, and either
        # one may be how the working folder or the target was written.
        forms = {path, os.path.realpath(path)}
        return not any(form == base or form.startswith(base + "/")
                       for folder in self.allowed if not _ROOTS.match(folder)
                       for base in {folder, os.path.realpath(folder)}
                       for form in forms)

    # ---- shell

    def run(self, words):
        """Account for one shell command. The command, if it searches outside."""
        words = list(words)
        while words:
            assigned = re.match(r"^(\w+)=(.*)$", words[0], re.S)
            if assigned:
                self.vars[assigned.group(1)] = self.expand(assigned.group(2))
                words.pop(0)
            elif words[0] in ("export", "local"):
                words.pop(0)
            elif words[0] in _BEFORE:
                words.pop(0)
                # A wrapper's own options and numbers: `timeout 60`, `nice -n 5`.
                while words and re.match(r"^(-|\d+[smhd]?$)", words[0]):
                    words.pop(0)
            else:
                break
        if not words:
            return None
        if words[0] == "for" and len(words) > 3 and words[2] == "in":
            self.vars[words[1]] = [v for w in words[3:] for v in self.expand(w)]
            return None

        name = os.path.basename(words[0])
        name, args = _SAME_AS.get(name, name), words[1:]
        if args and args[0] in ("=", ":"):
            return None                        # `tree = ...`: Python, not a command
        if name in ("cd", "pushd"):
            to = self.resolve(next((a for a in args if a[:1] != "-"), "~"))
            if to:
                self.here = to[0]
            return None
        if name == "locate" and args:
            return " ".join(words)
        targets = _targets(name, args)
        if targets is None:
            targets = [a for a in args if "**" in a]
        for target in targets:
            if self.outside(target):
                return " ".join(words)
        return None

    # ---- Python

    def python(self, text):
        """The call that walks outside, if there is one.

        Matched by shape rather than parsed, because the same block may be
        shell with Python quoted inside it.
        """
        self.here = self.top
        for name, value in re.findall(
                r"(?m)^\s*(\w+)\s*=\s*(\S[^\n;]*)$", text):
            known = self._value(value)
            if known is not None:
                self.vars[name] = [known]
        for name, values in re.findall(
                r"\bfor\s+(\w+)\s+in\s+[\[(]([^\])]*)[\])]", text):
            self.vars[name] = [v for _, v in _QUOTED.findall(values)]

        calls = [(m.group(0), m.group(1)) for m in _WALK.finditer(text)]
        calls += [(m.group(0), m.group(1)) for m in _GLOB.finditer(text)
                  if "**" in m.group(0)]
        calls += [(m.group(0), m.group(1)) for m in _RGLOB.finditer(text)]
        for call, arg in calls:
            value = self._value(arg)
            if value is None and re.fullmatch(r"\w+", arg.strip()):
                value = "$" + arg.strip()
            if value is not None and self.outside(value):
                return call.strip() + (")" if call.count("(") > call.count(")") else "")
        return None

    def _value(self, expression):
        """The path a Python expression names, or None."""
        e = expression.strip()
        whole = _QUOTED.fullmatch(e.lstrip("rfbu") if e[:1] in "rfbu" else e)
        if whole:
            return whole.group(2)
        if re.fullmatch(r"(?:pathlib\.)?Path\.home\(\)", e):
            return "~"
        if re.fullmatch(r"os\.getcwd\(\)|(?:pathlib\.)?Path(?:\.cwd)?\(\)", e):
            return "."
        variable = re.fullmatch(
            r"os\.(?:environ\[|environ\.get\(|getenv\()\s*['\"](\w+)['\"].*", e)
        if variable:
            return "$" + variable.group(1)
        wrapped = re.fullmatch(
            r"(?:(?:pathlib\.)?Path|str|os\.path\.(?:expanduser|expandvars|"
            r"abspath|realpath))\((.*)\)", e)
        if wrapped:
            inner = wrapped.group(1).strip()
            return ("$" + inner if re.fullmatch(r"\w+", inner)
                    else self._value(inner))
        joined = re.fullmatch(r"os\.path\.join\((.*)\)", e)
        parts = (joined.group(1).split(",") if joined else
                 re.split(r"\s+/\s+", e) if re.search(r"\s/\s", e) else [])
        values = [self._value(p) for p in parts]
        if values and values[0] is not None:
            # A later part that is not known still leaves the start of the path.
            return os.path.join(*[v if v is not None else "_" for v in values])
        return None


_QUOTED = re.compile(r"(['\"])([^'\"]*)\1")
_NESTED = r"(?:[^(),]|\((?:[^()]|\([^()]*\))*\))+"
_WALK = re.compile(rf"\bos\.f?walk\(\s*({_NESTED})")
_GLOB = re.compile(rf"\bi?glob\(\s*({_NESTED})")
_RGLOB = re.compile(
    r"((?:pathlib\.)?Path\((?:[^()]|\([^()]*\))*\)|(?:pathlib\.)?Path\.home\(\)"
    r"|\b\w+)\s*\.(?:rglob\(|glob\(\s*[rf]?['\"]\*\*)")


def _targets(name, args):
    """The folders a command would search recursively, or None if it doesn't."""
    if name == "find":
        paths = []
        for arg in args:
            if arg in ("-H", "-L", "-P"):
                continue
            if arg[:1] in ("-", "!", "("):
                break
            paths.append(arg)
        return paths or ["."]
    if name not in _TAKES_VALUE:
        return None

    flags, words, skip = [], [], False
    for arg in args:
        if skip:
            skip = False
        elif arg[:1] == "-" and len(arg) > 1:
            flags.append(arg)
            skip = arg in _TAKES_VALUE[name]
        else:
            words.append(arg)

    def has(letters, *long):
        return any(f in long or (f[:2] != "--" and set(f[1:]) & set(letters))
                   for f in flags)

    if name == "ls" and not has("R", "--recursive"):
        return None
    if name == "grep" and not (has("rR", "--recursive",
                                   "--dereference-recursive")
                               or "recurse" in args):
        return None
    if name in ("grep", "rg", "fd"):
        # The first word is the pattern, unless a flag already gave it.
        given = ("--files",) if name == "rg" else ()
        if not (name != "fd" and has("ef", "--regexp", "--file", *given)):
            words = words[1:]
    return words or ["."]


def _reads_startup(words):
    """Whether a command touches a shell startup file or .ssh.

    `source ~/.bashrc` is let through: it sets the shell up and shows the model
    nothing.
    """
    if words[0] in ("echo", "printf"):
        return False
    for word in words:
        parts = word.strip("'\",").split("/")
        if ".ssh" in parts:
            return True
        if parts[-1] in _STARTUP and words[0] not in ("source", "."):
            return True
    return False


# ---- turning a block into commands

_HEREDOC = re.compile(
    r"^(?P<line>[^\n]*?)<<-?\s*['\"]?(?P<end>\w+)['\"]?(?P<rest>[^\n]*)\n"
    r"(?P<body>.*?)(?:^\s*(?P=end)\s*$|\Z)", re.M | re.S)
_INTERPRETER = re.compile(r"(?:^|[;&|])\s*(?:python[\d.]*|bash|sh)\b[^;&|]*$")

# Python (and `bash -c`) handing a string to a shell.
_SHELLED = re.compile(
    r"(?:\b(?:system|popen|Popen|run|call|check_call|check_output|getoutput|"
    r"run_bash_script)\(\s*[rf]?|\b(?:bash|sh)\s+-\w*c\s+)"
    r"(\"\"\"|'''|\"|')(.*?)\1", re.S)
# cmd = "find / ...", run a line later.
_STORED = re.compile(r"(?m)^\s*\w+\s*=\s*[rf]?(['\"])"
                     r"((?:find|du|tree|ls|grep|rg|fd|locate)\s[^\n]*?)\1")
_SHELLED_LIST = re.compile(
    r"\b(?:Popen|run|call|check_call|check_output)\(\s*\[([^\]]*)\]")


def _runnable(code):
    """The block without the text it only writes down.

    A heredoc's body is dropped when it is written to a file and kept when it is
    fed to an interpreter, which is a common way to run a few lines of Python.
    """
    def body(m):
        keep = _INTERPRETER.search(m.group("line"))
        return (f"{m.group('line')} {m.group('rest')}\n"
                + (m.group("body") if keep else ""))

    text = _HEREDOC.sub(body, code.replace("\\\n", " "))
    text = "\n".join(_drop_trailing_comment(line) for line in text.splitlines())
    extra = [m.group(2) for pattern in (_SHELLED, _STORED)
             for m in pattern.finditer(text)]
    extra += [" ".join(shlex.quote(v) for _, v in _QUOTED.findall(m.group(1)))
              for m in _SHELLED_LIST.finditer(text)]
    return "\n".join([text, *extra])


def _commands(text):
    """Each simple command in the text, as a list of words."""
    for line in text.splitlines():
        piece, quote, pieces = "", None, []
        for i, ch in enumerate(line):
            if quote == "'" or (quote and ch != quote
                                and line[i - 1:i + 1] != "$("):
                piece += ch
                if ch == quote:
                    quote = None
            elif ch == quote:
                piece, quote = piece + ch, None
            elif ch in "'\"":
                piece, quote = piece + ch, ch
            elif ch in ";&|()`":
                pieces.append(piece.rstrip("$") if ch == "(" else piece)
                piece, quote = "", None
            else:
                piece += ch
        for piece in [*pieces, piece]:
            try:
                words = shlex.split(piece)
            except ValueError:                 # a quote opened on another line
                words = piece.replace('"', " ").replace("'", " ").split()
            words = [w for w in words if not re.match(r"^\d*[<>]", w)]
            if words:
                yield words
