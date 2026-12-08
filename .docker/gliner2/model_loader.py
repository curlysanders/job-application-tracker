"""Load the pinned GLiNER checkpoint without a second copy of its weights.

GLiNER2 2.1 does not expose a low-memory loading option. Its standard loader
constructs CPU parameters and then copies the checkpoint into them. The pinned
boundary model can instead be constructed on the meta device and assigned the
checkpoint tensors. Strict guards make dependency or model-layout drift fail
rather than silently changing inference behavior.
"""

from importlib.metadata import version
from pathlib import Path

import torch
from gliner2 import AutoExtractor
from gliner2.configuration import ExtractorConfig
from gliner2.models.base import load_extractor_tokenizer
from gliner2.models.boundary.rotary import RotaryBoundaryEmbedding
from safetensors.torch import load_file
from transformers import AutoConfig


EXPECTED_VERSIONS = {
    'gliner2': '2.1.0',
    'torch': '2.15.0+cpu',
    'transformers': '5.26.0',
    'tokenizers': '0.23.3',
    'safetensors': '0.8.0',
}
EXPECTED_META_BUFFERS = {
    'encoder.embeddings.position_ids',
    'boundary_head.boundary_proposer.rotary.inv_freq',
    'boundary_head.pair_scorer.rotary.inv_freq',
}


def load_model(model_path: str):
    for package, expected in EXPECTED_VERSIONS.items():
        actual = version(package)
        if actual != expected:
            raise RuntimeError(f'Unsupported {package} version: {actual}; expected {expected}')

    root = Path(model_path)
    config = ExtractorConfig.from_pretrained(str(root / 'config.json'))
    if config.architecture != 'boundary':
        raise RuntimeError('The optimized loader requires the pinned boundary architecture')
    encoder_config = AutoConfig.from_pretrained(str(root / 'encoder_config' / 'config.json'))
    tokenizer = load_extractor_tokenizer(str(root))

    with torch.device('meta'):
        model = AutoExtractor.from_config(config, encoder_config=encoder_config, tokenizer=tokenizer)

    checkpoint = load_file(str(root / 'model.safetensors'))
    expected_state = model.state_dict()
    if set(checkpoint) != set(expected_state):
        raise RuntimeError('Checkpoint keys do not match the pinned model layout')
    for name, tensor in checkpoint.items():
        expected = expected_state[name]
        if tensor.shape != expected.shape or tensor.dtype != expected.dtype:
            raise RuntimeError(f'Checkpoint tensor metadata mismatch: {name}')
    del expected_state
    model.load_state_dict(checkpoint, strict=True, assign=True)
    del checkpoint

    remaining = {
        name for name, tensor in list(model.named_parameters()) + list(model.named_buffers())
        if tensor.device.type == 'meta'
    }
    if remaining != EXPECTED_META_BUFFERS:
        raise RuntimeError(f'Unexpected non-persistent meta tensors: {sorted(remaining)}')

    embeddings = model.encoder.embeddings
    positions = embeddings.position_ids
    if positions.ndim != 2 or positions.shape[0] != 1 or positions.dtype != torch.long:
        raise RuntimeError('Unexpected position buffer layout')
    embeddings.position_ids = torch.arange(positions.shape[-1], dtype=torch.long).expand(1, -1)

    for rotary in (model.boundary_head.boundary_proposer.rotary, model.boundary_head.pair_scorer.rotary):
        if not isinstance(rotary, RotaryBoundaryEmbedding) or rotary.inv_freq.ndim != 1:
            raise RuntimeError('Unexpected rotary buffer layout')
        rotary.inv_freq = RotaryBoundaryEmbedding(
            rotary.inv_freq.numel() * 2, model.boundary_settings.rotary_base
        ).inv_freq

    if any(tensor.device.type == 'meta' for _, tensor in list(model.named_parameters()) + list(model.named_buffers())):
        raise RuntimeError('Model contains uninitialized meta tensors')

    model.config._name_or_path = str(root)
    model.name_or_path = str(root)
    return model.to('cpu')
