import requests
from bs4 import BeautifulSoup


# Sites that block scraping — skip these
BLOCKED_DOMAINS = [
    "twitter.com",
    "x.com",
    "facebook.com",
    "instagram.com",
    "linkedin.com",
    "reddit.com",
]

# How many characters to return max
# Keeps Claude's context window from overflowing on huge pages
MAX_CONTENT_LENGTH = 8000


def scrape_url(url: str) -> str:
    """
    Scrape the text content of a webpage.
    Strips HTML, navigation, footers, and ads.
    Returns clean readable text Claude can use for research.

    Args:
        url: The full URL to scrape

    Returns:
        Cleaned text content of the page, or an error message
    """
    # Check for blocked domains
    for domain in BLOCKED_DOMAINS:
        if domain in url:
            return f"Cannot scrape {domain} — this site blocks automated access. Try a different source."

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove noise elements
        for tag in soup(["script", "style", "nav", "footer",
                         "header", "aside", "form", "iframe"]):
            tag.decompose()

        # Extract clean text
        text = soup.get_text(separator="\n", strip=True)

        # Remove excessive blank lines
        lines = [line for line in text.splitlines() if line.strip()]
        clean_text = "\n".join(lines)

        # Truncate if too long
        if len(clean_text) > MAX_CONTENT_LENGTH:
            clean_text = clean_text[:MAX_CONTENT_LENGTH]
            clean_text += f"\n\n[Content truncated at {MAX_CONTENT_LENGTH} chars]"

        return f"Content from {url}:\n\n{clean_text}"

    except requests.exceptions.Timeout:
        return f"Timeout scraping {url} — the site took too long to respond."
    except requests.exceptions.HTTPError as e:
        return f"HTTP error scraping {url}: {e}"
    except Exception as e:
        return f"Failed to scrape {url}: {str(e)}"