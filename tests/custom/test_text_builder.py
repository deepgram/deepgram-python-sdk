"""
Tests for TextBuilder and TTS helper utilities
"""

import time

import pytest

from deepgram.helpers import (
    TextBuilder,
    add_pronunciation,
    ssml_to_deepgram,
    validate_ipa,
    validate_pause,
)


class TestTextBuilder:
    """Tests for the TextBuilder class"""
    
    def test_basic_text(self):
        """Test adding plain text"""
        builder = TextBuilder()
        result = builder.text("Hello world").build()
        assert result == "Hello world"
    
    def test_multiple_text_parts(self):
        """Test chaining multiple text parts"""
        builder = TextBuilder()
        result = builder.text("Hello ").text("world").build()
        assert result == "Hello world"
    
    def test_pronunciation(self):
        """Test adding pronunciation"""
        builder = TextBuilder()
        result = builder.pronunciation("azathioprine", "ˌæzəˈθaɪəpriːn").build()
        assert result == r'\{"word": "azathioprine", "pronounce": "ˌæzəˈθaɪəpriːn"\}'
    
    def test_text_with_pronunciation(self):
        """Test mixing text and pronunciation"""
        builder = TextBuilder()
        result = (
            builder
            .text("Take ")
            .pronunciation("azathioprine", "ˌæzəˈθaɪəpriːn")
            .text(" twice daily")
            .build()
        )
        assert "Take " in result
        assert '"word": "azathioprine"' in result
        assert " twice daily" in result
    
    def test_pause(self):
        """Test adding pause"""
        builder = TextBuilder()
        result = builder.pause(500).build()
        assert result == r"\{pause:500ms\}"
    
    def test_text_with_pause(self):
        """Test mixing text and pause"""
        builder = TextBuilder()
        result = (
            builder
            .text("Hello")
            .pause(1000)
            .text("world")
            .build()
        )
        assert result == r"Hello\{pause:1000ms\}world"

    def test_build_rejects_mixed_pronunciation_and_pause_controls(self):
        """Flux batch accepts each control independently, but not together."""
        assert TextBuilder().pronunciation("Deepgram", "diːpɡræm").build()
        assert TextBuilder().pause(500).build() == r"\{pause:500ms\}"

        with pytest.raises(ValueError, match="Pronunciation and pause controls cannot be combined"):
            TextBuilder().pronunciation("Deepgram", "diːpɡræm").pause(500).build()

    def test_complex_chain(self):
        """Test complex chaining with multiple pronunciations"""
        builder = TextBuilder()
        result = (
            builder
            .text("Take ")
            .pronunciation("azathioprine", "ˌæzəˈθaɪəpriːn")
            .text(" twice daily with ")
            .pronunciation("dupilumab", "duːˈpɪljuːmæb")
            .text(" injections")
            .text(" Do not exceed prescribed dosage.")
            .build()
        )
        
        assert "Take " in result
        assert '"word": "azathioprine"' in result
        assert " twice daily with " in result
        assert '"word": "dupilumab"' in result
        assert " injections" in result
        assert " Do not exceed prescribed dosage." in result
    
    def test_pronunciation_limit(self):
        """Test pronunciation count limit (500 max)"""
        builder = TextBuilder()
        
        # Add 500 pronunciations (should work)
        for i in range(500):
            builder.pronunciation(f"word{i}", "test")
        
        # 501st should raise error
        with pytest.raises(ValueError, match="Maximum 500 pronunciations"):
            builder.pronunciation("extra", "test")
    
    def test_pause_limit(self):
        """Flux batch supports at most eight pauses."""
        builder = TextBuilder()
        
        for i in range(8):
            builder.pause(500)

        with pytest.raises(ValueError, match="Maximum 8 pauses"):
            builder.pause(500)

    def test_text_enforces_embedded_control_limits(self):
        builder = TextBuilder().text(r"\{pause:500ms\}" * 8)
        with pytest.raises(ValueError, match="Maximum 8 pauses"):
            builder.text(r"\{pause:500ms\}")
        with pytest.raises(ValueError, match="100ms increments"):
            TextBuilder().text(r"\{pause:550ms\}")

    def test_text_enforces_embedded_pronunciation_limit(self):
        pronunciation = r'\{"word": "word", "pronounce": "test"\}'
        builder = TextBuilder().text(pronunciation * 500)
        with pytest.raises(ValueError, match="Maximum 500 pronunciations"):
            builder.text(pronunciation)
    
    def test_character_limit(self):
        """Test character count validation (2000 max)"""
        builder = TextBuilder()
        
        # Add text approaching the limit
        builder.text("x" * 2000)
        
        # Should work at exactly 2000
        result = builder.build()
        assert len(result) == 2000
        
        # Exceeding should raise error
        builder2 = TextBuilder()
        builder2.text("x" * 2001)
        with pytest.raises(ValueError, match="exceeds 2000 character limit"):
            builder2.build()
    
    def test_empty_builder(self):
        """Test building with no content"""
        builder = TextBuilder()
        result = builder.build()
        assert result == ""
    
    def test_invalid_ipa(self):
        """Test validation of IPA pronunciation"""
        builder = TextBuilder()
        
        # Should reject IPA with invalid characters
        with pytest.raises(ValueError, match="invalid character"):
            builder.pronunciation("word", 'invalid"quote')
        
        with pytest.raises(ValueError, match="invalid character"):
            builder.pronunciation("word", "invalid\nline")
    
    def test_invalid_pause_duration(self):
        """Test pause duration validation"""
        builder = TextBuilder()
        
        # Too short
        with pytest.raises(ValueError, match="at least 500ms"):
            builder.pause(400)
        
        # Too long
        with pytest.raises(ValueError, match="not exceed 3000ms"):
            builder.pause(3001)
        
        # Not in 100ms increments
        with pytest.raises(ValueError, match="100ms increments"):
            builder.pause(550)
    
    def test_pause_boundary_values(self):
        """Test pause at valid boundaries"""
        builder = TextBuilder()
        
        # Minimum valid
        result1 = builder.pause(500).build()
        assert r"\{pause:500ms\}" in result1
        
        # Maximum valid
        builder2 = TextBuilder()
        result2 = builder2.pause(3000).build()
        assert r"\{pause:3000ms\}" in result2


