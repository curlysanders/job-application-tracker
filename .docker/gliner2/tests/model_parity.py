"""Compare a loader's exact model state and 24 sanitized extraction outputs."""
import hashlib
import json
import sys
from pathlib import Path

import torch
from gliner2 import AutoExtractor

ROOT = '/opt/huggingface/hub/models--fastino--gliner2.5-multi-v1/snapshots/7b005274e82da37dcf1f5fd9d6a2ef413c6a004c'
LABELS = {
    'title': 'The advertised job title or role, without employer or location.',
    'company': 'The employer or hiring organization, not a staffing intermediary.',
    'recruiter': 'A named recruiting agency or staffing intermediary. Never return the generic word recruiter by itself.',
    'location': 'The stated physical work location, city, or region.',
    'technology': 'A required programming language, framework, database, cloud platform, or technical tool.',
}


def tensor_digest(items):
    digest = hashlib.sha256()
    count = 0
    for name, value in sorted(items):
        if value is None:
            continue
        value = value.detach().cpu().contiguous()
        digest.update(name.encode() + b'\0' + str(value.dtype).encode() + b'\0' + str(tuple(value.shape)).encode() + b'\0')
        digest.update(memoryview(value.reshape(-1).view(torch.uint8).numpy()).cast('B'))
        count += 1
    return {'sha256': digest.hexdigest(), 'tensors': count}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('standard', 'optimized'):
        raise ValueError('Usage: model_parity.py standard|optimized corpus.json')
    if sys.argv[1] == 'standard':
        model = AutoExtractor.from_pretrained(ROOT, map_location='cpu')
    else:
        from model_loader import load_model
        model = load_model(ROOT)

    state = tensor_digest(model.state_dict().items())
    buffers = tensor_digest(model.named_buffers())
    cases = json.loads(Path(sys.argv[2]).read_text())
    if len(cases) != 24:
        raise ValueError('Expected the complete 24-case sanitized corpus')
    results = []
    for case in cases:
        result = model.extract_entities_long(case['text'], LABELS, chunk_size=384, chunk_overlap=64,
                                             include_confidence=True, include_spans=True)
        entities = []
        for kind, matches in result.get('entities', {}).items():
            for match in matches[:12]:
                entities.append({'kind': kind, 'text': match['text'], 'start': match['start'],
                                 'end': match['end'], 'confidence': match['confidence']})
        entities.sort(key=lambda item: (item['kind'], -item['confidence'], item['start']))
        results.append(entities)
    payload = json.dumps(results, sort_keys=True, separators=(',', ':')).encode()
    print(json.dumps({'state': state, 'buffers': buffers, 'training': model.training,
                      'cases': len(cases), 'outputs_sha256': hashlib.sha256(payload).hexdigest()}, sort_keys=True))


if __name__ == '__main__':
    main()
