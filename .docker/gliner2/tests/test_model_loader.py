import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_loader
from gliner2.models.boundary.rotary import RotaryBoundaryEmbedding


class FakeModel(nn.Module):
    def __init__(self, extra_meta=False):
        super().__init__()
        self.config = SimpleNamespace()
        self.encoder = nn.Module()
        self.encoder.embeddings = nn.Module()
        self.encoder.embeddings.register_buffer(
            'position_ids', torch.arange(6, dtype=torch.long).expand(1, -1), persistent=False
        )
        self.boundary_head = nn.Module()
        self.boundary_head.boundary_proposer = nn.Module()
        self.boundary_head.pair_scorer = nn.Module()
        self.boundary_head.boundary_proposer.rotary = RotaryBoundaryEmbedding(4, 10000.0)
        self.boundary_head.pair_scorer.rotary = RotaryBoundaryEmbedding(6, 10000.0)
        self.boundary_settings = SimpleNamespace(rotary_base=10000.0)
        self.linear = nn.Linear(2, 2)
        if extra_meta:
            self.register_buffer('unexpected', torch.zeros(1), persistent=False)


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.checkpoint = {
            'linear.weight': torch.tensor([[1.0, 2.0], [3.0, 4.0]]),
            'linear.bias': torch.tensor([5.0, 6.0]),
        }
        self.patches = [
            mock.patch.object(model_loader, 'version', side_effect=lambda name: model_loader.EXPECTED_VERSIONS[name]),
            mock.patch.object(model_loader.ExtractorConfig, 'from_pretrained', return_value=SimpleNamespace(architecture='boundary')),
            mock.patch.object(model_loader.AutoConfig, 'from_pretrained', return_value=object()),
            mock.patch.object(model_loader, 'load_extractor_tokenizer', return_value=object()),
            mock.patch.object(model_loader.AutoExtractor, 'from_config', side_effect=lambda *a, **k: FakeModel()),
            mock.patch.object(model_loader, 'load_file', side_effect=lambda *a: dict(self.checkpoint)),
        ]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_exact_checkpoint_and_nonpersistent_buffers_are_materialized(self):
        model = model_loader.load_model('/model')
        for name, value in model.state_dict().items():
            self.assertTrue(torch.equal(value, self.checkpoint[name]), name)
        self.assertTrue(torch.equal(model.encoder.embeddings.position_ids, torch.arange(6).expand(1, -1)))
        for rotary, dim in ((model.boundary_head.boundary_proposer.rotary, 4), (model.boundary_head.pair_scorer.rotary, 6)):
            self.assertTrue(torch.equal(rotary.inv_freq, RotaryBoundaryEmbedding(dim, 10000.0).inv_freq))
        self.assertFalse(any(t.device.type == 'meta' for t in list(model.parameters()) + list(model.buffers())))

    def test_dependency_or_checkpoint_drift_fails_closed(self):
        with mock.patch.object(model_loader, 'version', return_value='unexpected'):
            with self.assertRaisesRegex(RuntimeError, 'Unsupported'):
                model_loader.load_model('/model')
        self.checkpoint['linear.bias'] = self.checkpoint['linear.bias'].double()
        with self.assertRaisesRegex(RuntimeError, 'metadata mismatch'):
            model_loader.load_model('/model')
        del self.checkpoint['linear.bias']
        with self.assertRaisesRegex(RuntimeError, 'keys do not match'):
            model_loader.load_model('/model')

    def test_unknown_nonpersistent_buffer_fails_closed(self):
        with mock.patch.object(model_loader.AutoExtractor, 'from_config', side_effect=lambda *a, **k: FakeModel(extra_meta=True)):
            with self.assertRaisesRegex(RuntimeError, 'Unexpected non-persistent meta tensors'):
                model_loader.load_model('/model')


if __name__ == '__main__':
    unittest.main()