class TestAddPronunciation:
    """Tests for the add_pronunciation function"""
    
    def test_basic_replacement(self):
        """Test basic word replacement"""
        text = "Take azathioprine twice daily."
        result = add_pronunciation(text, "azathioprine", "ˌæzəˈθaɪəpriːn")
        
        assert result == r'Take \{"word": "azathioprine", "pronounce": "ˌæzəˈθaɪəpriːn"\} twice daily.'
    
    def test_multiple_replacements(self):
        """Test replacing multiple words"""
        text = "Take azathioprine twice daily with dupilumab injections."
        text = add_pronunciation(text, "azathioprine", "ˌæzəˈθaɪəpriːn")
        text = add_pronunciation(text, "dupilumab", "duːˈpɪljuːmæb")
        
        assert '"word": "azathioprine"' in text
        assert '"word": "dupilumab"' in text
    
    def test_whole_word_only(self):
        """Test that replacement only affects whole words"""
        text = "The therapist prescribed therapy."
        result = add_pronunciation(text, "The", "ðiː")
        
        # Should only replace "The", not "the" in "therapist" or "therapy"
        assert result.count('"word"') == 1
        assert "therapist" in result
        assert "therapy" in result
    
    def test_case_sensitive(self):
        """Test that replacement is case-sensitive"""
        text = "Take azathioprine. AZATHIOPRINE is different."
        result = add_pronunciation(text, "azathioprine", "test")
        
        # Should only replace lowercase version (first occurrence)
        assert result.count('"word"') == 1
        assert "AZATHIOPRINE" in result
    
    def test_word_not_found(self):
        """Test replacement when word is not in text"""
        text = "Hello world"
        result = add_pronunciation(text, "missing", "test")
        
        # Text should be unchanged
        assert result == text

    def test_rejects_existing_pause_control(self):
        """Flux batch cannot combine a replacement pronunciation with a pause."""
        with pytest.raises(ValueError, match="Pronunciation and pause controls cannot be combined"):
            add_pronunciation(r"Take \{pause:500ms\} medicine", "medicine", "mɛdɪsɪn")


