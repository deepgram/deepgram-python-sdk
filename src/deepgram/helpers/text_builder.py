"""
TTS Text Builder and Utilities

Provides helper methods for constructing TTS text with pronunciation, pause,
and speed controls for Deepgram's Text-to-Speech API.
"""

import json
import re
from typing import List, Tuple

PAUSE_PATTERN = re.escape(r"\{pause:") + r"(\d+)ms" + re.escape(r"\}")
PRONUNCIATION_PATTERN = (
    re.escape(r"\{")
    + r'"word":\s*"(?:[^"\\]|\\.)*",\s*"pronounce":\s*"(?:[^"\\]|\\.)*"'
    + re.escape(r"\}")
)
_XML_ENTITY_PATTERN = r"&(?:#x([0-9a-fA-F]+)|#([0-9]+)|(amp|lt|gt|quot|apos));"
_XML_ENTITIES = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'"}


class TextBuilder:
    """
    Fluent builder for Flux TTS batch pronunciation and pause controls.
    
    Example:
        text = TextBuilder() \\
            .text("Take ") \\
            .pronunciation("azathioprine", "ˌæzəˈθaɪəpriːn") \\
            .text(" twice daily with ") \\
            .pronunciation("dupilumab", "duːˈpɪljuːmæb") \\
            .text(" injections") \\
            .text(" Do not exceed prescribed dosage.") \\
            .build()
    """

    def __init__(self):
        """Initialize empty text builder."""
        self._parts = []
        self._pronunciation_count = 0
        self._pause_count = 0
        self._char_count = 0

    def text(self, content: str) -> "TextBuilder":
        """
        Add plain text. Returns self for chaining.

        Args:
            content: Plain text to add

        Returns:
            Self for method chaining
        """
        if content:
            pronunciation_count, pause_count = _control_counts(content)
            _validate_pause_controls(content)
            if self._pronunciation_count + pronunciation_count > 500:
                raise ValueError("Maximum 500 pronunciations per request exceeded")
            if self._pause_count + pause_count > 8:
                raise ValueError("Maximum 8 pauses per Flux batch request exceeded")
            self._parts.append(content)
            self._pronunciation_count += pronunciation_count
            self._pause_count += pause_count
            self._char_count += len(_strip_controls(content))
        return self

    def pronunciation(self, word: str, ipa: str) -> "TextBuilder":
        """
        Add a word with custom pronunciation.
        Formats as: \\{\"word\": \"word\", \"pronounce\": \"ipa\"\\}
        Returns self for chaining.

        Args:
            word: The word to be pronounced
            ipa: IPA pronunciation string

        Returns:
            Self for method chaining

        Raises:
            ValueError: If pronunciation limit exceeded or validation fails
        """
        # Validate IPA
        is_valid, error_msg = validate_ipa(ipa)
        if not is_valid:
            raise ValueError(error_msg)

        # Check pronunciation limit
        if self._pronunciation_count >= 500:
            raise ValueError("Maximum 500 pronunciations per request exceeded")

        self._parts.append(_pronunciation_control(word, ipa))
        self._pronunciation_count += 1
        self._char_count += len(word)  # Count original word, not IPA

        return self

    def pause(self, duration_ms: int) -> "TextBuilder":
        """
        Add a pause in milliseconds.
        Formats as: \\{pause:<duration>ms\\}
        Valid range: 500-3000ms in 100ms increments. Flux batch accepts at most
        eight pauses per request; WebSocket synthesis does not support pauses.
        Returns self for chaining.

        Args:
            duration_ms: Pause duration in milliseconds (500-3000, increments of 100)

        Returns:
            Self for method chaining

        Raises:
            ValueError: If pause limit exceeded or validation fails
        """
        # Validate pause
        is_valid, error_msg = validate_pause(duration_ms)
        if not is_valid:
            raise ValueError(error_msg)

        # Check pause limit
        if self._pause_count >= 8:
            raise ValueError("Maximum 8 pauses per Flux batch request exceeded")

        self._parts.append(f"\\{{pause:{duration_ms}ms\\}}")
        self._pause_count += 1

        return self

    def from_ssml(self, ssml_text: str) -> "TextBuilder":
        """
        Parse SSML and convert to Deepgram's inline format.
        Supports:
        - <phoneme alphabet="ipa" ph="...">word</phoneme> → pronunciation()
        - <break time="500ms"/> → pause() (any attribute order or spacing)
        - Plain text → text()
        Returns self for chaining.

        Args:
            ssml_text: SSML-formatted text

        Returns:
            Self for method chaining
        """
        # Convert SSML to Deepgram format and append
        converted = ssml_to_deepgram(ssml_text)
        if converted:
            pronunciation_count, pause_count = _control_counts(converted)
            if self._pronunciation_count + pronunciation_count > 500:
                raise ValueError("Maximum 500 pronunciations per request exceeded")
            if self._pause_count + pause_count > 8:
                raise ValueError("Maximum 8 pauses per Flux batch request exceeded")
            self._parts.append(converted)
            self._update_counts_from_text(converted)

        return self

    def _update_counts_from_text(self, text: str) -> None:
        """Update internal counters from parsed text."""
        pronunciation_count, pause_count = _control_counts(text)
        self._pronunciation_count += pronunciation_count
        self._pause_count += pause_count

        self._char_count += len(_strip_controls(text))

    def build(self) -> str:
        """
        Return the final formatted text string.

        Returns:
            The complete formatted text ready for TTS

        Raises:
            ValueError: If character limit is exceeded or incompatible controls are combined
        """
        result = "".join(self._parts)

        # Validate character count (2000 max, excluding control syntax)
        if self._char_count > 2000:
            raise ValueError(f"Text exceeds 2000 character limit (current: {self._char_count} characters)")

        if self._pronunciation_count and self._pause_count:
            raise ValueError("Pronunciation and pause controls cannot be combined in one Flux batch request")

        return result


