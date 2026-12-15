import json
import sys
import types

from PIL import Image

from image_automation.backends import DiffusersBackend, ProceduralLogoBackend
from image_automation.cli import run_batch


def test_procedural_backend_writes_png(tmp_path):
    output = tmp_path / "nested" / "logo.png"
    result = ProceduralLogoBackend(size=256).generate("Northstar coffee", output)
    assert result == output
    with Image.open(output) as image:
        assert image.format == "PNG"
        assert image.size == (256, 256)


def test_batch_uses_one_file_per_prompt(tmp_path):
    class RecordingBackend:
        def __init__(self):
            self.prompts = []

        def generate(self, prompt, output, *, seed=None):
            self.prompts.append(prompt)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(prompt, encoding="utf-8")
            return output

    backend = RecordingBackend()
    paths = run_batch(backend, ["first", "second"], tmp_path)
    assert backend.prompts == ["first", "second"]
    assert [path.name for path in paths] == ["image-001.png", "image-002.png"]
    assert paths[1].read_text(encoding="utf-8") == "second"


def test_example_prompts_are_a_nonempty_string_list():
    prompts = json.loads((__import__("pathlib").Path(__file__).parents[1] / "examples" / "prompts.json").read_text())
    assert prompts and all(isinstance(prompt, str) and prompt.strip() for prompt in prompts)


def test_diffusers_backend_loads_model_and_saves_generated_image(tmp_path, monkeypatch):
    calls = {}
    class FakeGenerator:
        def __init__(self, device):
            calls["generator_device"] = device

        def manual_seed(self, seed):
            calls["seed"] = seed
            return self

    class FakeTorch(types.ModuleType):
        float16 = "float16"
        float32 = "float32"
        Generator = FakeGenerator

        @staticmethod
        def cuda_is_available():
            return True

    fake_torch = FakeTorch("torch")
    fake_torch.cuda = types.SimpleNamespace(is_available=lambda: True)

    class FakePipeline:
        @classmethod
        def from_pretrained(cls, model, torch_dtype):
            calls["model"] = model
            calls["dtype"] = torch_dtype
            return cls()

        def to(self, device):
            calls["device"] = device
            return self

        def __call__(self, **kwargs):
            calls["kwargs"] = kwargs
            return types.SimpleNamespace(images=[Image.new("RGB", (32, 32), "navy")])

    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "diffusers", types.SimpleNamespace(DiffusionPipeline=FakePipeline))
    output = tmp_path / "generated.png"
    result = DiffusersBackend(model_id="example/model", steps=12).generate("blue bird", output, seed=17)

    assert result == output
    assert calls["model"] == "example/model"
    assert calls["device"] == "cuda"
    assert calls["dtype"] == "float16"
    assert calls["seed"] == 17
    assert calls["kwargs"]["prompt"] == "blue bird"
    assert calls["kwargs"]["num_inference_steps"] == 12
    with Image.open(output) as image:
        assert image.size == (32, 32)