class TestSsmlToDeepgram:
    """Tests for SSML conversion"""
    
    def test_basic_phoneme(self):
        """Test converting basic phoneme tag"""
        ssml = '<phoneme alphabet="ipa" ph="ˌæzəˈθaɪəpriːn">azathioprine</phoneme>'
        result = ssml_to_deepgram(ssml)

        assert result == r'\{"word": "azathioprine", "pronounce": "ˌæzəˈθaɪəpriːn"\}'

    def test_phoneme_attribute_order_independent(self):
        """ph before alphabet must work too (SSML attribute order is not significant)"""
        ssml = '<phoneme ph="ˌæzəˈθaɪəpriːn" alphabet="ipa">azathioprine</phoneme>'
        result = ssml_to_deepgram(ssml)

        assert '"word": "azathioprine"' in result
        assert '"pronounce": "ˌæzəˈθaɪəpriːn"' in result

    def test_phoneme_attributes_allow_whitespace_around_equals(self):
        """Valid XML whitespace around attribute equals signs must be accepted"""
        ssml = "<phoneme ph = 'ˌæzəˈθaɪəpriːn' alphabet = \"ipa\">azathioprine</phoneme>"
        result = ssml_to_deepgram(ssml)

        assert '"word": "azathioprine"' in result
        assert '"pronounce": "ˌæzəˈθaɪəpriːn"' in result

    @pytest.mark.parametrize(
        "attributes",
        [
            'ph="test"',
            'alphabet="x-sampa" ph="test"',
            'alphabet="ipa" data-ph="test"',
        ],
    )
    def test_phoneme_requires_ipa_alphabet_and_ph_attribute(self, attributes):
        """Unsupported or lookalike attributes must degrade to plain text"""
        ssml = f"<phoneme {attributes}>medicine</phoneme>"

        assert ssml_to_deepgram(ssml) == "medicine"

    def test_unclosed_phoneme_does_not_consume_following_phoneme(self):
        """Malformed input must not capture a later valid phoneme tag"""
        ssml = (
            '<phoneme alphabet="ipa" ph="bad">'
            '<phoneme ph="good" alphabet="ipa">medicine</phoneme>'
        )
        result = ssml_to_deepgram(ssml)

        assert '"word": "medicine"' in result
        assert '"pronounce": "good"' in result
        assert '"pronounce": "bad"' not in result

    def test_basic_break(self):
        """Test converting break tag (milliseconds)"""
        ssml = '<break time="500ms"/>'
        result = ssml_to_deepgram(ssml)
        
        assert result == r"\{pause:500ms\}"
    
    def test_break_seconds(self):
        """Test converting break tag (seconds)"""
        ssml = '<break time="0.5s"/>'
        result = ssml_to_deepgram(ssml)
        
        assert result == r"\{pause:500ms\}"
    
    def test_speak_wrapper(self):
        """Test handling <speak> wrapper tag"""
        ssml = '<speak>Hello world</speak>'
        result = ssml_to_deepgram(ssml)
        
        assert result == "Hello world"
    
    def test_decodes_xml_entities_in_text(self):
        """Escaped characters in SSML text must reach the output as plain characters"""
        ssml = "<speak>AT&amp;T says it&apos;s 3 &lt; 5 &#38; &#x22;ok&quot;</speak>"
        result = ssml_to_deepgram(ssml)

        assert result == 'AT&T says it\'s 3 < 5 & "ok"'

    def test_decodes_xml_entities_in_phoneme(self):
        """Escaped characters in the phoneme word and ph attribute must be decoded"""
        ssml = '<phoneme alphabet="ipa" ph="&#x2C8;e&#618; ti&#720; &#601;nd ti&#720;">AT&amp;T</phoneme>'
        result = ssml_to_deepgram(ssml)

        assert result == r'\{"word": "AT&T", "pronounce": "ˈeɪ tiː ənd tiː"\}'

    def test_escaped_markup_stays_text(self):
        """Escaped markup is text, not an SSML element"""
        ssml = "<speak>Use &lt;break time=&quot;500ms&quot;/&gt; here</speak>"
        result = ssml_to_deepgram(ssml)

        assert result == 'Use <break time="500ms"/> here'

    def test_decodes_entities_once_in_unsupported_phoneme(self):
        """A phoneme without an IPA alphabet keeps its word as text, decoded once"""
        ssml = '<speak><phoneme ph="x">&amp;lt;b&amp;gt;</phoneme></speak>'
        result = ssml_to_deepgram(ssml)

        assert result == "&lt;b&gt;"

    @pytest.mark.parametrize(
        "reference",
        [
            "&#xD800;",              # lone surrogate, unencodable as UTF-8
            "&#xDFFF;",              # the other end of the surrogate block
            "&#0;",                  # NUL
            "&#x1;",                 # C0 control
            "&#xFFFE;",              # BMP non-character
            "&#x110000;",            # past the last code point
            "&#999999999999999999;", # larger than chr() accepts
        ],
    )
    def test_leaves_xml_invalid_numeric_references_literal(self, reference):
        """A reference outside the XML `Char` production must not be decoded.

        Decoding a surrogate builds a `str` that raises `UnicodeEncodeError` as
        soon as anything encodes it, which would turn malformed markup into a
        crash inside the HTTP client rather than text the API can reject.
        """
        result = ssml_to_deepgram(f"<speak>a{reference}b</speak>")

        assert result == f"a{reference}b"
        result.encode("utf-8")

    @pytest.mark.parametrize(
        "reference, character",
        [
            ("&#x9;", "\t"),
            ("&#xA;", "\n"),
            ("&#xD;", "\r"),
            ("&#x20;", " "),
            ("&#xD7FF;", "\ud7ff"),
            ("&#xE000;", "\ue000"),
            ("&#xFFFD;", "\ufffd"),
            ("&#x10000;", "\U00010000"),
            ("&#x10FFFF;", "\U0010ffff"),
        ],
    )
    def test_decodes_the_xml_char_range_boundaries(self, reference, character):
        """Every code point the XML `Char` production allows still decodes."""
        result = ssml_to_deepgram(f"<speak>a{reference}b</speak>")

        assert result == f"a{character}b"
        result.encode("utf-8")

    def test_entity_injected_pause_is_not_range_checked(self):
        """Known limitation, pre-existing: a control written as text skips validation.

        `replace_break` validates a `<break>` tag, so `<break time="9999ms"/>`
        raises. A pause marker that arrives as literal text never passes through
        it, and entity decoding is one more way to write such text. The count
        limits still apply, because `_control_counts` runs afterwards. The same
        gap exists on a marker typed directly, so this records behavior rather
        than a regression this change introduces. If that gap is ever closed,
        the second assertion below becomes a `pytest.raises` rather than being
        deleted.
        """
        with pytest.raises(ValueError, match="must not exceed 3000ms"):
            ssml_to_deepgram('<speak>a<break time="9999ms"/>b</speak>')

        assert ssml_to_deepgram("<speak>a&#92;{pause:9999ms&#92;}b</speak>") == r"a\{pause:9999ms\}b"

        with pytest.raises(ValueError, match="Maximum 8 pauses"):
            ssml_to_deepgram("<speak>" + "&#92;{pause:500ms&#92;}" * 9 + "</speak>")

    def test_decoded_angle_bracket_in_phoneme_survives_tag_stripping(self):
        """A `<` decoded into a phoneme must not be eaten by the tag stripper.

        The word and the IPA are decoded while building the control, so `&lt;`
        can put a literal `<` into text that the "remove any remaining XML tags"
        pass still has to run over. Without holding the control aside, that pass
        deletes from the `<` to the next `>` anywhere later in the document,
        which either truncates the control into malformed output the API rejects
        with MALFORMED_CONTROL_CLOSURE, or silently drops characters and returns
        audio that speaks the wrong word.
        """
        truncating = (
            '<speak><phoneme alphabet="ipa" ph="l\u025bs">&lt;</phoneme>'
            " is <emphasis>less</emphasis></speak>"
        )
        expected = '\\{"word": "<", "pronounce": "l\u025bs"\\} is less'
        assert ssml_to_deepgram(truncating) == expected

        silent = '<phoneme alphabet="ipa" ph="x">a&lt;b&gt;c</phoneme>'
        assert ssml_to_deepgram(silent) == r'\{"word": "a<b>c", "pronounce": "x"\}'

    def test_caller_text_cannot_forge_a_control_placeholder(self):
        """Controls are held aside behind NUL placeholders while tags are stripped.

        NUL is not a legal XML character, so it is removed on entry and
        `_is_xml_char` refuses to decode `&#0;` into one. Neither route lets
        caller text name a control slot.
        """
        assert ssml_to_deepgram("<speak>a\x000\x00b</speak>") == "a0b"
        assert ssml_to_deepgram("<speak>a&#0;0&#0;b</speak>") == "a&#0;0&#0;b"

        adjacent = '<speak><phoneme alphabet="ipa" ph="x">w</phoneme>123</speak>'
        assert ssml_to_deepgram(adjacent) == r'\{"word": "w", "pronounce": "x"\}123'

    def test_complex_ssml_rejects_mixed_controls(self):
        """Flux batch cannot combine SSML phoneme and break controls."""
        ssml = '''<speak>
            Take <phoneme alphabet="ipa" ph="ˌæzəˈθaɪəpriːn">azathioprine</phoneme>
            <break time="500ms"/> Do not exceed dosage.
        </speak>'''
        with pytest.raises(ValueError, match="Pronunciation and pause controls cannot be combined"):
            ssml_to_deepgram(ssml)
    
    def test_multiple_phonemes(self):
        """Test multiple phoneme tags"""
        ssml = '''Take <phoneme alphabet="ipa" ph="ˌæzəˈθaɪəpriːn">azathioprine</phoneme> 
                  with <phoneme alphabet="ipa" ph="duːˈpɪljuːmæb">dupilumab</phoneme>'''
        result = ssml_to_deepgram(ssml)
        
        assert '"word": "azathioprine"' in result
        assert '"word": "dupilumab"' in result
    
    def test_plain_text(self):
        """Test plain text without SSML tags"""
        text = "Hello world"
        result = ssml_to_deepgram(text)
        
        assert result == text
    
    def test_break_out_of_range(self):
        """SSML breaks must meet the Flux batch duration contract."""
        ssml = '<break time="250ms"/>'
        with pytest.raises(ValueError, match="at least 500ms"):
            ssml_to_deepgram(ssml)

    @pytest.mark.parametrize(
        "markup",
        [
            '<break time = "500ms"/>',
            "<break time='0.5s' strength='medium'/>",
            '<break strength="medium" time="500ms"/>',
            '<break\nstrength="medium"\ntime = "0.5s" />',
        ],
    )
    def test_break_accepts_attribute_spacing_and_order(self, markup):
        """`time` is found wherever it sits, so the pause is not silently dropped."""
        ssml = f"<speak>Hello{markup}world</speak>"

        assert ssml_to_deepgram(ssml) == r"Hello\{pause:500ms\}world"
        assert TextBuilder().from_ssml(ssml).build() == r"Hello\{pause:500ms\}world"

    def test_break_with_attributes_enforces_duration_floor(self):
        """An attributed break is validated exactly as a bare break already was."""
        ssml = '<speak>a<break strength="medium" time="250ms"/>b</speak>'
        with pytest.raises(ValueError, match="at least 500ms"):
            ssml_to_deepgram(ssml)

    def test_break_with_attributes_enforces_duration_ceiling(self):
        """An attributed break over the Flux batch maximum raises rather than vanishing."""
        ssml = '<speak>a<break strength="medium" time="4000ms"/>b</speak>'
        with pytest.raises(ValueError, match="must not exceed 3000ms"):
            ssml_to_deepgram(ssml)

    def test_break_with_attributes_rejects_mixed_controls(self):
        """An attributed break counts toward the pronunciation/pause exclusion."""
        ssml = (
            '<speak><phoneme alphabet="ipa" ph="x">med</phoneme>'
            '<break strength="medium" time="500ms"/>now</speak>'
        )
        with pytest.raises(ValueError, match="cannot be combined"):
            ssml_to_deepgram(ssml)

    def test_break_with_attributes_counts_toward_pause_limit(self):
        """An attributed break counts toward the eight-pause Flux batch limit."""
        ssml = "<speak>" + '<break strength="x" time="500ms"/>' * 9 + "</speak>"
        with pytest.raises(ValueError, match="Maximum 8 pauses"):
            ssml_to_deepgram(ssml)

    @pytest.mark.parametrize("attribute", ["break-time", "xtime", "TIME"])
    def test_break_ignores_attributes_that_merely_end_in_time(self, attribute):
        """Only a whole `time` attribute sets the pause; near-misses are not pauses."""
        ssml = f'<speak>a<break {attribute}="500ms"/>b</speak>'

        assert ssml_to_deepgram(ssml) == "ab"

    @pytest.mark.parametrize("duration", ['550ms', '0.55s'])
    def test_break_with_attributes_enforces_increment_grid(self, duration):
        """An attributed break off the 100ms grid raises, as a bare break already did."""
        ssml = f'<speak>a<break strength="x" time="{duration}"/>b</speak>'
        with pytest.raises(ValueError, match="100ms increments"):
            ssml_to_deepgram(ssml)

    def test_break_reads_a_decoy_time_inside_another_attribute_value(self):
        """Known limitation: the `time` lookup is not quote-aware.

        The attributes are searched as one string, and a space inside a quoted
        value satisfies the `(?:^|\\s)` and `(?=\\s|$)` boundaries, so a `time=`
        written inside another attribute's value is read as the real one and wins
        on `re.search` order. The markup is malformed, so no valid SSML is
        affected, and the same shape already applies to `ph` on `<phoneme>`.
        Recorded so a future quote-aware rewrite has a case to flip.
        """
        decoy_only = '<speak>a<break foo="x time=\'500ms\' y"/>b</speak>'
        assert ssml_to_deepgram(decoy_only) == r"a\{pause:500ms\}b"

        decoy_wins = '<speak>a<break foo="x time=\'600ms\' y" time="500ms"/>b</speak>'
        assert ssml_to_deepgram(decoy_wins) == r"a\{pause:600ms\}b"

        with pytest.raises(ValueError, match="at least 500ms"):
            ssml_to_deepgram('<speak>a<break foo="x time=\'250ms\' y"/>b</speak>')

    @pytest.mark.parametrize("tag", ["<break ", "<phoneme "])
    def test_unterminated_tag_does_not_backtrack(self, tag):
        """An unclosed tag with a long whitespace run must not hang the matcher.

        The attribute group and its separator must not both be able to match
        whitespace, or the match backtracks cubically, about 8x per doubling of
        the run. The `<phoneme>` case guards a defect that shipped: in 7.20.0 and
        earlier this input takes roughly 22s at n=4000. The `<break>` case guards
        the same shape in the wider matcher added alongside this test; the
        released `<break>` pattern was never affected. The bound is generous, the
        margin is about 200x, so ordinary CI jitter cannot trip it.
        """
        ssml = "<speak>ok " + tag + " " * 4000 + "x</speak>"

        started = time.perf_counter()
        ssml_to_deepgram(ssml)
        assert time.perf_counter() - started < 2.0


