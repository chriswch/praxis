import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


class PrError(Exception):
    pass


def git(*args, cwd):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        raise PrError(f"git {' '.join(args)}: {(result.stderr or result.stdout).strip()}")
    return result.stdout.rstrip("\n")


def git_ok(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True).returncode == 0


def gh(*args, cwd, input=None):
    try:
        result = subprocess.run(["gh", *args], cwd=cwd, input=input, capture_output=True, text=True)
    except FileNotFoundError:
        raise PrError("gh is not installed")
    if result.returncode != 0:
        raise PrError(f"gh {' '.join(args[:4])}: {(result.stderr or result.stdout).strip()}")
    return result.stdout.strip()


def is_commit(ref, cwd):
    return git_ok("rev-parse", "-q", "--verify", f"{ref}^{{commit}}", cwd=cwd)


def add_exclude(folder, cwd):
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd))
    if common.resolve().parent / ".praxis" not in (folder, *folder.parents):
        return
    exclude = common / "info" / "exclude"
    text = exclude.read_text() if exclude.exists() else ""
    if ".praxis/" not in text.splitlines():
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text(text + ("" if text.endswith("\n") or not text else "\n") + ".praxis/\n")


def text_file(folder, index):
    return folder / f"{index}.md"


def title(path):
    try:
        first = path.read_text(encoding="utf-8").split("\n", 1)[0]
    except FileNotFoundError:
        raise PrError(f"{path} is missing")
    if not first.startswith("# ") or not first[2:].strip():
        raise PrError(f"{path}: the first line must be '# <title>'")
    return first[2:].strip()


def body_file(path):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as file:
        file.write(path.read_text(encoding="utf-8").partition("\n")[2].lstrip("\n"))
    return file.name


