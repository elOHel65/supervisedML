"""Bundles your CSC 492 / ITC 492 Senior Design repository and LaTeX paper into one .txt file.

Run this from the TOP FOLDER of your Senior Design project repository:

    python3 munger.py

It asks for your Student ID, your Name, your Course (CSC 492 or ITC 492), and your
Project Title, then writes:

    <ID>_<Name>_final_bundle.txt

containing:
  1. Your git commit history (commits, distinct days, authors, and working tree status)
  2. Your full project directory tree
  3. A SHA-256 manifest of your compiled PDF paper(s), lockfiles, and binary/data files
  4. The full text of your 25-30 page LaTeX research paper source (.tex, .bib) and
     every source, test, configuration, and documentation file in your project.

Upload <ID>_<Name>_final_bundle.txt to the "Senior Design Munged Bundle Upload"
assignment on Canvas before 11:59 PM on Sunday, December 13, 2026 to unlock your
2-hour Senior Design Final Exam on Monday, December 14, 2026. You may upload updated
bundles as often as you work; the latest bundle uploaded before the cutoff is graded.

DO NOT MODIFY THIS FILE. Every bundle records the SHA-256 of the script that
produced it, and that digest is checked against the published one when your
submission is graded. A modified munger is treated as a submission integrity
problem, not a clever workaround.
"""

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime

# LaTeX paper extensions (highlighted in header summary and bundled in full).
LATEX_EXTENSIONS = {'.tex', '.bib', '.bst', '.cls', '.sty', '.ltx'}

# Source, config, test, and documentation files copied into the bundle.
TEXT_EXTENSIONS = LATEX_EXTENSIONS | {
    # Python & Notebooks
    '.py', '.ipynb',
    # Web / JS / TS
    '.js', '.mjs', '.cjs', '.ts', '.tsx', '.jsx', '.vue', '.svelte',
    '.html', '.htm', '.css', '.scss', '.sass',
    # JVM / Android / Kotlin
    '.java', '.kt', '.kts', '.gradle', '.groovy', '.scala',
    # C / C++ / Objective-C
    '.c', '.h', '.cpp', '.cc', '.cxx', '.hpp', '.hh', '.m', '.mm',
    # C# / .NET
    '.cs', '.csproj', '.sln', '.fs',
    # Systems / Go / Rust / Swift / Dart / Mobile
    '.go', '.rs', '.swift', '.dart',
    # Scripting / Backend / Data / Query
    '.php', '.rb', '.pl', '.lua', '.r', '.R', '.jl',
    '.sql', '.prisma', '.graphql', '.gql', '.proto',
    '.sh', '.bash', '.zsh', '.bat', '.cmd', '.ps1',
    # Docs / Config / Markup
    '.md', '.rst', '.txt', '.csv', '.tsv', '.json', '.toml', '.cfg', '.ini',
    '.yml', '.yaml', '.xml', '.properties', '.conf', '.svg',
    '.mmd', '.puml', '.uml', '.dot', '.pseudo',
}

TEXT_NAMES = {
    'Makefile', 'makefile', 'CMakeLists.txt', 'Dockerfile', 'Containerfile',
    'docker-compose.yml', 'docker-compose.yaml', 'Procfile', 'requirements.txt',
    'Pipfile', 'pyproject.toml', 'setup.py', 'setup.cfg', 'package.json',
    'tsconfig.json', 'Cargo.toml', 'go.mod', 'pom.xml', 'Gemfile',
    '.gitignore', '.dockerignore', '.env.example', 'LICENSE', 'README', 'VERSION',
}

# Dependency lockfiles: checksummed in the manifest rather than dumped line-by-line.
LOCKFILE_NAMES = {
    'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml', 'bun.lockb',
    'poetry.lock', 'Pipfile.lock', 'Cargo.lock', 'go.sum', 'composer.lock',
    'Gemfile.lock', 'Podfile.lock', 'pubspec.lock', 'gradle.lockfile',
}

# Binary data, model weights, databases, and compiled PDFs: checksummed in manifest.
MANIFEST_EXTENSIONS = {
    '.pdf',
    '.binary', '.npy', '.npz', '.pkl', '.pickle', '.bin', '.dat', '.h5', '.hdf5',
    '.pt', '.pth', '.onnx', '.tflite', '.pb', '.safetensors', '.weights',
    '.sqlite', '.sqlite3', '.db', '.parquet', '.feather', '.arrow',
    '.zip', '.tar', '.gz', '.tgz', '.7z', '.jar', '.war', '.apk', '.aab',
}

