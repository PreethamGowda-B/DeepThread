"""Markdown report parser that extracts hierarchical sections and tracks line numbers."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class MarkdownSection:
    """Represents a structured section extracted from a Markdown report."""
    title: str
    level: int
    content: str
    line_start: int
    line_end: int
    parent_title: Optional[str] = None


class MarkdownParser:
    """Parses Markdown reports into hierarchical sections preserving line numbering."""

    HEADING_REGEX = re.compile(r"^(#{1,6})\s+(.+)$")

    def parse(self, markdown_text: str) -> List[MarkdownSection]:
        """Parses Markdown text into a list of MarkdownSection objects."""
        lines = markdown_text.splitlines()
        if not lines:
            return []

        sections: List[MarkdownSection] = []
        current_title = "Overview"
        current_level = 1
        current_lines: List[str] = []
        current_start = 1
        parent_heading_stack: List[str] = []

        for line_idx, line in enumerate(lines, start=1):
            match = self.HEADING_REGEX.match(line)
            if match:
                # Flush previous section if it has content
                content_str = "\n".join(current_lines).strip()
                if content_str or sections:
                    sections.append(
                        MarkdownSection(
                            title=current_title,
                            level=current_level,
                            content=content_str,
                            line_start=current_start,
                            line_end=line_idx - 1,
                            parent_title=parent_heading_stack[-1] if parent_heading_stack else None,
                        )
                    )

                hashes, heading_text = match.groups()
                level = len(hashes)
                clean_title = heading_text.strip()

                # Maintain parent hierarchy
                while len(parent_heading_stack) >= level:
                    parent_heading_stack.pop()
                if level > 1 and sections:
                    parent_title = parent_heading_stack[-1] if parent_heading_stack else None
                else:
                    parent_title = None

                parent_heading_stack.append(clean_title)

                current_title = clean_title
                current_level = level
                current_lines = []
                current_start = line_idx
            else:
                current_lines.append(line)

        # Flush final section
        content_str = "\n".join(current_lines).strip()
        sections.append(
            MarkdownSection(
                title=current_title,
                level=current_level,
                content=content_str,
                line_start=current_start,
                line_end=len(lines),
                parent_title=parent_heading_stack[-2] if len(parent_heading_stack) > 1 else None,
            )
        )

        return sections
