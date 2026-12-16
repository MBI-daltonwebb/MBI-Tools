# -*- coding: utf-8 -*-
"""Stand-in for MBI Tools' usage logger in the combined test copy.

The real lib/mbi_logger.py (MBI Tools.extension) only recognises buttons under
'MBI Tools.tab' and has the Azure SAS token in source, so it isn't copied here.
Until it is ported (TASKS.md, "Combine coworkers' tools"), logging does nothing.
"""


def log_tool_usage(start_time=None, *args, **kwargs):
    return None
