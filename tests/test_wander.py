#!/usr/bin/env python3
"""What the agent may not go looking through, and what it must still be able to do.

Two lists, in the style of test_gate.py. A miss in the first is a model walking
a filesystem the whole cluster shares. A hit in the second is worse in practice:
it blocks ordinary work, and a small model that is refused something reasonable
does not recover gracefully.

Standard library only, so it runs in CI.

Run:  python tests/test_wander.py
"""
import os
import sys
import tempfile

from harness import Report

from genpipe.gate import rules as gate
from genpipe.gate import wander

CWD = "/scratch/someone/run1"
NAMED = wander.named_paths([
    "run rnaseq_light on /project/def-lab/mine/readset.txt, the reads are in "
    "/project/def-lab/mine/raw_data. My space is /scratch"])
ENV = {"HOME": "/home/someone"}

MUST_REFUSE = [
    # Seen from a local model, after the gate told it a design was missing.
    "find / -name 'design*'",
    "find /cvmfs -maxdepth 3",
    "cat ~/.bashrc",
    "cat ~/.bash_profile",
    # Every root, and every way of writing home.
    "find /project -name '*.tsv'",
    "find /scratch -iname readset.txt 2>/dev/null",
    "find /nearline -type f",
    "find /lustre07 -name x",
    "find /home -name readset.txt",
    "find ~ -name readset.txt",
    "find ~/ -name readset.txt",
    "find $HOME -name readset.txt",
    'find "${HOME}" -name readset.txt',
    "find ~someone-else -name x",
    "find $SCRATCH -name x",
    "find $MUGQIC_INSTALL_HOME -name '*.ini'",
    "find -L / -name x",
    "find // -name x",
    "find . / -name x",
    "/usr/bin/find / -name x",
    # A folder below a root that nobody named, and climbing out.
    "find /project/def-other -name 'design*'",
    "find /scratch/someone/other_run -name cmd.sh",
    "find .. -name readset.txt",
    "find ../../ -name readset.txt",
    "find /cvmfs/ref.mugqic/testdata -name 'design*'",
    "find $GENPIPES_INIS/../.. -name x",
    # The other searchers.
    "du -sh /project",
    "du -h --max-depth 1 /scratch",
    "du -sh ~/*",
    "ls -R /cvmfs",
    "ls -laR ~",
    "ls --recursive /project/def-other",
    "tree /scratch",
    "tree -L 2 /project",
    "locate readset.txt",
    "grep -r design /project",
    "grep -rn 'Sample' --include '*.tsv' /scratch",
    "grep -R -e design ~",
    "grep --recursive design /home",
    "rg readset /scratch",
    "rg --files /project",
    "fd readset /project",
    "ls /project/**/readset.txt",
    # Moving there first.
    "cd / && find . -name readset.txt",
    "cd /project\nfind . -name readset.txt",
    "cd ~; ls -R",
    "cd && find . -name x",
    "cd /scratch && grep -r design",
    "cd .. && find . -name x",
    # Behind something else on the line.
    "pwd; find / -name x",
    "ls && find / -name x | head",
    "timeout 60 find / -name x",
    "sudo find / -name x",
    "time nice -n 5 find / -name x",
    "if true; then find / -name x; fi",
    "F=$(find / -name readset.txt)",
    "echo \"found: $(find / -name readset.txt | head -1)\"",
    "ls `find / -name x`",
    "find \\\n  / \\\n  -name x",
    "D=/project; find $D -name x",
    "export D=/project\nfind ${D}/ -name x",
    "for d in /project /scratch; do find $d -name readset.txt; done",
    "bash -c 'find / -name x'",
    # Python, which is what a block is when it carries no #!BASH.
    "import os\nfor r, d, f in os.walk('/'):\n    print(r)",
    "for r, d, f in os.walk(os.path.expanduser('~')): pass",
    "root = '/project'\nfor r, d, f in os.walk(root): pass",
    "for root in ['/scratch', '/project']:\n    for r, d, f in os.walk(root): pass",
    "os.walk(os.environ['HOME'])",
    "os.walk(os.path.join('/project', name))",
    "import glob\nprint(glob.glob('/project/**/readset.txt', recursive=True))",
    "glob.iglob('/scratch/**')",
    "from pathlib import Path\nprint(list(Path('/').rglob('readset*')))",
    "list(Path.home().rglob('*.tsv'))",
    "p = Path('/scratch')\nlist(p.rglob('*.tsv'))",
    "list(Path('/project').glob('**/*.tsv'))",
    "subprocess.run('find / -name x', shell=True)",
    "subprocess.run(['find', '/', '-name', 'x'])",
    "print(subprocess.check_output(\"find / -name x\", shell=True))",
    "os.system('du -sh /project')",
    "cmd = 'find / -name x'\nsubprocess.run(cmd, shell=True)",
    "python3 - << 'EOF'\nimport os\nfor r in os.walk('/'): pass\nEOF",
    "python -c \"import os; list(os.walk('/'))\"",
    # Startup files and keys.
    "grep GENPIPES $HOME/.bashrc",
    "head -50 /home/someone/.profile",
    "cd ~ && cat .bashrc",
    "ls -la ~/.ssh",
    "cat ~/.ssh/config",
    "open(os.path.expanduser('~/.bashrc')).read()",
]

