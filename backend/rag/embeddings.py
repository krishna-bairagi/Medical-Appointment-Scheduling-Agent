# Placeholder module for LLM or external embedding providers
# For this project we use LocalTFIDFStore; this module allows future extension.

from typing import List

class DummyEmbedder:
    def embed(self, texts: List[str]) -> List[List[float]]:
        # Not used in TF-IDF pipeline; present for API compatibility.
        return [[0.0] for _ in texts]