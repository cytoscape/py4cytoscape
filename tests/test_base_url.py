# -*- coding: utf-8 -*-

""" Test that functions pass their base_url on to every Cytoscape call they make.

These tests don't need a running Cytoscape.
"""

"""License:
    Copyright 2026 The Cytoscape Consortium

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
    documentation files (the "Software"), to deal in the Software without restriction, including without limitation
    the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software,
    and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all copies or substantial portions
    of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
    WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS
    OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
    OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import ast
import glob
import json
import os
import re
import unittest
from unittest.mock import patch

from test_utils import *

import py4cytoscape as p4c
from py4cytoscape import commands

BASE_URL = 'http://cytoscape.example:1234/v1'  # Anything but the default

NODES = {1: 'A', 2: 'B', 3: 'C'}
EDGES = {11: 'A (x) B', 12: 'B (x) C', 13: 'A (x) C'}


class FakeResponse:
    def __init__(self, data):
        self.text = json.dumps(data)
        self.content = self.text.encode()
        self.status_code = 200

    def json(self):
        return json.loads(self.text)

    def raise_for_status(self):
        pass


def fake_cyrest(path, params):
    """Return just enough of a CyREST reply for the functions under test."""
    if path == 'version':
        return {'apiVersion': 'v1', 'cytoscapeVersion': '3.10.4'}
    if path == 'networks':
        return [99]
    if path == 'networks.names':
        return [{'SUID': 99, 'name': 'net'}]
    if path.startswith('commands/network/get'):
        return {'data': [{'SUID': '99'}], 'errors': []}
    if path.startswith('commands/network/select'):
        return {'data': {'nodes': [2, 3], 'edges': [12, 13]}, 'errors': []}
    if path.startswith('commands/filetransfer'):
        return {'data': {'filePath': '/net.sif', 'modifiedTime': '', 'isFile': False}, 'errors': []}
    if path.startswith('commands/'):
        return {'data': {}, 'errors': []}
    if path == 'apply/layouts/grid/parameters':
        return [{'name': 'nodeSpacing', 'type': 'double', 'value': 1}]
    if path in ['styles', 'apply/styles']:
        return ['default']
    if path == 'styles/default/dependencies':
        return [{'visualPropertyDependency': 'arrowColorMatchesEdge', 'enabled': True}]
    if path.startswith('styles/default/defaults/'):
        return {'value': '#FF0000'}
    if path == 'networks/99/views':
        return [7]

    match = re.match('networks/99/tables/default(node|edge)/columns(/(.*))?$', path)
    if match:
        rows = NODES if match.group(1) == 'node' else EDGES
        columns = {'SUID': list(rows), 'name': list(rows.values()), 'score': [0.1] * len(rows),
                   'selected': [False] * len(rows)}
        if match.group(3):
            return {'name': match.group(3), 'values': columns[match.group(3)]}
        types = {'SUID': 'Long', 'name': 'String', 'score': 'Double', 'selected': 'Boolean'}
        return [{'name': column, 'type': types[column]} for column in columns]

    match = re.match('networks/99/(nodes|edges)(/count)?$', path)
    if match:
        rows = list(NODES if match.group(1) == 'nodes' else EDGES)
        if match.group(2):
            return {'count': len(rows)}
        return rows[:1] if (params or {}).get('column') == 'selected' else rows

    return {}


class BaseUrlTests(unittest.TestCase):

    def check_base_url(self, func, *args, **kwargs):
        urls = []

        def do_request(method, url, **request_kwargs):
            urls.append(url)
            path = url.split('/v1', 1)[1].strip('/') if '/v1' in url else ''
            return FakeResponse(fake_cyrest(path, request_kwargs.get('params')))

        # Don't let the search for a running Cytoscape reach out to the real network
        with patch.object(commands, '_do_request', do_request), \
             patch.object(commands, '_find_execution_environment',
                          return_value=commands.ExecutionEnvironment.SHARED_WORKSTATION):
            func(*args, base_url=BASE_URL, **kwargs)

        self.assertTrue(urls, 'No Cytoscape call was made')
        self.assertEqual([url for url in urls if not url.startswith(BASE_URL)], [])

    @print_entry_exit
    def test_create_column_filter(self):
        for table in ['nodes', 'edges']:
            for hide in [False, True]:
                with self.subTest(table=table, hide=hide):
                    # Select only the table's own elements, so that nodes and edges are checked separately
                    other = 'get_selected_edges' if table == 'nodes' else 'get_selected_nodes'
                    with patch.object(p4c.network_selection, other, return_value=None):
                        self.check_base_url(p4c.create_column_filter, 'test', 'score', [0, 1], 'BETWEEN',
                                            type=table, hide=hide, network=99)

    @print_entry_exit
    def test_select_edges_adjacent_to_nodes(self):
        self.check_base_url(p4c.select_edges_adjacent_to_nodes, [1], by_col='SUID', network=99)

    @print_entry_exit
    def test_layout_copycat(self):
        self.check_base_url(p4c.layout_copycat, 99, 99)

    @print_entry_exit
    def test_set_layout_properties(self):
        self.check_base_url(p4c.set_layout_properties, 'grid', {'nodeSpacing': 2})

    @print_entry_exit
    def test_export_network(self):
        self.check_base_url(p4c.export_network, network=99)

    @print_entry_exit
    def test_get_edge_selection_color_default(self):
        self.check_base_url(p4c.get_edge_selection_color_default)

    @print_entry_exit
    def test_all_calls_pass_base_url(self):
        # Look through the source for any function that has a base_url but calls another function without it
        package_dir = os.path.dirname(p4c.__file__)
        trees = {}
        for file in glob.glob(os.path.join(package_dir, '*.py')):
            with open(file, encoding='utf-8') as f:
                trees[os.path.basename(file)] = ast.parse(f.read())

        def functions(tree):
            # Position of base_url in each function that accepts it
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    names = [arg.arg for arg in node.args.args]
                    if 'base_url' in names + [arg.arg for arg in node.args.kwonlyargs]:
                        yield node, names.index('base_url') if 'base_url' in names else None

        accepts = {node.name: position for tree in trees.values() for node, position in functions(tree)}
        self.assertIn('commands_post', accepts)

        missing = []
        for file, tree in trees.items():
            for caller, _ in functions(tree):
                for call in ast.walk(caller):
                    if not isinstance(call, ast.Call):
                        continue
                    name = getattr(call.func, 'attr', getattr(call.func, 'id', None))
                    if name not in accepts:
                        continue
                    position = accepts[name]
                    if position is not None and len(call.args) > position:
                        continue
                    if any(keyword.arg in ['base_url', None] for keyword in call.keywords):  # None is **kwargs
                        continue
                    missing.append(f'{file}:{call.lineno} {caller.name}() calls {name}() without base_url')

        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