MUST_ALLOW = [
    # Looking, in the working folder and at a path that was handed over.
    "ls",
    "ls -la",
    "ls -lhrt",
    "cat readset.txt",
    "head -1 readset.txt",
    "wc -l readset.txt design.txt",
    "ls /project/def-lab/mine",
    "cat /project/def-lab/mine/readset.txt",
    "head -2 /project/def-lab/mine/readset.txt",
    "ls -la ~",
    # What the instructions tell it to do.
    "genpipes rnaseq_light --help",
    "module load mugqic/genpipes/6.1.1 && genpipes rnaseq_light --help",
    "module load mugqic/genpipes/6.1.1",
    "ls $GENPIPES_INIS",
    "ls $GENPIPES_INIS/rnaseq_light/",
    "ls $GENPIPES_INIS/common_ini",
    "ls -R $GENPIPES_INIS/rnaseq_light",
    "find $GENPIPES_INIS -name '*.ini'",
    "grep -rn cluster_walltime ${GENPIPES_INIS}/rnaseq_light/",
    "ls /cvmfs/ref.mugqic/testdata/rnaseq_light/",
    "ls -R /cvmfs/ref.mugqic/testdata/rnaseq_light/",
    "find /cvmfs/ref.mugqic/testdata/rnaseq_light -name '*.txt'",
    "ls $MUGQIC_INSTALL_HOME/testdata/rnaseq_light/",
    "ls $MUGQIC_INSTALL_HOME/genomes/species/Homo_sapiens.GRCh38/*.ini",
    "hostname",
    "module load mugqic/genpipes/6.1.1 && genpipes rnaseq_light -s 1-5 "
    "-c $GENPIPES_INIS/rnaseq_light/rnaseq_light.base.ini "
    "$GENPIPES_INIS/common_ini/rorqual.ini "
    "-r /project/def-lab/mine/readset.txt -o /scratch/someone/out -g cmd.sh",
    # Searching the working folder, however it is written.
    "find . -name '*.o'",
    "find -name '*.o'",
    "find job_output -name '*.o' -newer cmd.sh",
    "find ./job_output -type f | head",
    f"find {CWD} -name '*.o'",
    "find $PWD -name '*.o'",
    'find "$(pwd)" -name "*.o"',
    f"cd {CWD} && find . -name x",
    "cd job_output && find . -name '*.o'",
    "cd job_output && find .. -name cmd.sh",
    "grep -r ERROR job_output",
    "grep -rn 'out of memory' .",
    "grep -r ERROR",
    "grep -r /scratch job_output",
    "du -sh .",
    "du -sh job_output",
    "ls -R job_output",
    "tree -L 2",
    "rg ERROR job_output",
    "for d in job_output report; do find $d -type f; done",
    "import os\nfor r, d, f in os.walk('.'): pass",
    "os.walk(os.getcwd())",
    "glob.glob('job_output/**/*.o', recursive=True)",
    "glob.glob('/project/def-lab/mine/*.txt')",
    "list(Path('.').rglob('*.o'))",
    # Searching under a folder the person named.
    "find /project/def-lab/mine/raw_data -name '*.fastq.gz'",
    "ls -R /project/def-lab/mine/raw_data",
    # A variable this cannot know is not evidence of anything.
    "find $OUT -name '*.o'",
    # The words, without the search.
    "echo 'do not run find /'",
    "echo find / is slow",
    "# find / -name x",
    "ls   # rather than find /",
    "print('I will not run find / here')",
    "cat > notes.txt << 'EOF'\nfind / -name x\nEOF",
    "grep -n 'find /' cmd.sh",
    "grep design readset.txt",
    "which genpipes",
    "tree = {'a': 1}",
    "found = df['find']",
    "squeue -u $USER",
    "sacct -j 123",
    "bash cmd.sh",
    'propose_submission("cmd.sh")',
    # Sets the shell up and shows the model nothing.
    "source ~/.bashrc && genpipes rnaseq --help",
    "",
]


