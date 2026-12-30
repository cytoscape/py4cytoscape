# -*- coding: utf-8 -*-

""" Test that get_table_value returns a cell holding 0, 0.0 or False.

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

import json
import re
import unittest
from unittest.mock import patch

from test_utils import *

from py4cytoscape import commands
from py4cytoscape import get_table_value

COLUMN_TYPES = {'SUID': 'Long', 'name': 'String', 'score': 'Double',
                'Degree': 'Integer', 'visits': 'Long', 'selected': 'Boolean'}


class FakeResponse:
    def __init__(self, data):
        self.text = json.dumps(data)
        self.content = self.text.encode()
        self.status_code = 200

    def json(self):
        return json.loads(self.text)

    def raise_for_status(self):
        pass


def fake_cyrest(path, cell):
    """Return just enough of a CyREST reply to read one node's cell."""
    if path == 'version':
        return {'apiVersion': 'v1', 'cytoscapeVersion': '3.10.4'}
    if path == 'networks':
        return [99]
    if path.startswith('commands/network/get'):
        return {'data': [{'SUID': '99'}], 'errors': []}
    if path.startswith('commands/'):
        return {'data': {}, 'errors': []}
    if path == 'networks/99/tables/defaultnode/columns':
        return [{'name': column, 'type': type} for column, type in COLUMN_TYPES.items()]
    if path == 'networks/99/tables/defaultnode/columns/name':
        return {'name': 'name', 'values': ['A']}
    if path == 'networks/99/tables/defaultnode/columns/SUID':
        return {'name': 'SUID', 'values': [1]}
    if re.match('networks/99/tables/defaultnode/rows/1/', path):
        return cell
    return {}


class TableValueFalsyTests(unittest.TestCase):

    def cell(self, column, value):
        def do_request(method, url, **request_kwargs):
            path = url.split('/v1', 1)[1].strip('/') if '/v1' in url else ''
            return FakeResponse(fake_cyrest(path, value))

        with patch.object(commands, '_do_request', do_request), \
             patch.object(commands, '_find_execution_environment',
                          return_value=commands.ExecutionEnvironment.SHARED_WORKSTATION):
            return get_table_value('node', 'A', column)

    @print_entry_exit
    def test_zero_and_false_cells(self):
        # CyREST sends the cell as JSON, so these arrive as 0, 0.0 and False,
        # all of which are falsy and used to be reported as an absent value.
        for column, value, want in [
            ('score', 0.0, 0.0),
            ('Degree', 0, 0),
            ('visits', 0, 0),
            ('selected', False, False),
        ]:
            with self.subTest(column=column):
                got = self.cell(column, value)
                self.assertIsNotNone(got, f'{column} cell of {value!r} was reported as absent')
                self.assertEqual(got, want)
                self.assertIsInstance(got, type(want))

    @print_entry_exit
    def test_other_cells_are_unchanged(self):
        for column, value, want in [
            ('score', 0.139, 0.139),
            ('Degree', 1, 1),
            ('selected', True, True),
            ('name', 'SNF3', 'SNF3'),
        ]:
            with self.subTest(column=column):
                self.assertEqual(self.cell(column, value), want)
        # An empty string cell still reads as no value.
        self.assertIsNone(self.cell('name', ''))


if __name__ == '__main__':
    unittest.main()