class Pr:
    def __init__(self, folder, index, start, tip, branch):
        self.index = index
        self.start = start
        self.tip = tip
        self.branch = branch
        self.file = text_file(folder, index)
        self.inline_file = folder / f"{index}.inline.json"
        self.comment_file = folder / f"{index}.comment.md"

    def added_lines(self, path, cwd):
        diff = git("diff", "-U0", self.start, self.tip, "--", path, cwd=cwd)
        lines = set()
        for start, count in re.findall(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff, re.M):
            lines.update(range(int(start), int(start) + int(count or 1)))
        return lines

    def inline_comments(self, cwd):
        if not self.inline_file.exists():
            return []
        try:
            comments = json.loads(self.inline_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise PrError(f"{self.inline_file}: {error}")
        shape = {"path": str, "line": int, "body": str}
        if not isinstance(comments, list) or not all(
            isinstance(comment, dict) and comment.keys() == shape.keys()
            and all(isinstance(comment[key], kind) for key, kind in shape.items())
            for comment in comments
        ):
            raise PrError(f'{self.inline_file} must be a JSON list of {{"path": ..., "line": ..., "body": ...}}')
        off = [f"{comment['path']}:{comment['line']}" for comment in comments if comment["line"] not in self.added_lines(comment["path"], cwd)]
        if off:
            raise PrError(f"{self.inline_file}: not on a line PR {self.index} adds: {', '.join(off)}")
        return comments

    def checked(self, cwd):
        return title(self.file), self.inline_comments(cwd)


def stack(folder_arg, base, specs, cwd):
    folder = Path(folder_arg).resolve()
    if not folder.is_dir():
        raise PrError(f"{folder_arg} is not a folder")
    base_ref = f"origin/{base}" if is_commit(f"origin/{base}", cwd) else base
    if not is_commit(base_ref, cwd):
        raise PrError(f"no branch {base} here or on origin")
    prs, start = [], None
    for index, spec in enumerate(specs, 1):
        commit, _, branch = spec.partition(":")
        if not is_commit(commit, cwd):
            raise PrError(f"{commit} is not a commit")
        tip = git("rev-parse", f"{commit}^{{commit}}", cwd=cwd)
        if start is None:
            start = git("merge-base", base_ref, tip, cwd=cwd)
        elif not git_ok("merge-base", "--is-ancestor", start, tip, cwd=cwd):
            raise PrError(f"PR {index - 1}'s tip is not an ancestor of PR {index}'s: list the commits in stack order")
        if tip == start:
            raise PrError(f"PR {index} holds no commit")
        prs.append(Pr(folder, index, start, tip, branch))
        start = tip
    add_exclude(folder, cwd)
    return prs


def check_branches(prs, base):
    branches = [pr.branch for pr in prs]
    if not all(branches):
        raise PrError("give every PR its branch: <commit>:<branch>")
    if len(set(branches)) != len(branches):
        raise PrError("branch names must be unique")
    invalid = [name for name in branches if not git_ok("check-ref-format", "--branch", name, cwd=None)]
    if invalid:
        raise PrError(f"not valid branch names: {', '.join(invalid)}")
    if base in branches:
        raise PrError(f"{base} is the base branch: give every PR a branch of its own")
    nested = sorted({name for name in branches for other in branches if other.startswith(name + "/")})
    if nested:
        raise PrError(f"these names would contain other branch names and cannot both exist: {', '.join(nested)}")


def cmd_check(args, cwd):
    for pr in stack(args.folder, args.base, args.commits, cwd):
        name, comments = pr.checked(cwd)
        extras = [f"{len(comments)} inline"] + (["PR comment"] if pr.comment_file.exists() else [])
        print(f"pr: {pr.index} {name} ({', '.join(extras)})")


def cmd_publish(args, cwd):
    prs = stack(args.folder, args.base, args.prs, cwd)
    check_branches(prs, args.base)
    checked = [pr.checked(cwd) for pr in prs]
    try:
        view = subprocess.run(["gh", "repo", "view", "--json", "name"], cwd=cwd, capture_output=True, text=True)
    except FileNotFoundError:
        raise PrError("gh is not installed")
    if view.returncode != 0:
        raise PrError(
            f"gh cannot open this repository, so nothing was pushed: {(view.stderr or view.stdout).strip()}. "
            "Log gh in with an account that can see it, then publish again"
        )
    for pr in prs:
        git("push", "-q", "origin", f"{pr.tip}:refs/heads/{pr.branch}", cwd=cwd)
    base = args.base
    for pr, (name, comments) in zip(prs, checked):
        body = body_file(pr.file)
        try:
            url = gh(
                "pr", "create", "--head", pr.branch, "--base", base, "--title", name, "--body-file", body,
                *(["--draft"] if args.draft else []),
                cwd=cwd,
            )
        finally:
            os.unlink(body)
        print(f"pr: {pr.index} {url}")
        number = url.rstrip("/").rsplit("/", 1)[-1]
        for comment in comments:
            gh(
                "api", "--method", "POST", f"repos/{{owner}}/{{repo}}/pulls/{number}/comments", "--input", "-",
                cwd=cwd, input=json.dumps({**comment, "commit_id": pr.tip, "side": "RIGHT"}),
            )
        if pr.comment_file.exists():
            gh("pr", "comment", url, "--body-file", str(pr.comment_file), cwd=cwd)
        base = pr.branch


def cmd_edit(args, cwd):
    folder = Path(args.folder).resolve()
    targets = []
    for spec in args.prs:
        index, _, number = spec.partition(":")
        if not index.isdigit() or not number:
            raise PrError(f"{spec}: give <index>:<PR number or URL>")
        path = text_file(folder, index)
        title(path)
        targets.append((path, number))
    for path, number in targets:
        body = body_file(path)
        try:
            gh("pr", "edit", number, "--body-file", body, cwd=cwd)
        finally:
            os.unlink(body)
        print(f"edited: {number} from {path}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pr", description="Check and publish pull requests for commits that already exist.")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check each PR's title line and inline comments")
    check.add_argument("folder", help="the folder that holds <i>.md, <i>.inline.json and <i>.comment.md")
    check.add_argument("base", help="the branch the first PR merges into")
    check.add_argument("commits", nargs="+", help="each PR's tip commit, in stack order")
    publish = commands.add_parser("publish", help="push a branch per PR and open the stacked PRs")
    publish.add_argument("--draft", action="store_true", help="open the PRs as drafts")
    publish.add_argument("folder")
    publish.add_argument("base")
    publish.add_argument("prs", nargs="+", metavar="commit:branch", help="each PR's tip commit and its branch, in stack order")
    edit = commands.add_parser("edit", help="replace open PRs' descriptions with their files")
    edit.add_argument("folder")
    edit.add_argument("prs", nargs="+", metavar="index:pr", help="the file's index and the PR's number or URL")
    args = parser.parse_args(argv)
    try:
        {"check": cmd_check, "publish": cmd_publish, "edit": cmd_edit}[args.command](args, Path.cwd())
    except PrError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