class TestFromSsml:
    """Tests for TextBuilder.from_ssml() method"""
    
    def test_from_ssml_basic(self):
        """Test parsing SSML into builder"""
        ssml = '<speak>Hello world</speak>'
        builder = TextBuilder()
        result = builder.from_ssml(ssml).build()
        
        assert "Hello world" in result
    
    def test_from_ssml_with_additional_text(self):
        """Test mixing SSML parsing with additional builder methods"""
        ssml = '<speak>Take <phoneme alphabet="ipa" ph="test">medicine</phoneme></speak>'
        builder = TextBuilder()
        result = (
            builder
            .from_ssml(ssml)
            .text(" Do not exceed dosage.")
            .build()
        )
        
        assert '"word": "medicine"' in result
        assert "Do not exceed dosage." in result
    
    def test_from_ssml_counts_pronunciations(self):
        """Test that from_ssml updates internal counters"""
        # Create SSML with pronunciations
        pronunciations = ''.join([
            f'<phoneme alphabet="ipa" ph="test">word{i}</phoneme> '
            for i in range(500)
        ])
        ssml = f'<speak>{pronunciations}</speak>'
        
        builder = TextBuilder()
        builder.from_ssml(ssml)
        
        # Should hit the limit
        with pytest.raises(ValueError, match="Maximum 500 pronunciations"):
            builder.pronunciation("extra", "test")

    def test_from_ssml_enforces_pause_limit(self):
        ssml = '<break time="500ms"/>' * 9
        with pytest.raises(ValueError, match="Maximum 8 pauses"):
            TextBuilder().from_ssml(ssml)

    def test_from_ssml_enforces_pronunciation_limit(self):
        ssml = "".join('<phoneme alphabet="ipa" ph="test">word</phoneme>' for _ in range(501))
        with pytest.raises(ValueError, match="Maximum 500 pronunciations"):
            TextBuilder().from_ssml(ssml)