def add_pronunciation(text: str, word: str, ipa: str) -> str:
    """
    Replace word in text with pronunciation control.

    Args:
        text: Source text containing the word
        word: Word to replace
        ipa: IPA pronunciation string

    Returns:
        Text with word replaced by \\{\"word\": \"word\", \"pronounce\": \"ipa\"\\}

    Raises:
        ValueError: If the resulting text combines pronunciation and pause controls

    Example:
        text = "Take azathioprine twice daily with dupilumab injections."
        text = add_pronunciation(text, "azathioprine", "ˌæzəˈθaɪəpriːn")
        text = add_pronunciation(text, "dupilumab", "duːˈpɪljuːmæb")
    """
    # Validate IPA
    is_valid, error_msg = validate_ipa(ipa)
    if not is_valid:
        raise ValueError(error_msg)

    pronunciation_control = _pronunciation_control(word, ipa)

    # Replace word with pronunciation (case-sensitive, whole word only)
    pattern = r"\b" + re.escape(word) + r"\b"
    result = re.sub(pattern, lambda _: pronunciation_control, text, count=1)
    pronunciation_count, pause_count = _control_counts(result)
    if pronunciation_count and pause_count:
        raise ValueError("Pronunciation and pause controls cannot be combined in one Flux batch request")

    return result


def _control_counts(text: str) -> Tuple[int, int]:
    """Count inline controls emitted by this helper."""
    return len(re.findall(PRONUNCIATION_PATTERN, text)), len(re.findall(PAUSE_PATTERN, text))


def _validate_pause_controls(text: str) -> None:
    for duration in re.findall(PAUSE_PATTERN, text):
        is_valid, error_msg = validate_pause(int(duration))
        if not is_valid:
            raise ValueError(error_msg)


def _strip_controls(text: str) -> str:
    def spoken_word(match: re.Match) -> str:
        # Remove the escaped control delimiters, retaining the word's decoded
        # JSON value so SSML/inline input counts like pronunciation().
        try:
            return json.loads(match.group(0)[1:-2] + "}")["word"]
        except (ValueError, KeyError):
            return ""

    return re.sub(PAUSE_PATTERN, "", re.sub(PRONUNCIATION_PATTERN, spoken_word, text))


def _pronunciation_control(word: str, ipa: str) -> str:
    """Format an inline pronunciation control using Flux's escaped delimiters."""
    pronunciation_json = json.dumps({"word": word, "pronounce": ipa}, ensure_ascii=False)
    return "\\" + pronunciation_json[:-1] + r"\}"


