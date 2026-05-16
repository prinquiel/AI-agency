import os
import re
from datetime import datetime


OUTPUT_DIR = "output"


def write_report(content: str, filename: str = "") -> str:
    """
    Write a markdown research report to the output directory.

    Args:
        content:  The full markdown content of the report
        filename: Optional filename. Auto-generated from date if not provided.

    Returns:
        Success message with the file path, or an error message
    """
    try:
        # Create output directory if it doesn't exist
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        # Auto-generate filename if not provided
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.md"

        # Sanitize filename — remove anything that isn't alphanumeric, dash, underscore, dot
        filename = re.sub(r"[^\w\-.]", "_", filename)
        if not filename.endswith(".md"):
            filename += ".md"

        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        word_count = len(content.split())

        return (
            f"Report written successfully.\n"
            f"File: {filepath}\n"
            f"Words: {word_count}\n"
            f"Size: {len(content)} chars\n"
            f"This is the final step — research complete."
        )

    except Exception as e:
        return f"Failed to write report: {str(e)}"