IGNORE_DIRS = {
    '.git', '.hg', '.svn', '.idea', '.vscode', '.vs', '__pycache__',
    '.pytest_cache', '.mypy_cache', '.ruff_cache', '.ipynb_checkpoints',
    'venv', '.venv', 'env', '.env', 'node_modules', 'bower_components',
    'build', 'dist', 'out', 'target', 'bin', 'obj', '_build', 'coverage',
    '.next', '.nuxt', '.svelte-kit', '.angular', '.gradle', '.dart_tool',
    'Pods', 'DerivedData', 'cmake-build-debug', 'cmake-build-release',
    'Debug', 'Release', '.tox', '.eggs',
}

MAX_TEXT_BYTES = 250 * 1024      # larger text files are truncated
HEAD_LINES, TAIL_LINES = 80, 30  # kept from a truncated file
WARN_BUNDLE_BYTES = 2048 * 1024  # warn above 2 MB total bundle size


def clean_string(text):
    """Removes special characters to create a safe filename."""
    return re.sub(r'[^a-zA-Z0-9]', '_', text.strip())


def is_bundle(filename):
    """True for any bundle this script has produced, so a re-run never includes an old one."""
    return filename.endswith('_bundle.txt')


def sha256_file(path):
    """SHA-256 of a file, read in chunks so large files do not fill memory."""
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def self_digest():
    """SHA-256 of this script, so a grader can confirm it was not modified."""
    try:
        return sha256_file(os.path.abspath(__file__))
    except OSError as e:
        return f"[could not hash munger.py: {e}]"


def kind_of(name):
    """'text', 'lockfile', 'pdf', 'data', or 'other' for a file name."""
    if name in LOCKFILE_NAMES:
        return 'lockfile'
    ext = os.path.splitext(name)[1].lower()
    if ext == '.pdf':
        return 'pdf'
    if name in TEXT_NAMES or ext in TEXT_EXTENSIONS:
        return 'text'
    if ext in MANIFEST_EXTENSIONS:
        return 'data'
    return 'other'


def walk(root_dir):
    """Every file in the project, as (path, relative path), skipping hidden and ignored folders."""
    for current, dirs, files in os.walk(root_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in IGNORE_DIRS)
        for name in sorted(files):
            if is_bundle(name) or (name.startswith('.') and name not in TEXT_NAMES):
                continue
            path = os.path.join(current, name)
            yield path, os.path.relpath(path, root_dir)


def human(size):
    """A human-readable file size."""
    for unit in ('B', 'KB', 'MB', 'GB'):
        if size < 1024 or unit == 'GB':
            return f"{size:.0f} {unit}" if unit == 'B' else f"{size:.1f} {unit}"
        size /= 1024


def generate_tree(dir_path, prefix=""):
    """The directory structure as text, with file sizes."""
    lines = []
    try:
        items = sorted(os.listdir(dir_path))
    except PermissionError:
        return ""
    items = [
        i for i in items
        if not is_bundle(i)
        and not (i.startswith('.') and i not in TEXT_NAMES)
        and not (os.path.isdir(os.path.join(dir_path, i)) and (i in IGNORE_DIRS or i.startswith('.')))
    ]
    for n, item in enumerate(items):
        path = os.path.join(dir_path, item)
        last = n == len(items) - 1
        if os.path.isdir(path):
            lines.append(f"{prefix}{'└── ' if last else '├── '}{item}/")
            sub = generate_tree(path, prefix + ('    ' if last else '│   '))
            if sub:
                lines.append(sub)
        else:
            try:
                sz = human(os.path.getsize(path))
            except OSError:
                sz = "?"
            lines.append(f"{prefix}{'└── ' if last else '├── '}{item}  ({sz})")
    return "\n".join(lines)


