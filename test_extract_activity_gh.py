"""Offline coverage for the explicit repository list."""

import io
import unittest
from contextlib import redirect_stderr
from subprocess import CompletedProcess
from unittest.mock import patch

from extract_activity_gh import GitHubCLIActivityTracker


class IncludeReposTests(unittest.TestCase):
    def scan(self, names):
        tracker = GitHubCLIActivityTracker('example', 'user', 2026, 1)
        warnings = io.StringIO()
        empty = CompletedProcess([], 0, stdout='', stderr='')
        with patch('extract_activity_gh.subprocess.run', return_value=empty) as gh, \
                patch.object(tracker, 'get_org_repos', return_value=['existing']), \
                patch.object(tracker, '_get_pr_commit_days', return_value=set()), \
                patch.object(tracker, '_get_branch_commit_days', return_value=set()) as branches, \
                redirect_stderr(warnings):
            tracker.get_user_activity(include_repos=names)

        self.assertEqual(tracker.failures, [])
        repos = branches.call_args.args[0]
        commands = [' '.join(call.args[0]) for call in gh.call_args_list]
        return repos, commands, warnings.getvalue()

    def test_skip_wiki_suffix_without_adding_the_parent(self):
        repos, commands, warnings = self.scan(['docs.wiki', 'guides.WIKI'])
        self.assertEqual(repos, ['existing'])
        for name in ('docs.wiki', 'guides.WIKI'):
            self.assertIn(name, warnings)
            self.assertFalse(any(name in cmd for cmd in commands))

    def test_keep_parent_and_names_containing_wiki(self):
        repos, commands, warnings = self.scan(['docs.wiki', 'docs', 'docs.wiki-tools', 'docs'])
        self.assertEqual(repos, ['existing', 'docs', 'docs.wiki-tools'])
        self.assertTrue(any('repos/example/docs/events' in cmd for cmd in commands))
        self.assertEqual(warnings.count('docs.wiki'), 1)