class TestValidateIpa:
    """Tests for IPA validation"""
    
    def test_valid_ipa(self):
        """Test valid IPA strings"""
        is_valid, msg = validate_ipa("ˌæzəˈθaɪəpriːn")
        assert is_valid is True
        assert msg == ""
    
    def test_empty_ipa(self):
        """Test empty IPA string"""
        is_valid, msg = validate_ipa("")
        assert is_valid is False
        assert "cannot be empty" in msg
    
    def test_invalid_characters(self):
        """Test IPA with invalid characters"""
        # Double quote
        is_valid, msg = validate_ipa('test"quote')
        assert is_valid is False
        assert "invalid character" in msg
        
        # Newline
        is_valid, msg = validate_ipa("test\nline")
        assert is_valid is False
        assert "invalid character" in msg
    
    def test_too_long(self):
        """Test IPA exceeding length limit"""
        is_valid, msg = validate_ipa("x" * 101)
        assert is_valid is False
        assert "exceeds 100 character limit" in msg
    
    def test_not_string(self):
        """Test non-string IPA"""
        is_valid, msg = validate_ipa(123)
        assert is_valid is False
        assert "must be a string" in msg


class TestValidatePause:
    """Tests for pause validation"""
    
    def test_valid_pauses(self):
        """Test valid pause durations"""
        # Minimum
        is_valid, msg = validate_pause(500)
        assert is_valid is True
        
        # Maximum
        is_valid, msg = validate_pause(3000)
        assert is_valid is True
        
        # Mid-range
        is_valid, msg = validate_pause(2500)
        assert is_valid is True
    
    def test_too_short(self):
        """Test pause below minimum"""
        is_valid, msg = validate_pause(400)
        assert is_valid is False
        assert "at least 500ms" in msg
    
    def test_too_long(self):
        """Test pause above maximum"""
        is_valid, msg = validate_pause(3001)
        assert is_valid is False
        assert "not exceed 3000ms" in msg
    
    def test_invalid_increment(self):
        """Test pause not in 100ms increments"""
        is_valid, msg = validate_pause(550)
        assert is_valid is False
        assert "100ms increments" in msg
    
    def test_not_integer(self):
        """Test non-integer pause"""
        is_valid, msg = validate_pause(500.5)
        assert is_valid is False
        assert "must be an integer" in msg


