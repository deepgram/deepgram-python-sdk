"""
Example: APAC Region Transcription with Automatic Retry

This example demonstrates how to configure the Deepgram client for
APAC (Asia-Pacific) regions and implement robust retry logic for
transcription requests, which is especially useful for long-running
audio or unstable network conditions in APAC environments.

APAC regions include: sg (Singapore), au (Sydney), jp (Tokyo), in (Mumbai)
"""

import os
import time
from dotenv import load_dotenv

load_dotenv()

from deepgram import DeepgramClient

# ---------------------------------------------------------------------------
# Step 1: Configure for APAC region
# ---------------------------------------------------------------------------
# Deepgram allows specifying a region for optimal latency.
# For APAC users, use one of: "sg" (Singapore), "au" (Sydney), "jp" (Tokyo), "in" (Mumbai)
# The region is passed via the request_options or base_url.
APAC_REGION = os.getenv("DEEPGRAM_REGION", "sg")  # default Singapore


def make_client(region: str = APAC_REGION) -> DeepgramClient:
    """Create a DeepgramClient configured for a specific APAC region."""
    # Deepgram uses regional endpoints like https://{region}.api.deepgram.com
    base_url = f"https://{region}.api.deepgram.com"
    print(f"[APAC] Initializing Deepgram client with base_url={base_url}")
    return DeepgramClient(
        api_key=os.getenv("DEEPGRAM_API_KEY"),
        base_url=base_url,
    )


# ---------------------------------------------------------------------------
# Step 2: Retry wrapper with exponential backoff
# ---------------------------------------------------------------------------
def transcribe_with_retry(
    client: DeepgramClient,
    url: str,
    model: str = "nova-3",
    max_retries: int = 3,
    base_delay: float = 1.0,
    **kwargs,
):
    """
    Transcribe with automatic retry on transient failures.

    Retries on:
      - Network errors (connection timeout, DNS failure)
      - 429 Too Many Requests (rate limiting)
      - 5xx server errors
    Does NOT retry on:
      - 400 Bad Request (invalid parameters)
      - 401 Unauthorized (bad API key)
      - 403 Forbidden (no access)
    """
    import requests

    last_exception = None
    for attempt in range(1, max_retries + 1):
        try:
            print(f"[Retry] Attempt {attempt}/{max_retries} for URL: {url}")
            response = client.listen.v1.media.transcribe_url(
                url=url,
                model=model,
                **kwargs,
            )
            print(f"[Retry] Success on attempt {attempt}")
            return response

        except requests.exceptions.RequestException as e:
            last_exception = e
            status_code = getattr(e.response, "status_code", None)

            # Determine if retryable
            retryable = (
                status_code is None  # network error
                or status_code == 429  # rate limit
                or 500 <= status_code < 600  # server error
            )

            if not retryable:
                print(f"[Retry] Non-retryable error (HTTP {status_code}): {e}")
                raise

            if attempt >= max_retries:
                print(f"[Retry] Exhausted retries. Last error: {e}")
                raise

            # Exponential backoff with jitter
            delay = base_delay * (2 ** (attempt - 1))
            print(f"[Retry] Retryable error, sleeping {delay:.1f}s...")
            time.sleep(delay)

        except Exception as e:
            # Catch-all: only retry on connection-related messages
            last_exception = e
            msg = str(e).lower()
            if any(k in msg for k in ("timeout", "connection", "network", "eof")):
                if attempt >= max_retries:
                    raise
                delay = base_delay * (2 ** (attempt - 1))
                print(f"[Retry] Connection issue, sleeping {delay:.1f}s...")
                time.sleep(delay)
            else:
                raise

    raise last_exception  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Step 3: Run transcription
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if not os.getenv("DEEPGRAM_API_KEY"):
        raise SystemExit("Set DEEPGRAM_API_KEY in your .env file")

    client = make_client()

    audio_url = "https://dpgr.am/spacewalk.wav"

    response = transcribe_with_retry(
        client,
        url=audio_url,
        model="nova-3",
        language="en-US",
        punctuate=True,
        smart_format=True,
        max_retries=3,
        base_delay=1.5,
    )

    if response.results and response.results.channels:
        channel = response.results.channels[0]
        if channel.alternatives:
            transcript = channel.alternatives[0].transcript
            print(f"\nTranscript (region={APAC_REGION}):\n{transcript}")