def git(root_dir, *args):
    """Output of a git command, or None if git or the repository is unavailable."""
    try:
        r = subprocess.run(['git', *args], cwd=root_dir, capture_output=True, text=True, timeout=30)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def git_section(root_dir):
    """Commit summary, remote origin URL, uncommitted changes, and the full commit log."""
    if not os.path.isdir(os.path.join(root_dir, '.git')):
        return ("[No .git directory found here. Run this script from your repository's top folder.\n"
                " Your commit history is graded and cannot be credited without one.]\n"), False
    remote = (git(root_dir, 'config', '--get', 'remote.origin.url') or '').strip()
    log = git(root_dir, 'log', '--date=short', '--pretty=format:%h  %ad  %an  %s')
    if not log or not log.strip():
        return "[Git repository found, but it has no commits.]\n", False
    rows = log.strip().splitlines()
    dates = sorted({r.split()[1] for r in rows if len(r.split()) > 1})
    authors = sorted({r.split('  ')[2] for r in rows if len(r.split('  ')) > 2})
    out = []
    if remote:
        out.append(f"Remote Origin: {remote}")
    out.append(
        f"Commits: {len(rows)}   Distinct days: {len(dates)}   "
        f"First: {dates[0] if dates else '?'}   Last: {dates[-1] if dates else '?'}"
    )
    out.append(f"Authors: {', '.join(authors)}")
    out.append("")
    status = git(root_dir, 'status', '--porcelain') or ''
    dirty = [ln for ln in status.splitlines() if ln.strip() and not is_bundle(ln.split()[-1])]
    if dirty:
        out.append("UNCOMMITTED CHANGES (not in your commit history):")
        out.extend(f"  {ln}" for ln in dirty[:40])
        if len(dirty) > 40:
            out.append(f"  ... and {len(dirty) - 40} more")
        out.append("")
    out.append(log.strip())
    return "\n".join(out) + "\n", bool(dirty)


def strip_notebook(path):
    """A notebook's cells as plain text, outputs removed."""
    try:
        with open(path, encoding='utf-8') as f:
            nb = json.load(f)
    except (OSError, ValueError) as e:
        return f"[Could not read notebook: {e}]\n"
    out = []
    for n, cell in enumerate(nb.get('cells', []), 1):
        source = cell.get('source', '')
        source = ''.join(source) if isinstance(source, list) else source
        out.append(f"# %% [{cell.get('cell_type', 'cell')} {n}]\n{source.rstrip()}\n")
    return "\n".join(out) + "\n[outputs removed by munger.py]\n"


def read_text(path, size):
    """A text file's contents, truncated above MAX_TEXT_BYTES. Returns (text, truncated)."""
    if path.endswith('.ipynb'):
        return strip_notebook(path), False
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        if size <= MAX_TEXT_BYTES:
            return f.read(), False
        lines = f.readlines()
    if len(lines) <= HEAD_LINES + TAIL_LINES:
        text = ''.join(lines)
        return text[:MAX_TEXT_BYTES] + f"\n[... truncated by munger.py at {MAX_TEXT_BYTES} bytes ...]\n", True
    cut = len(lines) - HEAD_LINES - TAIL_LINES
    return (
        ''.join(lines[:HEAD_LINES])
        + f"[... {cut} lines ({len(lines)} in total) left out by munger.py; "
          f"the full file's SHA-256 is in the DATA & PDF MANIFEST ...]\n"
        + ''.join(lines[-TAIL_LINES:])
    ), True


def ask_course():
    """Returns 'CSC 492' or 'ITC 492', or None if unusable."""
    print("\nWhich Senior Design section are you enrolled in?")
    print("  1. CSC 492 (Computer Science Senior Design)")
    print("  2. ITC 492 (Information Technology Senior Design)")
    choice = input("Enter 1 or 2: ").strip().upper()
    mapping = {
        '1': 'CSC 492', 'CSC 492': 'CSC 492', 'CSC492': 'CSC 492', '492': 'CSC 492', 'CSC': 'CSC 492',
        '2': 'ITC 492', 'ITC 492': 'ITC 492', 'ITC492': 'ITC 492', 'CTC 492': 'ITC 492', 'ITC': 'ITC 492',
    }
    return mapping.get(choice)


def environment():
    """Python and platform version info."""
    return f"Python {platform.python_version()} | {platform.system()} {platform.machine()}"


