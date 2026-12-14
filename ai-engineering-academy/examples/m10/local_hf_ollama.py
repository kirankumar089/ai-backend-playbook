"""Offline demonstrations: a tiny random Transformers model, safetensors, and Ollama-shaped HTTP."""
from pathlib import Path
import sys
import tempfile
import json
import urllib.request
import torch
from safetensors.torch import load_file, save_file
from transformers import GPT2Config, GPT2LMHeadModel

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.server import FakeServer


def main():
    config = GPT2Config(vocab_size=32, n_positions=16, n_embd=8, n_layer=1, n_head=2, bos_token_id=1, eos_token_id=2)
    model = GPT2LMHeadModel(config).eval()
    params = sum(p.numel() for p in model.parameters())
    with torch.inference_mode():
        shape = tuple(model(torch.tensor([[1, 2, 3]])).logits.shape)
    gpt2_bytes = 548105171
    print(f"gpt2_weight_bytes={gpt2_bytes}; fp32_parameter_equivalents={gpt2_bytes / 4:.2f}")
    three_billion_bytes = 3_000_000_000 * 2
    print(f"3B_at_2_bytes={three_billion_bytes} bytes = {three_billion_bytes / 1_000_000_000:.2f} decimal GB")
    print("parameter_count_is_arithmetic_not_a_source_model_card_count")
    print(f"tiny_model_parameters={params}")
    print(f"logits_shape={shape}")
    print("weights=random; output_is_nonsense=true")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "tiny.safetensors"
        save_file({"weight": torch.tensor([1.0, 2.0, 3.0])}, str(path))
        restored = load_file(str(path))["weight"]
        print(f"safetensors_round_trip={restored.tolist()}")
    with FakeServer() as server:
        request = urllib.request.Request(server.url + "/api/chat", data=json.dumps({"model": "fake-ticket-assistant", "messages": [{"role": "user", "content": "This ticket is urgent"}], "stream": False}).encode("utf-8"), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=5.0) as response:
            body = json.loads(response.read().decode("utf-8"))
        print(f"ollama_shape_done={body['done']}")
        print(f"ollama_reply={body['message']['content']}")
        print(f"ollama_eval_count={body['eval_count']}")
        request = urllib.request.Request(server.url + "/api/chat", data=json.dumps({"model": "fake-ticket-assistant", "messages": [{"role": "user", "content": "This ticket is urgent"}]}).encode("utf-8"), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=5.0) as response:
            lines = response.read().decode("utf-8").splitlines()
        pieces, final = [], None
        for line in lines:
            item = json.loads(line)
            pieces.append(item["message"]["content"])
            if item["done"]:
                final = item
        print(f"ollama_stream_join={''.join(pieces)}")
        print(f"ollama_stream_done={final['done']}; eval_count={final['eval_count']}")
        with urllib.request.urlopen(server.url + "/api/tags", timeout=5.0) as response:
            tags = json.loads(response.read().decode("utf-8"))
        print(f"tags_first_model={tags['models'][0]['name']}")


if __name__ == "__main__":
    main()
