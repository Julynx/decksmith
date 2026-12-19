"""
This module exposes the card rendering core.

Card rendering is delegated to boceto (https://github.com/Julynx/boceto), the
minimal single-card renderer extracted from DeckSmith. Rendering features and
fixes land in boceto and flow upstream to DeckSmith through this dependency.
"""

from boceto.card_builder import CardBuilder

__all__ = ["CardBuilder"]