def main():
    print("=== CSC 492 / ITC 492 Senior Design Repository & Paper Bundler ===")
    student_id = input("Enter your Student ID: ").strip()
    student_name = input("Enter your First and Last Name: ").strip()
    if not student_id or not student_name:
        print("Error: Student ID and Name are required.")
        return 1
    course = ask_course()
    if course is None:
        print("Error: enter 1 for CSC 492 or 2 for ITC 492.")
        return 1
    project_title = input("Enter your Senior Design Project Title: ").strip() or "Senior Design Project"

    root_dir = os.getcwd()
    output_filename = f"{clean_string(student_id)}_{clean_string(student_name)}_final_bundle.txt"

    bundled, manifest, skipped = [], [], []
    latex_files, pdf_files = [], []

    for path, rel in walk(root_dir):
        if os.path.basename(path) == os.path.basename(__file__) and os.path.abspath(path) == os.path.abspath(__file__):
            continue
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        kind = kind_of(name)

        if ext in LATEX_EXTENSIONS:
            latex_files.append(rel)

        if kind == 'text':
            text, truncated = read_text(path, size)
            bundled.append((rel, text, truncated, ext in LATEX_EXTENSIONS))
            if truncated:
                manifest.append((rel, size, path, 'text file, truncated in bundle'))
        elif kind == 'pdf':
            pdf_files.append(rel)
            manifest.append((rel, size, path, 'compiled PDF document'))
        elif kind == 'lockfile':
            manifest.append((rel, size, path, 'dependency lockfile, checksummed only'))
        elif kind == 'data':
            manifest.append((rel, size, path, 'binary/data archive, checksummed only'))
        else:
            skipped.append((rel, size))

    # Order bundled files so LaTeX paper files (.tex, .bib) appear first, followed by code/docs
    bundled.sort(key=lambda item: (0 if item[3] else 1, item[0]))

    history, dirty = git_section(root_dir)
    sections = []
    sections.append(
        f"STUDENT NAME: {student_name}\n"
        f"STUDENT ID: {student_id}\n"
        f"COURSE: {course}\n"
        f"PROJECT TITLE: {project_title}\n"
        f"SUBMISSION: Senior Design Final Deliverables & Final Exam Bundle\n"
        f"CREATED: {datetime.now().astimezone().isoformat(timespec='seconds')}\n"
        f"ENVIRONMENT: {environment()}\n"
        f"MUNGER SHA-256: {self_digest()}\n"
        f"LATEX PAPER SOURCE FILES ({len(latex_files)}): {', '.join(latex_files) if latex_files else 'NONE FOUND'}\n"
        f"COMPILED PDF FILES ({len(pdf_files)}): {', '.join(pdf_files) if pdf_files else 'NONE FOUND'}\n"
    )
    sections.append("GIT COMMIT HISTORY:\n" + history)
    sections.append("PROJECT STRUCTURE:\n" + generate_tree(root_dir) + "\n")

    lines = ["DATA & PDF MANIFEST (checksummed, not copied in full):"]
    if manifest:
        for rel, size, path, note in manifest:
            digest = sha256_file(path)
            mtime = datetime.fromtimestamp(os.path.getmtime(path)).isoformat(timespec='seconds')
            lines.append(f"  {rel}\n      {human(size)}  modified {mtime}\n      sha256 {digest}  ({note})")
    else:
        lines.append("  (none)")
    sections.append("\n".join(lines) + "\n")

    lines = ["FILES NOT BUNDLED (images, media, and other binary assets):"]
    if skipped:
        lines.extend(f"  {rel:<56} {human(size):>10}" for rel, size in skipped)
    else:
        lines.append("  (none)")
    sections.append("\n".join(lines) + "\n")

    body = ["BUNDLED PAPER & PROJECT SOURCE FILES:\n"]
    for rel, text, truncated, is_latex in bundled:
        tags = []
        if is_latex:
            tags.append("LaTeX paper source")
        if truncated:
            tags.append("truncated")
        tag_str = f" ({'; '.join(tags)})" if tags else ""
        body.append(f"--- START FILE: {rel}{tag_str} ---\n{text}\n--- END FILE: {rel} ---\n")
    sections.append("\n".join(body))

    with open(output_filename, 'w', encoding='utf-8') as out:
        out.write(("\n" + "=" * 40 + "\n\n").join(sections))

    total = os.path.getsize(output_filename)
    print(f"\nBundled {len(bundled)} text/source files ({len(latex_files)} LaTeX paper file(s)); "
          f"{len(manifest)} file(s) checksummed in the manifest.")
    print(f"Output saved to: {output_filename} ({human(total)})")

    if not latex_files:
        print("\nWARNING: No LaTeX source files (.tex / .bib) were found in this repository!")
        print("Your 25-30 page research paper LaTeX source (.tex and .bib) MUST be placed inside")
        print("your repository (for example, in a paper/ folder) and committed to git before you")
        print("generate your final bundle for the Final Exam.")
    if dirty:
        print("\nWARNING: You have uncommitted changes in your working tree. Commit them to git and run munger.py again.")
    if total > WARN_BUNDLE_BYTES:
        print(f"\nWARNING: The bundle is {human(total)}. Check for large generated text files or logs that do not belong.")
    if not bundled:
        print("\nWARNING: This bundle contains no source or LaTeX files.")
        print("Make sure you are running python3 munger.py from the top folder of your project repository.")
        return 1

    print("\nNext steps:")
    print(f"  1. Open {output_filename} in a text editor and verify both your code and LaTeX paper (.tex) are inside.")
    print("  2. Upload it to 'Senior Design Munged Bundle Upload (Unlocks Final Exam)' on Canvas")
    print("     by Sunday, December 13, 2026 at 11:59 PM to unlock your 2-hour Final Exam on Monday, December 14.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