def ssml_to_deepgram(ssml_text: str) -> str:
    """
    Convert SSML markup to Deepgram's inline JSON format.

    Supports:
    - <phoneme alphabet="ipa" ph="...">word</phoneme>
    - <break time="500ms"/> or <break time="0.5s"/>, in any attribute order and
      alongside other attributes such as `strength`, which are ignored
    - Strips <speak> wrapper tags
    - Decodes XML entities such as &amp; and &#39;

    Args:
        ssml_text: SSML-formatted text

    Returns:
        Deepgram-formatted text

    Raises:
        ValueError: If the SSML combines pronunciation and pause controls

    Example:
        ssml = '''<speak>
            Take <phoneme alphabet="ipa" ph="ˌæzəˈθaɪəpriːn">azathioprine</phoneme>
            Do not exceed dosage.
        </speak>'''
        text = ssml_to_deepgram(ssml)
    """
    # Strip leading/trailing whitespace. NUL is not a legal XML character and
    # cannot come from entity decoding (`_is_xml_char` rejects `&#0;`), so removing
    # it here makes the control placeholders below unforgeable by caller text.
    ssml_text = ssml_text.replace("\x00", "").strip()

    # If wrapped in <speak> tags, extract content
    speak_pattern = r"<speak[^>]*>(.*?)</speak>"
    speak_match = re.search(speak_pattern, ssml_text, re.DOTALL)
    if speak_match:
        ssml_text = speak_match.group(1)

    # Process the SSML text
    # Parse XML fragments manually to handle mixed content
    # Use regex to find and replace SSML elements

    # Handle <phoneme> tags. Attribute order is not significant in SSML, so match
    # the attributes as a group and pull `ph` out of it rather than requiring
    # `alphabet` before `ph` (which silently dropped the pronunciation otherwise).
    # A single `\s` separator with no trailing `\s*`: three whitespace-capable
    # quantifiers in a row (`\s+`, `[^<>]*?`, `\s*`) backtrack cubically on an
    # unterminated tag (measured at about 8x per doubling of the whitespace run),
    # so `<phoneme ` followed by a few kilobytes of spaces hangs the call. The
    # attribute lookups below are anchored on `(?:^|\s)`, so the group may keep
    # its surrounding whitespace.
    phoneme_pattern = r"<phoneme\s([^<>]*?)>([^<]*)</phoneme>"

    controls: List[str] = []

    def replace_phoneme(match):
        attributes = match.group(1)
        word = match.group(2)
        alphabet_match = re.search(r'(?:^|\s)alphabet\s*=\s*(["\'])ipa\1(?=\s|$)', attributes)
        ph_match = re.search(r'(?:^|\s)ph\s*=\s*(["\'])(.*?)\1(?=\s|$)', attributes)
        if alphabet_match is None or ph_match is None:
            # Left as text; entities are decoded with the rest of the text below.
            return word
        ipa = _unescape_xml(ph_match.group(2))
        # Hold the built control aside behind a placeholder. Decoding can put a
        # `<` or `>` into the word or the IPA, and the tag strip below would then
        # eat from that `<` to the next `>` anywhere later in the document,
        # destroying the control and the text around it.
        controls.append(_pronunciation_control(_unescape_xml(word), ipa))
        return f"\x00{len(controls) - 1}\x00"

    ssml_text = re.sub(phoneme_pattern, replace_phoneme, ssml_text)

    # Handle <break> tags. Attribute order and spacing are not significant in SSML,
    # so match the attributes as a group and pull `time` out of it rather than
    # requiring `time` to be the only attribute written without spaces around the
    # `=` (which silently dropped the pause otherwise). Quantifiers kept
    # non-overlapping for the same cubic-backtracking reason as `phoneme_pattern`
    # above. Note the lookup below is not quote-aware: a `time=` written inside
    # another attribute's quoted value is read as the real one. See
    # `test_break_reads_a_decoy_time_inside_another_attribute_value`.
    break_pattern = r"<break\s([^<>]*?)/>"

    def replace_break(match):
        time_match = re.search(
            r"(?:^|\s)time\s*=\s*([\"'])(\d+(?:\.\d+)?)(ms|s)\1(?=\s|$)",
            match.group(1),
        )
        if time_match is None:
            return match.group(0)
        value = float(time_match.group(2))
        unit = time_match.group(3)

        duration_ms = value * 1000 if unit == "s" else value
        if not duration_ms.is_integer():
            raise ValueError("Pause duration must be in 100ms increments")
        duration_ms = int(duration_ms)
        is_valid, error_msg = validate_pause(duration_ms)
        if not is_valid:
            raise ValueError(error_msg)

        return f"\\{{pause:{duration_ms}ms\\}}"

    ssml_text = re.sub(break_pattern, replace_break, ssml_text)

    # Remove any remaining XML tags
    ssml_text = re.sub(r"<[^>]+>", "", ssml_text)

    # Decode XML entities (&amp;, &apos;, &#39;, ...) in the remaining text, then
    # restore the pronunciation controls. Their word and IPA were decoded above,
    # so holding them aside is also what keeps them from being decoded twice.
    ssml_text = _unescape_xml(ssml_text)
    ssml_text = re.sub(r"\x00(\d+)\x00", lambda m: controls[int(m.group(1))], ssml_text)

    ssml_text = ssml_text.strip()
    pronunciation_count, pause_count = _control_counts(ssml_text)
    if pronunciation_count > 500:
        raise ValueError("Maximum 500 pronunciations per request exceeded")
    if pause_count > 8:
        raise ValueError("Maximum 8 pauses per Flux batch request exceeded")
    if pronunciation_count and pause_count:
        raise ValueError("Pronunciation and pause controls cannot be combined in one Flux batch request")
    return ssml_text


