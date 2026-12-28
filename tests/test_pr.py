import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PR = ROOT / "plugin" / "skills" / "writing-pull-requests" / "scripts" / "pr.py"
GH = (
    "#!/usr/bin/env python3\n"
    "import json, os, sys\n"
    "args = sys.argv[1:]\n"
    "if args[:2] == ['repo', 'view']:\n"
    "    sys.exit(int(os.environ.get('GH_REPO_VIEW_EXIT', '0')))\n"
    "path = os.environ['GH_LOG']\n"
    "opened = sum(line.startswith('{\"args\": [\"pr\", \"create\"') for line in open(path)) if os.path.exists(path) else 0\n"
    "call = {'args': args}\n"
    "if '--body-file' in args:\n"
    "    call['body'] = open(args[args.index('--body-file') + 1]).read()\n"
    "if '--input' in args:\n"
    "    call['input'] = json.load(sys.stdin)\n"
    "with open(path, 'a') as log:\n"
    "    log.write(json.dumps(call) + '\\n')\n"
    "if args[:2] == ['pr', 'create']:\n"
    "    print(f'https://github.example/o/r/pull/{10 + opened}')\n"
)


class Repo:
    def __init__(self, tmp):
        self.tmp = tmp
        gitconfig = tmp / "gitconfig"
        gitconfig.write_text("")
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text(GH)
        (bin_dir / "gh").chmod(0o755)
        self.gh_log = tmp / "gh.log"
        self.env = {
            **os.environ,
            "HOME": str(tmp),
            "GIT_CONFIG_GLOBAL": str(gitconfig),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "GH_LOG": str(self.gh_log),
        }
        self.origin = tmp / "origin.git"
        self.main = tmp / "main"
        self.texts = self.main / ".praxis" / "pr" / "pay"
        self.git(tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        self.git(tmp, "clone", "-q", str(self.origin), str(self.main))
        self.commit("src/app.txt", "v1\n", "Initial commit")
        self.git(self.main, "push", "-q", "origin", "main")
        self.git(self.main, "checkout", "-q", "-b", "work")
        self.texts.mkdir(parents=True)

    def git(self, cwd, *args):
        result = subprocess.run(["git", *args], cwd=cwd, env=self.env, capture_output=True, text=True)
        if result.returncode != 0:
            raise AssertionError(f"git {args} exited {result.returncode}\n{result.stderr}")
        return result.stdout.strip()

    def commit(self, relative, text, message):
        path = self.main / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git(self.main, "add", relative)
        self.git(self.main, "commit", "-q", "-m", message)
        return self.git(self.main, "rev-parse", "HEAD")

    def text(self, name, content):
        path = self.texts / name
        path.write_text(content)
        return path

    def pr(self, *args, check=True):
        result = subprocess.run([sys.executable, str(PR), *args], cwd=self.main, env=self.env, capture_output=True, text=True)
        if check and result.returncode != 0:
            raise AssertionError(f"pr {args} exited {result.returncode}\n{result.stdout}\n{result.stderr}")
        return result

    def gh_calls(self):
        return [json.loads(line) for line in self.gh_log.read_text().splitlines()] if self.gh_log.exists() else []

    def remote_heads(self):
        return self.git(self.main, "ls-remote", "--heads", str(self.origin)).count("refs/heads/")


class PrTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.r = Repo(self.tmp)

    def two_prs(self):
        first = self.r.commit("src/pay.txt", "pay\n", "Pay by card")
        second = self.r.commit("src/refund.txt", "refund\n", "Refund")
        self.r.text("1.md", "# Pay by card\n\nWhy and what.\n")
        self.r.text("2.md", "# Refund\n\nWhy refunds.\n")
        return first, second


class CheckTest(PrTestCase):
    def test_check_lists_each_prs_title_in_stack_order(self):
        first, second = self.two_prs()

        out = self.r.pr("check", str(self.r.texts), "main", first, second).stdout

        self.assertEqual(out.splitlines(), ["pr: 1 Pay by card (0 inline)", "pr: 2 Refund (0 inline)"])

    def test_check_accepts_an_inline_comment_on_any_commit_of_a_pr_with_several(self):
        self.r.commit("src/pay.txt", "pay\n", "Pay by card")
        tip = self.r.commit("src/fee.txt", "fee\n", "Charge a fee")
        self.r.text("1.md", "# Pay by card\n\nWhy.\n")
        self.r.text("1.inline.json", json.dumps([{"path": "src/pay.txt", "line": 1, "body": "Why."}]))

        out = self.r.pr("check", str(self.r.texts), "main", tip).stdout

        self.assertIn("pr: 1 Pay by card (1 inline)", out)

    def test_check_refuses_an_inline_comment_off_the_lines_its_pr_adds(self):
        first, second = self.two_prs()
        for text in (
            '[{"path": "src/pay.txt", "line": 1, "body": "Added by PR 1, not PR 2."}]',
            '[{"path": "src/refund.txt", "line": 2, "body": "Why."}]',
            '[{"path": "src/refund.txt", "body": "Why."}]',
            "not json",
        ):
            with self.subTest(text=text):
                self.r.text("2.inline.json", text)

                result = self.r.pr("check", str(self.r.texts), "main", first, second, check=False)

                self.assertEqual(result.returncode, 1)
                self.assertIn("2.inline.json", result.stderr)

    def test_check_refuses_a_pr_without_its_title_line(self):
        first, second = self.two_prs()
        for name, content in (("2.md", "Refund\n"), ("2.md", None)):
            with self.subTest(content=content):
                path = self.r.texts / name
                if content is None:
                    path.unlink()
                else:
                    path.write_text(content)

                result = self.r.pr("check", str(self.r.texts), "main", first, second, check=False)

                self.assertEqual(result.returncode, 1)
                self.assertIn("2.md", result.stderr)

    def test_check_refuses_commits_out_of_stack_order_or_a_pr_with_no_commit(self):
        first, second = self.two_prs()
        for commits in ([second, first], [first, first]):
            with self.subTest(commits=commits):
                result = self.r.pr("check", str(self.r.texts), "main", *commits, check=False)

                self.assertEqual(result.returncode, 1)
                self.assertIn("PR", result.stderr)

    def test_check_keeps_the_praxis_folder_out_of_git(self):
        first, _ = self.two_prs()

        self.r.pr("check", str(self.r.texts), "main", first)

        self.assertEqual(self.r.git(self.r.main, "status", "--porcelain", "--untracked-files=all"), "")


class PublishTest(PrTestCase):
    def test_publish_pushes_the_named_branch_for_each_pr_and_stacks_the_prs(self):
        first, second = self.two_prs()

        out = self.r.pr("publish", str(self.r.texts), "main", f"{first}:feature/KEY-1/pay", f"{second}:feature/KEY-1/refund").stdout

        remote = self.r.git(self.r.main, "ls-remote", str(self.r.origin))
        self.assertIn(f"{first}\trefs/heads/feature/KEY-1/pay", remote)
        self.assertIn(f"{second}\trefs/heads/feature/KEY-1/refund", remote)
        calls = self.r.gh_calls()
        self.assertEqual([call["args"][call["args"].index("--base") + 1] for call in calls], ["main", "feature/KEY-1/pay"])
        self.assertEqual(calls[0]["args"][calls[0]["args"].index("--title") + 1], "Pay by card")
        self.assertEqual(calls[0]["body"], "Why and what.\n")
        self.assertIn("pr: 2 https://github.example/o/r/pull/11", out)

    def test_publish_opens_draft_prs_when_asked(self):
        first, second = self.two_prs()

        self.r.pr("publish", "--draft", str(self.r.texts), "main", f"{first}:feature/KEY-1/pay", f"{second}:feature/KEY-1/refund")

        self.assertEqual(["--draft" in call["args"] for call in self.r.gh_calls()], [True, True])

    def test_publish_posts_each_inline_comment_on_its_line_in_its_prs_tip_commit(self):
        first, second = self.two_prs()
        comment = {"path": "src/pay.txt", "line": 1, "body": "Why this line."}
        self.r.text("1.inline.json", json.dumps([comment]))

        self.r.pr("publish", str(self.r.texts), "main", f"{first}:feature/KEY-1/pay", f"{second}:feature/KEY-1/refund")

        posted = [call for call in self.r.gh_calls() if call["args"][0] == "api"]
        self.assertEqual(len(posted), 1)
        self.assertIn("repos/{owner}/{repo}/pulls/10/comments", posted[0]["args"])
        self.assertEqual(posted[0]["input"], {**comment, "commit_id": first, "side": "RIGHT"})

    def test_publish_posts_the_pr_comment_on_its_pr(self):
        first, second = self.two_prs()
        self.r.text("2.comment.md", "Run the backfill.\n")

        self.r.pr("publish", str(self.r.texts), "main", f"{first}:feature/KEY-1/pay", f"{second}:feature/KEY-1/refund")

        posted = [(call["args"][2], call["body"]) for call in self.r.gh_calls() if call["args"][:2] == ["pr", "comment"]]
        self.assertEqual(posted, [("https://github.example/o/r/pull/11", "Run the backfill.\n")])

    def test_publish_refuses_an_inline_comment_off_the_lines_its_pr_adds_before_pushing(self):
        first, second = self.two_prs()
        self.r.text("1.inline.json", '[{"path": "src/pay.txt", "line": 2, "body": "Why."}]')

        result = self.r.pr("publish", str(self.r.texts), "main", f"{first}:feature/KEY-1/pay", f"{second}:feature/KEY-1/refund", check=False)

        self.assertEqual(result.returncode, 1)
        self.assertIn("1.inline.json", result.stderr)
        self.assertEqual(self.r.remote_heads(), 1)

    def test_publish_refuses_before_pushing_when_gh_cannot_open_the_repository(self):
        first, second = self.two_prs()
        self.r.env["GH_REPO_VIEW_EXIT"] = "1"

        result = self.r.pr("publish", str(self.r.texts), "main", f"{first}:feature/KEY-1/pay", f"{second}:feature/KEY-1/refund", check=False)

        self.assertEqual(result.returncode, 1)
        self.assertIn("gh", result.stderr)
        self.assertEqual(self.r.remote_heads(), 1)

    def test_publish_refuses_branch_names_that_do_not_fit_the_prs_before_pushing(self):
        first, second = self.two_prs()
        for names in (
            ["feature/KEY-1/pay", ""],
            ["feature/KEY-1/pay", "feature/KEY-1/pay"],
            ["feature/KEY-1/pay", "bad..name"],
            ["main", "feature/KEY-1/refund"],
            ["feature/KEY-1", "feature/KEY-1/refund"],
        ):
            with self.subTest(names=names):
                specs = [f"{commit}:{name}" if name else commit for commit, name in zip((first, second), names)]

                result = self.r.pr("publish", str(self.r.texts), "main", *specs, check=False)

                self.assertEqual(result.returncode, 1)
                self.assertEqual(self.r.remote_heads(), 1)


class EditTest(PrTestCase):
    def test_edit_replaces_each_named_prs_description_with_its_file(self):
        self.two_prs()

        self.r.pr("edit", str(self.r.texts), "1:10", "2:https://github.example/o/r/pull/11")

        edits = [(call["args"][2], call["body"]) for call in self.r.gh_calls()]
        self.assertEqual(edits, [("10", "Why and what.\n"), ("https://github.example/o/r/pull/11", "Why refunds.\n")])

    def test_edit_refuses_before_editing_when_a_file_has_no_title_line(self):
        self.two_prs()
        self.r.text("2.md", "Why refunds.\n")

        result = self.r.pr("edit", str(self.r.texts), "1:10", "2:11", check=False)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.r.gh_calls(), [])


if __name__ == "__main__":
    unittest.main()
