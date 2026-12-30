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
    
    @pytest.mark.parametrize(
        "prefix, control",
        [
            ("x" * 2000, r"\{pause:500ms\}"),
            ("x" * 1999, r'\{"word": "a", "pronounce": "test"\}'),
        ],
    )
    def test_split_controls_count_only_spoken_text(self, prefix, control):
        builder = TextBuilder().text(prefix + control[:4]).text(control[4:])
        assert builder.build() == prefix + control

    @pytest.mark.parametrize(
        "prefix, control, error",
        [
            ("", r"\{pause:550ms\}", "100ms increments"),
            (r"\{pause:500ms\}" * 8, r"\{pause:500ms\}", "Maximum 8 pauses"),
            (r"\{pause:500ms\}", r'\{"word": "a", "pronounce": "test"\}', "cannot be combined"),
            (r'\{"word": "a", "pronounce": "test"\}' * 500, r'\{"word": "a", "pronounce": "test"\}', "Maximum 500"),
        ],
    )
    def test_split_controls_are_validated_as_one_request(self, prefix, control, error):
        builder = TextBuilder().text(prefix + control[:4]).text(control[4:])
        with pytest.raises(ValueError, match=error):
            builder.build()

    def test_pause_does_not_join_fragments_into_a_pronunciation(self):
        control = TextBuilder().pronunciation("a", "test").build()
        builder = TextBuilder().text("x" * 1999 + control[:5]).pause(500).text(control[5:])
        with pytest.raises(ValueError, match=f"current: {1999 + len(control)} characters"):
            builder.build()

    def test_literal_pause_in_pronounced_word_counts_as_text(self):
        word = TextBuilder().pause(500).build()
        builder = TextBuilder().text("x" * (2001 - len(word))).pronunciation(word, "test")
        with pytest.raises(ValueError, match="current: 2001 characters"):
            builder.build()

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