class TestIntegration:
    """Integration tests combining multiple features"""
    
    def test_medical_example(self):
        """Test the medical prescription example from the spec"""
        text = (
            TextBuilder()
            .text("Take ")
            .pronunciation("azathioprine", "ˌæzəˈθaɪəpriːn")
            .text(" twice daily with ")
            .pronunciation("dupilumab", "duːˈpɪljuːmæb")
            .text(" injections")
            .text(" Do not exceed prescribed dosage.")
            .build()
        )
        
        # Verify all components are present
        assert "Take " in text
        assert '"word": "azathioprine"' in text
        assert '"pronounce": "ˌæzəˈθaɪəpriːn"' in text
        assert " twice daily with " in text
        assert '"word": "dupilumab"' in text
        assert '"pronounce": "duːˈpɪljuːmæb"' in text
        assert " injections" in text
        assert " Do not exceed prescribed dosage." in text
    
    def test_ssml_migration(self):
        """Test SSML to Deepgram migration workflow"""
        ssml = '''<speak>
            Take <phoneme alphabet="ipa" ph="ˌæzəˈθaɪəpriːn">azathioprine</phoneme>
            Do not exceed dosage.
        </speak>'''
        
        # Method 1: Direct conversion
        text1 = ssml_to_deepgram(ssml)
        
        # Method 2: Using builder
        text2 = TextBuilder().from_ssml(ssml).build()
        
        # Both should produce similar results
        assert '"word": "azathioprine"' in text1
        assert '"word": "azathioprine"' in text2
    
    def test_builder_with_ssml_and_additions(self):
        """Test the mixed usage example from the spec"""
        some_imported_ssml = "<speak>Take medicine.</speak>"
        
        text = (
            TextBuilder()
            .from_ssml(some_imported_ssml)
            .pause(500)
            .text(" Do not exceed prescribed dosage.")
            .build()
        )
        
        assert "Take medicine." in text
        assert r"\{pause:500ms\}" in text
        assert " Do not exceed prescribed dosage." in text
    
    def test_standalone_function_workflow(self):
        """Test using standalone add_pronunciation function"""
        text = "Take azathioprine twice daily with dupilumab injections."
        text = add_pronunciation(text, "azathioprine", "ˌæzəˈθaɪəpriːn")
        text = add_pronunciation(text, "dupilumab", "duːˈpɪljuːmæb")
        
        assert '"word": "azathioprine"' in text
        assert '"pronounce": "ˌæzəˈθaɪəpriːn"' in text
        assert '"word": "dupilumab"' in text
        assert '"pronounce": "duːˈpɪljuːmæb"' in text
