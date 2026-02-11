import re
from abc import ABC, abstractmethod

import phonemizer

from .normalizer import normalize_text
from ...structures.schemas import NormalizationOptions

phonemizers = {}


class PhonemizerBackend(ABC):
    """Abstract base class for phonemization backends"""

    @abstractmethod
    def phonemize(self, text: str) -> str:
        """Convert text to phonemes

        Args:
            text: Text to convert to phonemes

        Returns:
            Phonemized text
        """
        pass


class EspeakBackend(PhonemizerBackend):
    """Espeak-based phonemizer implementation"""

    def __init__(self, language: str):
        """Initialize espeak backend

        Args:
            language: Language code ('en-us' or 'en-gb')
        """
        # Log the resolved espeak language once per backend initialization
        # so we can verify which espeak-ng voice ID is in use.
        from loguru import logger
        logger.info(f"Initializing EspeakBackend with language='{language}'")

        self.backend = phonemizer.backend.EspeakBackend(
            language=language, preserve_punctuation=True, with_stress=True
        )

        self.language = language

    def phonemize(self, text: str) -> str:
        """Convert text to phonemes using espeak

        Args:
            text: Text to convert to phonemes

        Returns:
            Phonemized text
        """
        # Phonemize text
        ps = self.backend.phonemize([text])
        ps = ps[0] if ps else ""

        # Handle special cases
        ps = ps.replace("kəkˈoːɹoʊ", "kˈoʊkəɹoʊ").replace("kəkˈɔːɹəʊ", "kˈəʊkəɹəʊ")
        ps = ps.replace("ʲ", "j").replace("r", "ɹ").replace("x", "k").replace("ɬ", "l")
        ps = re.sub(r"(?<=[a-zɹː])(?=hˈʌndɹɪd)", " ", ps)
        ps = re.sub(r' z(?=[;:,.!?¡¿—…"«»"" ]|$)', "z", ps)

        # Language-specific rules
        if self.language == "en-us":
            ps = re.sub(r"(?<=nˈaɪn)ti(?!ː)", "di", ps)

        return ps.strip()


def create_phonemizer(language: str = "a") -> PhonemizerBackend:
    """Factory function to create phonemizer backend

    Args:
        language: Language code ('a' for US English, 'b' for British English)

    Returns:
        Phonemizer backend instance
    """
    # Map language codes to espeak language codes
    # Espeak backend in phonemizer uses espeak-ng voice IDs (e.g., "de"),
    # and does not accept "de-de".
    lang_map = {"a": "en-us", "b": "en-gb", "d": "de", "z": "z"}

    if language not in lang_map:
        raise ValueError(f"Unsupported language code: {language}")

    return EspeakBackend(lang_map[language])


def phonemize(text: str, language: str = "a") -> str:
    """Convert text to phonemes

    Args:
        text: Text to convert to phonemes
        language: Language code ('a' for US English, 'b' for British English)

    Returns:
        Phonemized text
    """
    global phonemizers
    
    # Strip input text first to remove problematic leading/trailing spaces
    text = text.strip()
    
    if language not in phonemizers:
        phonemizers[language] = create_phonemizer(language)
    # Log per request to make sure we see which language is used for each chunk
    from loguru import logger
    logger.debug(f"Phonemize language for this chunk: '{language}'")
    
    result = phonemizers[language].phonemize(text)
    # Final strip to ensure no leading/trailing spaces in phonemes
    return result.strip()
