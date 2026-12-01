"""Visual image similarity matcher using CLIP embeddings."""

from __future__ import annotations
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from utils.image_processing import resolve_image_path

DEFAULT_CLIP_MODEL = "openai/clip-vit-base-patch32"


class ImageMatcher:
    """Computes visual similarity between item photographs using CLIP."""

    def __init__(self, model_name: str = DEFAULT_CLIP_MODEL) -> None:
        self.model_name = model_name
        self._model = None
        self._processor = None

    def _load_clip(self) -> None:
        """Lazy-load CLIP model and processor."""
        if self._model is None or self._processor is None:
            from transformers import CLIPModel, CLIPProcessor

            self._processor = CLIPProcessor.from_pretrained(self.model_name)
            self._model = CLIPModel.from_pretrained(self.model_name)
            self._model.eval()

    def encode_image(self, image_path: str | Path) -> np.ndarray | None:
        """Return an L2-normalized CLIP image embedding, or None if missing."""
        resolved = resolve_image_path(str(image_path)) if image_path else None
        if resolved is None:
            return None

        self._load_clip()
        with Image.open(resolved) as img:
            rgb_img = img.convert("RGB")
            inputs = self._processor(images=rgb_img, return_tensors="pt")

        with torch.no_grad():
            features = self._model.get_image_features(**inputs)
            if not isinstance(features, torch.Tensor):
                features = features.pooler_output
            features = features / features.norm(p=2, dim=-1, keepdim=True)

        return features.squeeze(0).cpu().numpy().astype(np.float32)

    def similarity_from_embeddings(
        self, emb_a: np.ndarray | None, emb_b: np.ndarray | None
    ) -> tuple[float, bool]:
        """Compute cosine similarity between two precomputed image embeddings."""
        if emb_a is None or emb_b is None:
            return 0.0, False
        score = float(np.dot(emb_a, emb_b))
        return max(0.0, min(1.0, score)), True

    def similarity(
        self, path_a: str | Path, path_b: str | Path
    ) -> tuple[float, bool]:
        """Compute visual similarity between two image paths."""
        emb_a = self.encode_image(path_a)
        emb_b = self.encode_image(path_b)
        return self.similarity_from_embeddings(emb_a, emb_b)
