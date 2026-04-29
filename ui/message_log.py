"""
Scrolling message log displayed in the UI panel.
"""
from collections import deque
from core.constants import COL_MSG_WHITE


class MessageLog:
    def __init__(self, max_messages=100):
        self.messages = deque(maxlen=max_messages)

    def add(self, text, colour=COL_MSG_WHITE):
        self.messages.append((text, colour))

    def last(self, n=6):
        """Return the last n messages as a list."""
        msgs = list(self.messages)
        return msgs[-n:]