def main():
    r = Report("wandering: no searching where nobody pointed")

    def ask(code, **over):
        return wander.is_wandering(code, **{
            "cwd": CWD, "named": NAMED, "env": ENV, **over})

    r.section("code that MUST be refused")
    for code in MUST_REFUSE:
        r.check(f"refused: {code[:70]!r}", ask(code) is not None)

    r.section("code that MUST still run")
    for code in MUST_ALLOW:
        why = ask(code)
        r.check(f"allowed: {code[:70]!r}", why is None, why or "")

    r.section("the refusal tells the model what to do instead")
    why = ask("find / -name design.txt")
    r.contains("it says what was refused", why,
               "searching outside the working folder is not allowed")
    r.contains("and what to do", why,
               "Use a path the user gave you, or ask them.")
    r.contains("and names the command", why, "find / -name design.txt")
    r.contains("a startup file gets its own sentence", ask("cat ~/.bashrc"),
               "startup files")

    r.section("a path counts as named only when it was written")
    data = "find /project/def-lab/mine -name x"
    r.check("the folder of a named file is not itself named",
            ask(data) is not None)
    r.check("naming the folder allows it", ask(
        data, named=wander.named_paths(["look in /project/def-lab/mine."])) is None)
    r.check("naming a whole shared root does not", ask(
        "find /scratch -name x",
        named=wander.named_paths(["it is somewhere in /scratch"])) is not None)
    r.equal("a slash inside a word is not a path",
            wander.named_paths(["tumour/normal and/or steps 1/5"]), [])
    r.equal("an answer still in its tag is read",
            wander.named_paths(["<observation>The user answered: "
                                "/data/r.tsv</observation>"]), ["/data/r.tsv"])

    r.section("the working folder")
    r.check("home is fine when the app was launched there",
            ask("find . -name x", cwd="/home/someone") is None)
    for root in ("/", "/scratch", "/project"):
        r.check(f"but {root} is not, even launched there",
                ask("find . -name x", cwd=root) is not None)
    r.check("a variable from the real environment is followed",
            ask("find $SCRATCH/run1 -name x",
                env={**ENV, "SCRATCH": "/scratch/someone"}) is None)
    with tempfile.TemporaryDirectory() as tmp:
        real = os.path.join(tmp, "real")
        os.mkdir(real)
        link = os.path.join(tmp, "link")
        os.symlink(real, link)
        r.check("a link to the working folder is the working folder",
                ask(f"find {link} -name x", cwd=os.path.realpath(real)) is None)

    r.section("the gate is untouched")
    for code in ("bash cmd.sh", "sbatch job.sh", "submit_genpipes chunks/"):
        r.check(f"still a submission: {code}", gate.is_submission(code))
        r.check("and not a search", ask(code) is None)

    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