def _is_xml_char(code_point: int) -> bool:
    """Whether a code point is allowed by the XML 1.0 `Char` production.

    The excluded ranges are NUL and the C0 controls, the UTF-16 surrogates, and
    the two non-characters at the end of the BMP. Surrogates matter most here:
    `chr(0xD800)` builds a `str` that raises `UnicodeEncodeError` the moment
    anything encodes it as UTF-8, so decoding one would move a harmless piece of
    malformed markup into a crash inside the HTTP client, far from its cause.
    """
    return (
        code_point in (0x9, 0xA, 0xD)
        or 0x20 <= code_point <= 0xD7FF
        or 0xE000 <= code_point <= 0xFFFD
        or 0x10000 <= code_point <= 0x10FFFF
    )


def _unescape_xml(text: str) -> str:
    """Decode the predefined XML entities and numeric character references.

    A reference outside the XML `Char` production is left as written. A
    conforming parser treats such a reference as a fatal error and rejects the
    whole document (XML 1.0 section 4.1, WFC: Legal Character); this converter is
    deliberately more lenient and passes it through as text, which is what it did
    before entity decoding existed.
    """

    def replace_entity(match):
        hex_code, decimal_code, name = match.groups()
        if name:
            return _XML_ENTITIES[name]
        try:
            code_point = int(hex_code, 16) if hex_code else int(decimal_code)
        except (ValueError, OverflowError):
            return match.group(0)
        if not _is_xml_char(code_point):
            return match.group(0)
        return chr(code_point)

    return re.sub(_XML_ENTITY_PATTERN, replace_entity, text)


def validate_ipa(ipa: str) -> Tuple[bool, str]:
    """
    Validate IPA string format.

    Args:
        ipa: IPA pronunciation string

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not ipa:
        return False, "IPA pronunciation cannot be empty"

    if not isinstance(ipa, str):
        return False, "IPA pronunciation must be a string"

    # IPA should not contain certain characters that would break JSON
    invalid_chars = ['"', "\\", "\n", "\r", "\t"]
    for char in invalid_chars:
        if char in ipa:
            return False, f"IPA pronunciation contains invalid character: {repr(char)}"

    # IPA should be reasonable length (max 100 characters)
    if len(ipa) > 100:
        return False, "IPA pronunciation exceeds 100 character limit"

    return True, ""


def validate_pause(duration_ms: int) -> Tuple[bool, str]:
    """
    Validate a Flux batch pause duration (500-3000ms, 100ms increments).

    Args:
        duration_ms: Pause duration in milliseconds

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not isinstance(duration_ms, int):
        return False, "Pause duration must be an integer"

    if duration_ms < 500:
        return False, "Pause duration must be at least 500ms"

    if duration_ms > 3000:
        return False, "Pause duration must not exceed 3000ms"

    if duration_ms % 100 != 0:
        return False, "Pause duration must be in 100ms increments"

    return True, ""
